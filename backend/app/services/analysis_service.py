import cv2
import numpy as np
import io
from PIL import Image
from typing import Dict, Any, Optional, List
from sqlalchemy.ext.asyncio import AsyncSession

from ai.pipeline.orchestrator import AnalysisPipeline
from ..repositories.frame_repository import frame_repo
from ..repositories.analysis_repository import analysis_repo
from storage.storage_service import storage_service

class AnalysisService:
    def __init__(self):
        self.pipeline = AnalysisPipeline()

    def _decode_image(self, file_bytes: bytes) -> Optional[np.ndarray]:
        try:
            nparr = np.frombuffer(file_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is not None and img.size > 0:
                return img
            # Fallback PIL
            pil_img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
            return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        except Exception:
            return None

    async def analyze_image(
        self,
        db: AsyncSession,
        image_bytes: bytes,
        filename: str = "face.jpg",
        session_id: str = "guest_session",
        customer_preferences: Optional[Dict[str, Any]] = None,
        left_image_bytes: Optional[bytes] = None,
        right_image_bytes: Optional[bytes] = None,
    ) -> Dict[str, Any]:
        image = self._decode_image(image_bytes)
        if image is None:
            return {
                "success": False,
                "analysisId": "",
                "errorMessage": "Invalid image file format. Please upload a JPEG, PNG, or WebP photo."
            }

        left_image = self._decode_image(left_image_bytes) if left_image_bytes else None
        right_image = self._decode_image(right_image_bytes) if right_image_bytes else None

        # 1. Fetch active frames catalog dynamically from DB and split by category
        all_frames = await frame_repo.get_all_dicts(db)
        active_frames = [
            f for f in all_frames
            if (f.get("stock_status") or "IN_STOCK").upper() != "OUT_OF_STOCK"
        ]
        normal_frames = [
            f for f in active_frames
            if "sun" not in (f.get("category") or "Normal Glasses").lower()
        ]
        sunglasses_frames = [
            f for f in active_frames
            if "sun" in (f.get("category") or "Normal Glasses").lower()
        ]

        pref_category = (customer_preferences or {}).get("category") if isinstance(customer_preferences, dict) else None
        primary_catalog = (
            sunglasses_frames
            if pref_category and "sun" in str(pref_category).lower()
            else normal_frames
        )

        # 2. Run the AI Computer Vision pipeline ONCE
        result = self.pipeline.process_image(
            image=image,
            customer_preferences=customer_preferences,
            frames_catalog=primary_catalog,
            left_image=left_image,
            right_image=right_image,
        )

        if not result.get("success", False):
            return result

        analysis_id = result["analysisId"]
        profile = result["profile"]

        # Rank both categories independently using the exact same customer profile
        normal_recs = (
            self.pipeline.recommendation_engine.rank_frames(
                frames=normal_frames,
                profile=profile,
                customer_preferences=customer_preferences,
                top_k=12,
            )
            if normal_frames
            else []
        )
        sunglasses_recs = (
            self.pipeline.recommendation_engine.rank_frames(
                frames=sunglasses_frames,
                profile=profile,
                customer_preferences=customer_preferences,
                top_k=12,
            )
            if sunglasses_frames
            else []
        )
        recommendations = (
            sunglasses_recs
            if pref_category and "sun" in str(pref_category).lower()
            else normal_recs
        )

        # 3. Optionally save temporary photo for user session preview (ephemeral)
        saved_uri = None
        try:
            saved_uri = await storage_service.save_file(image_bytes, filename, subfolder="temp_faces")
        except Exception:
            saved_uri = None

        # 4. Persist analysis session to database
        primary_shape = profile.get("faceShape", {}).get("primaryShape", "OVAL")
        confidence = profile.get("faceShape", {}).get("confidence", 0.90)
        quality_score = profile.get("photoQuality", {}).get("overallScore", 90)

        await analysis_repo.create(
            db=db,
            analysis_id=analysis_id,
            session_id=session_id,
            image_path=saved_uri,
            quality_score=quality_score,
            primary_face_shape=primary_shape,
            confidence=confidence,
            appearance_profile=profile,
            customer_preferences=customer_preferences
        )

        # 5. Persist recommendations for both categories
        combined_recs = normal_recs + sunglasses_recs
        if combined_recs:
            await analysis_repo.save_recommendations(
                db=db,
                analysis_id=analysis_id,
                recommendations=combined_recs
            )

        return {
            "success": True,
            "analysisId": analysis_id,
            "imagePath": saved_uri,
            "profile": profile,
            "topRecommendations": recommendations,
            "normalGlassesRecommendations": normal_recs,
            "sunglassesRecommendations": sunglasses_recs,
        }

    async def get_analysis_by_id(self, db: AsyncSession, analysis_id: str) -> Optional[Dict[str, Any]]:
        record = await analysis_repo.get_by_id(db, analysis_id)
        if not record:
            return None

        # Dynamically retrieve and rank active frames separately per category so
        # Admin additions, edits, and deletions immediately reflect without cross-contamination.
        all_frames = await frame_repo.get_all_dicts(db)
        active_frames = [
            f for f in all_frames
            if (f.get("stock_status") or "IN_STOCK").upper() != "OUT_OF_STOCK"
        ]
        normal_frames = [
            f for f in active_frames
            if "sun" not in (f.get("category") or "Normal Glasses").lower()
        ]
        sunglasses_frames = [
            f for f in active_frames
            if "sun" in (f.get("category") or "Normal Glasses").lower()
        ]
        pref_category = (
            record.customer_preferences.get("category")
            if isinstance(record.customer_preferences, dict)
            else None
        )

        if record.appearance_profile:
            normal_recs = (
                self.pipeline.recommendation_engine.rank_frames(
                    frames=normal_frames,
                    profile=record.appearance_profile,
                    customer_preferences=record.customer_preferences,
                    top_k=12,
                )
                if normal_frames
                else []
            )
            sunglasses_recs = (
                self.pipeline.recommendation_engine.rank_frames(
                    frames=sunglasses_frames,
                    profile=record.appearance_profile,
                    customer_preferences=record.customer_preferences,
                    top_k=12,
                )
                if sunglasses_frames
                else []
            )
            formatted_recs = (
                sunglasses_recs
                if pref_category and "sun" in str(pref_category).lower()
                else normal_recs
            )
        else:
            recs = await analysis_repo.get_recommendations(db, analysis_id)
            normal_recs = []
            sunglasses_recs = []
            for r in recs:
                frame = await frame_repo.get_by_id(db, r.frame_id)
                if not frame:
                    continue
                cat = getattr(frame, "category", None) or "Normal Glasses"
                entry = {
                    "frameId": r.frame_id,
                    "frameName": frame.name,
                    "brand": frame.brand or "",
                    "matchScore": r.match_score,
                    "breakdown": r.breakdown,
                    "explanation": r.explanation,
                    "shape": frame.shape,
                    "category": cat,
                    "color": frame.color,
                    "size": frame.size,
                    "price": frame.price,
                    "image_url": frame.image_url,
                    "tryon_asset_url": frame.tryon_asset_url or frame.image_url,
                }
                if "sun" in cat.lower():
                    sunglasses_recs.append(entry)
                else:
                    normal_recs.append(entry)
            formatted_recs = (
                sunglasses_recs
                if pref_category and "sun" in str(pref_category).lower()
                else normal_recs
            )

        return {
            "analysisId": record.id,
            "sessionId": record.session_id,
            "qualityScore": record.quality_score,
            "primaryFaceShape": record.primary_face_shape,
            "confidence": record.confidence,
            "appearanceProfile": record.appearance_profile,
            "customerPreferences": record.customer_preferences,
            "createdAt": record.created_at.isoformat() if record.created_at else None,
            "topRecommendations": formatted_recs,
            "normalGlassesRecommendations": normal_recs,
            "sunglassesRecommendations": sunglasses_recs,
        }

    async def delete_analysis_for_privacy(self, db: AsyncSession, analysis_id: str) -> bool:
        record = await analysis_repo.get_by_id(db, analysis_id)
        if not record:
            return False
        if record.image_path:
            await storage_service.delete_file(record.image_path)
        return await analysis_repo.delete_by_id(db, analysis_id)

analysis_service = AnalysisService()
