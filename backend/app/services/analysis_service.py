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
        customer_preferences: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        image = self._decode_image(image_bytes)
        if image is None:
            return {
                "success": False,
                "analysisId": "",
                "errorMessage": "Invalid image file format. Please upload a JPEG, PNG, or WebP photo."
            }

        # 1. Fetch current frames catalog from DB for scoring
        catalog_frames = await frame_repo.get_all_dicts(db)

        # 2. Run the AI Computer Vision pipeline
        result = self.pipeline.process_image(
            image=image,
            customer_preferences=customer_preferences,
            frames_catalog=catalog_frames
        )

        if not result.get("success", False):
            return result

        analysis_id = result["analysisId"]
        profile = result["profile"]
        recommendations = result.get("topRecommendations", [])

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

        # 5. Persist recommendations
        if recommendations:
            await analysis_repo.save_recommendations(
                db=db,
                analysis_id=analysis_id,
                recommendations=recommendations
            )

        return {
            "success": True,
            "analysisId": analysis_id,
            "imagePath": saved_uri,
            "profile": profile,
            "topRecommendations": recommendations
        }

    async def get_analysis_by_id(self, db: AsyncSession, analysis_id: str) -> Optional[Dict[str, Any]]:
        record = await analysis_repo.get_by_id(db, analysis_id)
        if not record:
            return None
        
        recs = await analysis_repo.get_recommendations(db, analysis_id)
        # Fetch frame details for each recommendation
        formatted_recs = []
        for r in recs:
            frame = await frame_repo.get_by_id(db, r.frame_id)
            formatted_recs.append({
                "frameId": r.frame_id,
                "frameName": frame.name if frame else "Spectacle Frame",
                "brand": frame.brand if frame else "Artisan Eyewear",
                "matchScore": r.match_score,
                "breakdown": r.breakdown,
                "explanation": r.explanation,
                "shape": frame.shape if frame else "",
                "color": frame.color if frame else "",
                "size": frame.size if frame else "",
                "price": frame.price if frame else 180.0,
                "image_url": frame.image_url if frame else "",
                "tryon_asset_url": frame.tryon_asset_url or (frame.image_url if frame else "")
            })

        return {
            "analysisId": record.id,
            "sessionId": record.session_id,
            "qualityScore": record.quality_score,
            "primaryFaceShape": record.primary_face_shape,
            "confidence": record.confidence,
            "appearanceProfile": record.appearance_profile,
            "customerPreferences": record.customer_preferences,
            "createdAt": record.created_at.isoformat() if record.created_at else None,
            "topRecommendations": formatted_recs
        }

    async def delete_analysis_for_privacy(self, db: AsyncSession, analysis_id: str) -> bool:
        record = await analysis_repo.get_by_id(db, analysis_id)
        if not record:
            return False
        if record.image_path:
            await storage_service.delete_file(record.image_path)
        return await analysis_repo.delete_by_id(db, analysis_id)

analysis_service = AnalysisService()
