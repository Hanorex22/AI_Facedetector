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
from backend.app.models.frame import Frame, FrameImage
from backend.app.models.user import User
from backend.app.core.security import get_password_hash
from database.seed_data import SEED_BRANDS, SEED_FRAMES

async def init_database():
    print("Connecting to database and creating tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Safe additive schema migration for existing SQLite/SQL databases
        try:
            res = await conn.execute(text("PRAGMA table_info(frames)"))
            cols = {row[1] for row in res.fetchall()}
            if "category" not in cols:
                await conn.execute(
                    text("ALTER TABLE frames ADD COLUMN category VARCHAR(50) NOT NULL DEFAULT 'Normal Glasses'")
                )
        except Exception:
            pass
    print("Database tables initialized successfully.")

    async with AsyncSessionLocal() as db:
        # Check if frames already exist
        result = await db.execute(select(func.count(Frame.id)))
        count = result.scalar() or 0
        if count > 0:
            print(f"Database already contains {count} frames. Skipping seed.")
            return

        print("Seeding initial brands and frames...")
        # 1. Seed Brands
        for b_data in SEED_BRANDS:
            brand = Brand(
                id=b_data["id"],
                name=b_data["name"],
                origin_country=b_data["origin_country"],
                description=b_data.get("description")
            )
            db.add(brand)
        await db.commit()

        # 2. Seed Frames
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

        # 3. Seed default Admin and Staff users
        admin_user = User(
            email="admin@spectacleadvisor.ai",
            hashed_password=get_password_hash("AdminAdvisor2026!"),
            full_name="Platform Administrator",
            role="admin"
        )
        staff_user = User(
            email="optometrist@spectacleadvisor.ai",
            hashed_password=get_password_hash("StaffAdvisor2026!"),
            full_name="Consulting Optometrist",
            role="staff"
        )
        db.add(admin_user)
        db.add(staff_user)
        await db.commit()

        print(f"Successfully seeded {len(SEED_FRAMES)} frames, {len(SEED_BRANDS)} brands, and default administrative accounts!")

if __name__ == "__main__":
    asyncio.run(init_database())
