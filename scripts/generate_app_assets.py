"""
Generate professional, cross-platform brand assets for AI Spectacle Advisor:
- Web/PWA icons (16, 32, 48, 64, 128, 192, 512, apple-touch-icon)
- Desktop Windows multi-resolution icon (icon.ico)
- Desktop Linux/Mac icon (icon.png)
- Mobile Android mipmap icons (mdpi, hdpi, xhdpi, xxhdpi, xxxhdpi)
- Mobile Splash screen (drawable/splash.png and frontend/public/splash.png)
"""

import os
import math
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PUBLIC_DIR = os.path.join(ROOT_DIR, "frontend", "public")
RESOURCES_DIR = os.path.join(ROOT_DIR, "resources")
ANDROID_RES_DIR = os.path.join(ROOT_DIR, "android", "app", "src", "main", "res")

os.makedirs(PUBLIC_DIR, exist_ok=True)
os.makedirs(RESOURCES_DIR, exist_ok=True)


def draw_master_icon(size: int = 1024) -> Image.Image:
    """Draws an ultra-crisp, luxury AI Spectacle Advisor master emblem."""
    # RGBA image with dark luxury obsidian background
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Scale factor relative to 1024
    s = size / 1024.0

    # 1. Outer rounded container or luxury circle
    cx, cy = size // 2, size // 2
    r_outer = int(480 * s)

    # Gradient-like layered outer rings
    for offset in range(int(24 * s), 0, -int(3 * s)):
        alpha = int(35 + (offset / (24 * s)) * 60)
        draw.ellipse(
            [cx - r_outer - offset, cy - r_outer - offset, cx + r_outer + offset, cy + r_outer + offset],
            fill=(212, 175, 55, alpha) # Gold ambient halo
        )

    # Main disc - Deep Obsidian Navy
    draw.ellipse(
        [cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer],
        fill=(11, 15, 23, 255),
        outline=(212, 175, 55, 220), # Gold rim
        width=int(14 * s)
    )

    # Subtle inner cyber grid ring
    r_inner = int(420 * s)
    draw.ellipse(
        [cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner],
        outline=(56, 189, 248, 60), # Cyan tech accent
        width=int(3 * s)
    )

    # 2. Biometric Facial Tracking Mesh Points (Background constellation)
    points = [
        (cx - 300 * s, cy - 140 * s),
        (cx - 200 * s, cy - 200 * s),
        (cx - 80 * s, cy - 180 * s),
        (cx, cy - 160 * s),
        (cx + 80 * s, cy - 180 * s),
        (cx + 200 * s, cy - 200 * s),
        (cx + 300 * s, cy - 140 * s),
        # Lower cheek anchors
        (cx - 260 * s, cy + 180 * s),
        (cx - 130 * s, cy + 240 * s),
        (cx, cy + 260 * s),
        (cx + 130 * s, cy + 240 * s),
        (cx + 260 * s, cy + 180 * s),
    ]

    # Draw delicate mesh lines
    for i in range(len(points)):
        for j in range(i + 1, len(points)):
            p1, p2 = points[i], points[j]
            dist = math.hypot(p1[0] - p2[0], p1[1] - p2[1])
            if dist < 260 * s:
                draw.line([p1, p2], fill=(56, 189, 248, 45), width=max(1, int(2 * s)))

    # Draw biometric nodes
    for px, py in points:
        pr = int(6 * s)
        draw.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(56, 189, 248, 160))

    # 3. High-End Metallic Spectacles
    # Left eye frame center & Right eye frame center
    lens_w = int(240 * s)
    lens_h = int(170 * s)
    lens_y = int(cy - 20 * s)
    left_x = int(cx - 165 * s)
    right_x = int(cx + 165 * s)

    # Lens glass fill (slight optical tint + refraction highlight)
    for lx in [left_x, right_x]:
        draw.ellipse(
            [lx - lens_w // 2, lens_y - lens_h // 2, lx + lens_w // 2, lens_y + lens_h // 2],
            fill=(24, 40, 65, 180)
        )
        # Specular anti-reflective glint
        glint_w = int(lens_w * 0.45)
        glint_h = int(lens_h * 0.28)
        draw.ellipse(
            [lx - int(40 * s) - glint_w // 2, lens_y - int(30 * s) - glint_h // 2,
             lx - int(40 * s) + glint_w // 2, lens_y - int(30 * s) + glint_h // 2],
            fill=(255, 255, 255, 45)
        )

    # Frame Rims (Gold luxury finish)
    rim_thickness = int(18 * s)
    for lx in [left_x, right_x]:
        draw.ellipse(
            [lx - lens_w // 2, lens_y - lens_h // 2, lx + lens_w // 2, lens_y + lens_h // 2],
            outline=(229, 192, 123, 255),
            width=rim_thickness
        )
        # Inner rim highlight
        draw.ellipse(
            [lx - lens_w // 2 + rim_thickness // 2, lens_y - lens_h // 2 + rim_thickness // 2,
             lx + lens_w // 2 - rim_thickness // 2, lens_y + lens_h // 2 - rim_thickness // 2],
            outline=(255, 235, 175, 200),
            width=max(1, int(3 * s))
        )

    # Bridge connecting frames
    bridge_start = (left_x + lens_w // 2 - int(10 * s), lens_y - int(10 * s))
    bridge_end = (right_x - lens_w // 2 + int(10 * s), lens_y - int(10 * s))
    # Elegant curved bridge
    bridge_pts = []
    for step in range(21):
        t = step / 20.0
        bx = bridge_start[0] + (bridge_end[0] - bridge_start[0]) * t
        by = bridge_start[1] - math.sin(t * math.pi) * int(24 * s)
        bridge_pts.append((bx, by))
    draw.line(bridge_pts, fill=(229, 192, 123, 255), width=int(16 * s))

    # Temple hinges (outer lugs)
    draw.rounded_rectangle(
        [left_x - lens_w // 2 - int(45 * s), lens_y - int(25 * s), left_x - lens_w // 2 + int(5 * s), lens_y - int(5 * s)],
        radius=int(6 * s), fill=(212, 175, 55, 255)
    )
    draw.rounded_rectangle(
        [right_x + lens_w // 2 - int(5 * s), lens_y - int(25 * s), right_x + lens_w // 2 + int(45 * s), lens_y - int(5 * s)],
        radius=int(6 * s), fill=(212, 175, 55, 255)
    )

    # 4. Center AI Focus / Iris Core
    iris_r = int(18 * s)
    for lx in [left_x, right_x]:
        draw.ellipse([lx - iris_r, lens_y - iris_r, lx + iris_r, lens_y + iris_r], fill=(56, 189, 248, 240))
        # Center white twinkle
        twinkle = int(6 * s)
        draw.ellipse([lx - twinkle, lens_y - twinkle, lx + twinkle, lens_y + twinkle], fill=(255, 255, 255, 255))

    return img


def draw_splash_screen(width: int = 1080, height: int = 1920) -> Image.Image:
    """Draws a vertical mobile & desktop splash screen."""
    splash = Image.new("RGBA", (width, height), (11, 15, 23, 255))
    draw = ImageDraw.Draw(splash)

    # Radial background glow in center
    cx, cy = width // 2, int(height * 0.42)
    for r in range(int(width * 0.7), 0, -20):
        alpha = int((1.0 - (r / (width * 0.7))) * 50)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(24, 45, 80, alpha))

    # Place emblem in center
    emblem_size = int(width * 0.52)
    emblem = draw_master_icon(emblem_size)
    splash.paste(emblem, (cx - emblem_size // 2, cy - emblem_size // 2), emblem)

    # Title and subtitle text
    # Draw decorative title
    title_y = cy + emblem_size // 2 + 50
    # Gold decorative separator
    sep_w = int(width * 0.35)
    draw.line([(cx - sep_w // 2, title_y), (cx + sep_w // 2, title_y)], fill=(212, 175, 55, 180), width=3)

    return splash


def main():
    print("Generating Master 1024x1024 Emblem...")
    master_1024 = draw_master_icon(1024)

    # Save to public and resources
    master_1024.save(os.path.join(PUBLIC_DIR, "icon-512.png"), format="PNG")
    master_1024.save(os.path.join(RESOURCES_DIR, "icon.png"), format="PNG")

    # Generate standard web sizes
    sizes = [16, 32, 48, 64, 128, 180, 192, 512]
    ico_images = []

    for sz in sizes:
        resized = master_1024.resize((sz, sz), Image.Resampling.LANCZOS)
        if sz == 180:
            resized.save(os.path.join(PUBLIC_DIR, "apple-touch-icon.png"), format="PNG")
        elif sz in [16, 32, 48, 64, 128, 192, 512]:
            resized.save(os.path.join(PUBLIC_DIR, f"icon-{sz}.png"), format="PNG")

        if sz in [16, 32, 48, 64, 128, 256]:
            ico_images.append(master_1024.resize((sz, sz), Image.Resampling.LANCZOS))

    # Add 256 for ICO
    ico_images.append(master_1024.resize((256, 256), Image.Resampling.LANCZOS))

    # Windows .ico in public and resources
    print("Saving Windows multi-size .ico files...")
    ico_images[0].save(
        os.path.join(PUBLIC_DIR, "favicon.ico"),
        format="ICO",
        sizes=[(img.width, img.height) for img in ico_images]
    )
    ico_images[0].save(
        os.path.join(RESOURCES_DIR, "icon.ico"),
        format="ICO",
        sizes=[(img.width, img.height) for img in ico_images]
    )

    # Android mipmap icons
    android_mipmaps = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 72,
        "mipmap-xhdpi": 96,
        "mipmap-xxhdpi": 144,
        "mipmap-xxxhdpi": 192,
    }

    print("Generating Android mipmap launcher icons...")
    for folder, dim in android_mipmaps.items():
        folder_path = os.path.join(ANDROID_RES_DIR, folder)
        os.makedirs(folder_path, exist_ok=True)
        mip_img = master_1024.resize((dim, dim), Image.Resampling.LANCZOS)
        mip_img.save(os.path.join(folder_path, "ic_launcher.png"), format="PNG")
        mip_img.save(os.path.join(folder_path, "ic_launcher_round.png"), format="PNG")

    # Splash screens
    print("Generating Splash screens...")
    splash = draw_splash_screen(1080, 1920)
    splash.save(os.path.join(PUBLIC_DIR, "splash.png"), format="PNG")
    splash.save(os.path.join(RESOURCES_DIR, "splash.png"), format="PNG")

    drawable_dir = os.path.join(ANDROID_RES_DIR, "drawable")
    os.makedirs(drawable_dir, exist_ok=True)
    splash.save(os.path.join(drawable_dir, "splash.png"), format="PNG")

    print("All production brand assets generated successfully!")


if __name__ == "__main__":
    main()
