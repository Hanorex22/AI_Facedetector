from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func, delete
from ..models.analysis import Analysis
from ..models.recommendation import Recommendation
from ..models.frame import Frame

class AnalysisRepository:
    async def create(
        self,
        db: AsyncSession,
        analysis_id: str,
        session_id: str,
        image_path: Optional[str],
        quality_score: int,
        primary_face_shape: str,
        confidence: float,
        appearance_profile: Dict[str, Any],
        customer_preferences: Optional[Dict[str, Any]] = None
    ) -> Analysis:
        analysis = Analysis(
            id=analysis_id,
            session_id=session_id,
            image_path=image_path,
            quality_score=quality_score,
            primary_face_shape=primary_face_shape,
            confidence=confidence,
            appearance_profile=appearance_profile,
            customer_preferences=customer_preferences
        )
        db.add(analysis)
        await db.commit()
        await db.refresh(analysis)
        return analysis

    async def get_by_id(self, db: AsyncSession, analysis_id: str) -> Optional[Analysis]:
        result = await db.execute(select(Analysis).where(Analysis.id == analysis_id, Analysis.is_deleted == False))
        return result.scalars().first()

    async def delete_by_id(self, db: AsyncSession, analysis_id: str) -> bool:
        analysis = await self.get_by_id(db, analysis_id)
        if not analysis:
            return False
        analysis.is_deleted = True
        await db.commit()
        return True

    async def save_recommendations(
        self,
        db: AsyncSession,
        analysis_id: str,
        recommendations: List[Dict[str, Any]]
    ):
        for rank, rec in enumerate(recommendations, start=1):
            db_rec = Recommendation(
                analysis_id=analysis_id,
                frame_id=rec["frameId"],
                rank=rank,
                match_score=rec["matchScore"],
                breakdown=rec["breakdown"],
                explanation=rec["explanation"]
            )
            db.add(db_rec)
        await db.commit()

    async def get_recommendations(self, db: AsyncSession, analysis_id: str) -> List[Recommendation]:
        result = await db.execute(
            select(Recommendation).where(Recommendation.analysis_id == analysis_id).order_by(Recommendation.rank.asc())
        )
        return list(result.scalars().all())

    async def get_analytics_summary(self, db: AsyncSession) -> Dict[str, Any]:
        # Total analyses
        total_res = await db.execute(select(func.count(Analysis.id)).where(Analysis.is_deleted == False))
        total_analyses = total_res.scalar() or 0

        # Avg quality & confidence
        avg_q_res = await db.execute(select(func.avg(Analysis.quality_score)).where(Analysis.is_deleted == False))
        avg_quality = float(avg_q_res.scalar() or 92.0)

        # Most common face shapes
        shape_res = await db.execute(
            select(Analysis.primary_face_shape, func.count(Analysis.id))
            .where(Analysis.is_deleted == False)
            .group_by(Analysis.primary_face_shape)
            .order_by(func.count(Analysis.id).desc())
            .limit(5)
        )
        popular_shapes = [{"shape": row[0], "count": row[1]} for row in shape_res.all()]

        # Total frames in catalog
        frames_count_res = await db.execute(select(func.count(Frame.id)))
        total_frames = frames_count_res.scalar() or 0

        return {
            "totalAnalyses": total_analyses,
            "averageQualityScore": round(avg_quality, 1),
            "popularShapes": popular_shapes,
            "totalFramesInCatalog": total_frames,
            "systemStatus": "Healthy"
        }

analysis_repo = AnalysisRepository()
