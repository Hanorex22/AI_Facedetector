import asyncio
import sys
import os

# Add root directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func, text

from backend.app.core.database import engine, Base, AsyncSessionLocal
from backend.app.models.brand import Brand
from backend.app.models.frame import Frame
from backend.app.models.user import User
from backend.app.core.security import get_password_hash
from database.seed_data import SEED_BRANDS, SEED_FRAMES

async def _migrate_frames_columns(conn):
    """Safely add new lens management columns to existing frames table if missing."""
    try:
        res = await conn.execute(text("PRAGMA table_info(frames)"))
        existing_cols = {row[1] for row in res.fetchall()}
        migrations = {
            "lens_shape": "ALTER TABLE frames ADD COLUMN lens_shape VARCHAR(50)",
            "additional_image_1": "ALTER TABLE frames ADD COLUMN additional_image_1 VARCHAR(500)",
            "additional_image_2": "ALTER TABLE frames ADD COLUMN additional_image_2 VARCHAR(500)",
        }
        for col, ddl in migrations.items():
            if col not in existing_cols:
                await conn.execute(text(ddl))
    except Exception as e:
        print(f"Column migration notice: {e}")


async def init_database():
    print("Connecting to database and creating tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await _migrate_frames_columns(conn)
    print("Database tables initialized successfully.")

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(func.count(Frame.id)))
        count = result.scalar() or 0
        if count > 0:
            print(f"Database already contains {count} frames. Skipping seed.")
            return

        print("Seeding initial brands and frames...")
        for b_data in SEED_BRANDS:
            brand = Brand(
                id=b_data["id"],
                name=b_data["name"],
                origin_country=b_data["origin_country"],
                description=b_data.get("description")
            )
            db.add(brand)
        await db.commit()

        for f_data in SEED_FRAMES:
            frame = Frame(
                id=f_data["id"],
                name=f_data["name"],
                brand=f_data["brand"],
                brand_id=f_data.get("brand_id"),
                shape=f_data["shape"],
                color=f_data["color"],
                color_family=f_data["color_family"],
                size=f_data["size"],
                material=f_data["material"],
                style=f_data["style"],
                price=f_data["price"],
                stock_status=f_data.get("stock_status", "IN_STOCK"),
                image_url=f_data["image_url"],
                tryon_asset_url=f_data.get("tryon_asset_url"),
                description=f_data.get("description"),
                compatibility=f_data.get("compatibility"),
                is_featured=f_data.get("is_featured", False)
            )
            db.add(frame)
        await db.commit()

        admin_user = User(
            email="admin@spectacleadvisor.ai",
            hashed_password=get_password_hash("AdminAdvisor2026!"),
            full_name="Platform Administrator",
            role="admin"
        )
        db.add(admin_user)
        await db.commit()

        print(f"Successfully seeded {len(SEED_FRAMES)} frames and brands!")

if __name__ == "__main__":
    asyncio.run(init_database())
