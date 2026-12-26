import base64
import re
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import delete

from ..models.interactions import Favorite, Comparison, TryOnSession
from ..models.frame import Frame
from ..repositories.frame_repository import frame_repo
from ..repositories.analysis_repository import analysis_repo
from storage.storage_service import storage_service

class InteractionService:
    async def toggle_favorite(self, db: AsyncSession, session_id: str, frame_id: str) -> Dict[str, Any]:
        result = await db.execute(
            select(Favorite).where(Favorite.session_id == session_id, Favorite.frame_id == frame_id)
        )
        existing = result.scalars().first()
        if existing:
            await db.delete(existing)
            await db.commit()
            return {"frameId": frame_id, "isFavorite": False}
        else:
            fav = Favorite(session_id=session_id, frame_id=frame_id)
            db.add(fav)
            await db.commit()
            return {"frameId": frame_id, "isFavorite": True}

    async def list_favorites(self, db: AsyncSession, session_id: str) -> List[Dict[str, Any]]:
        result = await db.execute(select(Favorite).where(Favorite.session_id == session_id))
        favorites = result.scalars().all()
        items = []
        for fav in favorites:
            frame = await frame_repo.get_by_id(db, fav.frame_id)
            if frame:
                items.append({
                    "id": fav.id,
                    "frameId": frame.id,
                    "name": frame.name,
                    "brand": frame.brand,
                    "shape": frame.shape,
                    "category": getattr(frame, "category", None) or "Normal Glasses",
                    "color": frame.color,
                    "size": frame.size,
                    "price": frame.price,
                    "image_url": frame.image_url,
                    "tryon_asset_url": frame.tryon_asset_url or frame.image_url
                })
        return items

    async def compare_frames(
        self,
        db: AsyncSession,
        frame_ids: List[str],
        analysis_id: Optional[str] = None
    ) -> Dict[str, Any]:
        frame_ids = frame_ids[:3] # Maximum 3 frames
        frames = []
        
        # Check if analysis exists to attach AI match scores
        analysis = None
        recs_map = {}
        if analysis_id:
            analysis = await analysis_repo.get_by_id(db, analysis_id)
            if analysis:
                recs = await analysis_repo.get_recommendations(db, analysis_id)
                recs_map = {r.frame_id: {"score": r.match_score, "breakdown": r.breakdown, "explanation": r.explanation} for r in recs}

        best_score = -1
        best_frame_id = None

        for f_id in frame_ids:
            frame = await frame_repo.get_by_id(db, f_id)
            if frame:
                score_data = recs_map.get(f_id, {
                    "score": 88,
                    "breakdown": {"faceShape": 90, "proportion": 88, "size": 85, "eyebrow": 85, "skinTone": 89, "contrast": 88, "style": 90},
                    "explanation": "Harmonious fit with facial proportions."
                })
                score = score_data["score"]
                if score > best_score:
                    best_score = score
                    best_frame_id = frame.id

                frames.append({
                    "id": frame.id,
                    "name": frame.name,
                    "brand": frame.brand,
                    "shape": frame.shape,
                    "category": getattr(frame, "category", None) or "Normal Glasses",
                    "color": frame.color,
                    "color_family": frame.color_family,
                    "size": frame.size,
                    "material": frame.material,
                    "style": frame.style,
                    "price": frame.price,
                    "image_url": frame.image_url,
                    "tryon_asset_url": frame.tryon_asset_url or frame.image_url,
                    "matchScore": score,
                    "breakdown": score_data["breakdown"],
                    "explanation": score_data["explanation"]
                })

        return {
            "frames": frames,
            "bestOverallMatchId": best_frame_id,
            "comparedCount": len(frames)
        }

    async def save_tryon(
        self,
        db: AsyncSession,
        session_id: str,
        frame_id: str,
        captured_data: Optional[str] = None,
        adjustments: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        saved_url = None
        if captured_data and "base64," in captured_data:
            try:
                header, base64_str = captured_data.split("base64,", 1)
                img_bytes = base64.b64decode(base64_str)
                saved_url = await storage_service.save_file(img_bytes, "tryon_capture.png", subfolder="tryon_snapshots")
            except Exception:
                saved_url = None

        session = TryOnSession(
            session_id=session_id,
            frame_id=frame_id,
            captured_image_url=saved_url,
            adjustments=adjustments
        )
        db.add(session)
        await db.commit()
        await db.refresh(session)

        return {
            "id": session.id,
            "frameId": frame_id,
            "capturedImageUrl": saved_url,
            "createdAt": session.created_at.isoformat()
        }

interaction_service = InteractionService()
