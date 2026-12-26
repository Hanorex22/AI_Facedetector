from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import distinct
from ..models.frame import Frame
from ..repositories.frame_repository import frame_repo
from ..schemas.frame import FrameCreate, FrameUpdate, FrameFilter

class FrameService:
    async def list_frames(
        self,
        db: AsyncSession,
        filter_params: Optional[FrameFilter] = None,
        skip: int = 0,
        limit: int = 50
    ) -> Dict[str, Any]:
        frames, total = await frame_repo.list_frames(db, filter_params, skip, limit)
        return {
            "items": frames,
            "total": total,
            "skip": skip,
            "limit": limit
        }

    async def get_frame(self, db: AsyncSession, frame_id: str) -> Optional[Frame]:
        return await frame_repo.get_by_id(db, frame_id)

    async def create_frame(self, db: AsyncSession, obj_in: FrameCreate) -> Frame:
        return await frame_repo.create(db, obj_in)

    async def update_frame(self, db: AsyncSession, frame_id: str, obj_in: FrameUpdate) -> Optional[Frame]:
        return await frame_repo.update(db, frame_id, obj_in)

    async def delete_frame(self, db: AsyncSession, frame_id: str) -> bool:
        return await frame_repo.delete(db, frame_id)

    async def get_categories_and_facets(self, db: AsyncSession) -> Dict[str, List[str]]:
        shapes = await db.execute(select(distinct(Frame.shape)).order_by(Frame.shape))
        categories = await db.execute(select(distinct(Frame.category)).order_by(Frame.category))
        colors = await db.execute(select(distinct(Frame.color_family)).order_by(Frame.color_family))
        sizes = await db.execute(select(distinct(Frame.size)).order_by(Frame.size))
        brands = await db.execute(select(distinct(Frame.brand)).order_by(Frame.brand))
        materials = await db.execute(select(distinct(Frame.material)).order_by(Frame.material))
        styles = await db.execute(select(distinct(Frame.style)).order_by(Frame.style))

        db_cats = [r[0] for r in categories.all() if r[0]]
        for req_cat in ("Normal Glasses", "Sunglasses"):
            if req_cat not in db_cats:
                db_cats.append(req_cat)

        # Merge predefined shapes + saved custom shapes, deduplicating by lowercase & collapsed whitespace
        from ai.lens_analysis.analyzer import SUPPORTED_FRAME_SHAPES
        seen_shapes = set()
        merged_shapes: List[str] = []
        for s in list(SUPPORTED_FRAME_SHAPES) + [r[0] for r in shapes.all() if r[0]]:
            clean = " ".join(str(s).strip().split())
            if not clean:
                continue
            key = clean.lower()
            # Normalize legacy alias "browline" to "browline / clubmaster" in dropdown list
            if key == "browline":
                key = "browline / clubmaster"
            if key == "cat eye":
                key = "cat-eye"
            if key not in seen_shapes:
                seen_shapes.add(key)
                merged_shapes.append(clean)

        return {
            "categories": db_cats,
            "shapes": merged_shapes,
            "colorFamilies": [r[0] for r in colors.all() if r[0]],
            "sizes": [r[0] for r in sizes.all() if r[0]],
            "brands": [r[0] for r in brands.all() if r[0]],
            "materials": [r[0] for r in materials.all() if r[0]],
            "styles": [r[0] for r in styles.all() if r[0]]
        }

frame_service = FrameService()
