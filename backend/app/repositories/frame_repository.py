import os
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func, update, delete, or_
from ..models.frame import Frame, FrameImage
from ..schemas.frame import FrameCreate, FrameUpdate, FrameFilter
from ..core.config import settings
from storage.storage_service import storage_service

class FrameRepository:
    async def get_by_id(self, db: AsyncSession, frame_id: str) -> Optional[Frame]:
        result = await db.execute(select(Frame).where(Frame.id == frame_id))
        return result.scalars().first()

    async def list_frames(
        self,
        db: AsyncSession,
        filter_params: Optional[FrameFilter] = None,
        skip: int = 0,
        limit: int = 50
    ) -> Tuple[List[Frame], int]:
        from typing import Tuple
        query = select(Frame)

        if filter_params:
            if filter_params.shape:
                query = query.where(Frame.shape.ilike(f"%{filter_params.shape}%"))
            if filter_params.color_family:
                query = query.where(Frame.color_family.ilike(f"%{filter_params.color_family}%"))
            if filter_params.size:
                query = query.where(Frame.size.ilike(f"%{filter_params.size}%"))
            if filter_params.brand:
                query = query.where(Frame.brand.ilike(f"%{filter_params.brand}%"))
            if filter_params.style:
                query = query.where(Frame.style.ilike(f"%{filter_params.style}%"))
            if filter_params.min_price is not None:
                query = query.where(Frame.price >= filter_params.min_price)
            if filter_params.max_price is not None:
                query = query.where(Frame.price <= filter_params.max_price)

            # Sorting
            if filter_params.sort_by == "price_asc":
                query = query.order_by(Frame.price.asc())
            elif filter_params.sort_by == "price_desc":
                query = query.order_by(Frame.price.desc())
            elif filter_params.sort_by == "newest":
                query = query.order_by(Frame.created_at.desc())
            else:
                # Default popular / featured
                query = query.order_by(Frame.is_featured.desc(), Frame.name.asc())

        # Total count
        count_query = select(func.count(Frame.id))
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        # Paged results
        result = await db.execute(query.offset(skip).limit(limit))
        frames = result.scalars().all()
        return list(frames), total

    async def get_all_dicts(self, db: AsyncSession) -> List[Dict[str, Any]]:
        result = await db.execute(select(Frame))
        frames = result.scalars().all()
        return [
            {
                "id": f.id,
                "name": f.name,
                "brand": f.brand or "",
                "shape": f.shape,
                "lens_shape": f.lens_shape or f.shape,
                "color": f.color or "Classic",
                "color_family": f.color_family or "Classic",
                "size": f.size,
                "material": f.material,
                "style": f.style,
                "price": f.price,
                "image_url": f.image_url,
                "additional_image_1": f.additional_image_1,
                "additional_image_2": f.additional_image_2,
                "tryon_asset_url": f.tryon_asset_url or f.image_url,
                "stock_status": f.stock_status,
                "description": f.description,
                "compatibility": f.compatibility or {}
            }
            for f in frames
        ]

    async def _sync_frame_images(self, db: AsyncSession, frame: Frame) -> None:
        await db.execute(delete(FrameImage).where(FrameImage.frame_id == frame.id))
        if frame.image_url:
            db.add(FrameImage(frame_id=frame.id, url=frame.image_url, angle="front", is_primary=True))
        if frame.additional_image_1:
            db.add(FrameImage(frame_id=frame.id, url=frame.additional_image_1, angle="angle", is_primary=False))
        if frame.additional_image_2:
            db.add(FrameImage(frame_id=frame.id, url=frame.additional_image_2, angle="side", is_primary=False))

    async def _safe_delete_unreferenced_image(self, db: AsyncSession, uri: Optional[str], exclude_frame_id: str) -> None:
        if not uri or not uri.startswith("/storage/uploads/"):
            return
        # Check if any other frame still references this image URI
        res = await db.execute(
            select(func.count(Frame.id)).where(
                Frame.id != exclude_frame_id,
                or_(
                    Frame.image_url == uri,
                    Frame.additional_image_1 == uri,
                    Frame.additional_image_2 == uri,
                ),
            )
        )
        if (res.scalar() or 0) == 0:
            await storage_service.delete_file(uri)

    async def create(self, db: AsyncSession, obj_in: FrameCreate) -> Frame:
        data = obj_in.dict()
        brand_val = (data.get("brand") or "").strip()
        shape_val = (data.get("shape") or "").strip()
        lens_shape_val = (data.get("lens_shape") or shape_val).strip()
        if not (data.get("name") or "").strip():
            prefix = f"{brand_val} " if brand_val else ""
            data["name"] = f"{prefix}{shape_val} ({lens_shape_val} Lens)".strip()
        data["brand"] = brand_val
        data["lens_shape"] = lens_shape_val
        data["color"] = (data.get("color") or "Classic").strip() or "Classic"
        data["color_family"] = (data.get("color_family") or data["color"]).strip() or "Classic"

        db_obj = Frame(**data)
        db.add(db_obj)
        await db.flush()
        await self._sync_frame_images(db, db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def update(self, db: AsyncSession, frame_id: str, obj_in: FrameUpdate) -> Optional[Frame]:
        db_obj = await self.get_by_id(db, frame_id)
        if not db_obj:
            return None
        update_data = obj_in.dict(exclude_unset=True)
        old_images = {db_obj.image_url, db_obj.additional_image_1, db_obj.additional_image_2}
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        new_images = {db_obj.image_url, db_obj.additional_image_1, db_obj.additional_image_2}
        if old_images != new_images:
            await self._sync_frame_images(db, db_obj)
        await db.commit()
        await db.refresh(db_obj)
        # Safely clean up any replaced uploaded images no longer referenced
        for removed_uri in (old_images - new_images):
            await self._safe_delete_unreferenced_image(db, removed_uri, frame_id)
        return db_obj

    async def delete(self, db: AsyncSession, frame_id: str) -> bool:
        db_obj = await self.get_by_id(db, frame_id)
        if not db_obj:
            return False
        uris_to_check = [db_obj.image_url, db_obj.additional_image_1, db_obj.additional_image_2]
        await db.delete(db_obj)
        await db.commit()
        for uri in uris_to_check:
            await self._safe_delete_unreferenced_image(db, uri, frame_id)
        # Remove cached generated PNG if present
        cached_png = os.path.join(settings.STORAGE_DIR, "frames", f"{frame_id}.png")
        if os.path.exists(cached_png):
            try:
                os.remove(cached_png)
            except Exception:
                pass
        return True

frame_repo = FrameRepository()
