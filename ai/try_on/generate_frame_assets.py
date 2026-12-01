"""
One-time runner: generate realistic transparent PNG spectacle frame assets
for every frame in the database.

Run from the project root:
    python -m ai.try_on.generate_frame_assets

Or directly:
    python ai/try_on/generate_frame_assets.py
"""

from __future__ import annotations

import asyncio
import os
import sys

# Ensure project root is in path
_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _root not in sys.path:
    sys.path.insert(0, _root)

OUTPUT_DIR = os.path.join(_root, "storage", "frames")


async def generate_all():
    from backend.app.core.database import AsyncSessionLocal
    from sqlalchemy.future import select
    from backend.app.models.frame import Frame
    from ai.try_on.frame_asset_generator import frame_asset_gen, color_name_to_hex

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Frame))
        frames = result.scalars().all()

    print(f"[Frame Asset Generator] Found {len(frames)} frames. Generating PNGs...")

    generated = 0
    skipped = 0
    errors = 0

    for frame in frames:
        out_path = os.path.join(OUTPUT_DIR, f"{frame.id}.png")
        if os.path.exists(out_path):
            skipped += 1
            continue
        try:
            hex_color = color_name_to_hex(frame.color or "")
            img = frame_asset_gen.generate(
                shape=frame.shape or "Rectangle",
                color=hex_color,
                material=frame.material or "Acetate",
            )
            img.save(out_path, format="PNG", optimize=True)
            print(f"  [OK] {frame.id}: {frame.name} ({frame.shape}, {frame.color})")
            generated += 1
        except Exception as e:
            print(f"  [ERR] {frame.id}: {frame.name} -- ERROR: {e}")
            errors += 1

    print(f"\n[Done] Generated: {generated}  |  Skipped (existing): {skipped}  |  Errors: {errors}")
    print(f"       Assets saved to: {OUTPUT_DIR}")


def main():
    asyncio.run(generate_all())


if __name__ == "__main__":
    main()
