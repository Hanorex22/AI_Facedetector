from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func, update, delete
from ..models.frame import Frame, FrameImage
from ..schemas.frame import FrameCreate, FrameUpdate, FrameFilter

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
                "brand": f.brand,
                "shape": f.shape,
                "color": f.color,
                "color_family": f.color_family,
                "size": f.size,
                "material": f.material,
                "style": f.style,
                "price": f.price,
                "image_url": f.image_url,
                "tryon_asset_url": f.tryon_asset_url or f.image_url,
                "stock_status": f.stock_status,
                "description": f.description,
                "compatibility": f.compatibility or {}
            }
            for f in frames
        ]

    async def create(self, db: AsyncSession, obj_in: FrameCreate) -> Frame:
        db_obj = Frame(**obj_in.dict())
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def update(self, db: AsyncSession, frame_id: str, obj_in: FrameUpdate) -> Optional[Frame]:
        db_obj = await self.get_by_id(db, frame_id)
        if not db_obj:
            return None
        update_data = obj_in.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def delete(self, db: AsyncSession, frame_id: str) -> bool:
        db_obj = await self.get_by_id(db, frame_id)
        if not db_obj:
            return False
        await db.delete(db_obj)
        await db.commit()
        return True

frame_repo = FrameRepository()
