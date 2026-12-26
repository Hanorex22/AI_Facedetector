"""
Photorealistic Spectacle Frame PNG Asset Generator.

Generates transparent-background RGBA PNG images for every spectacle frame
shape using Pillow + NumPy. Output is 600×220 pixels at 96 DPI, suitable
for canvas overlay try-on at HD resolution.

Material properties encoded:
  - Acetate  : thick stroke (14px), rich fill, slightly matte sheen
  - Metal    : thin stroke (6px), bright metallic gradient
  - Titanium : ultra-thin stroke (5px), brushed silver gradient
  - Rimless  : 2px dashed stroke, minimalist
  - Default  : 10px stroke

Usage:
    from ai.try_on.frame_asset_generator import FrameAssetGenerator
    gen = FrameAssetGenerator()
    img = gen.generate(shape="Wayfarer", color="#8B4513", material="Acetate")
    img.save("output.png")
"""

from __future__ import annotations

import io
import math
from typing import Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# ---------------------------------------------------------------------------
# Colour helpers
# ---------------------------------------------------------------------------

def _hex_to_rgba(hex_color: str, alpha: int = 255) -> Tuple[int, int, int, int]:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (r, g, b, alpha)

def _lighten(rgb: Tuple[int, int, int], factor: float = 0.35) -> Tuple[int, int, int]:
    return tuple(min(255, int(c + (255 - c) * factor)) for c in rgb)  # type: ignore

def _darken(rgb: Tuple[int, int, int], factor: float = 0.35) -> Tuple[int, int, int]:
    return tuple(max(0, int(c * (1 - factor))) for c in rgb)  # type: ignore


# ---------------------------------------------------------------------------
# Shape path helpers  (all coordinates in 600×220 canvas space)
# ---------------------------------------------------------------------------

W, H = 600, 220   # canvas dimensions
CX = W // 2       # horizontal center
CY = H // 2       # vertical center = 110

# Eye horizontal centers
LCX = 150         # left lens center x
RCX = 450         # right lens center x
ECY = 100         # eye center y (slightly above canvas center)

# Temple stub endpoints
LT_START = (25, 78)
LT_END   = (2, 90)
RT_START = (575, 78)
RT_END   = (598, 90)


def _temple_lines(draw: ImageDraw.ImageDraw, color: Tuple, stroke: int) -> None:
    """Draw left and right temple stubs."""
    draw.line([LT_START, LT_END], fill=color, width=stroke)
    draw.line([RT_START, RT_END], fill=color, width=stroke)


def _bridge(draw: ImageDraw.ImageDraw, color: Tuple, stroke: int,
            lx: int, rx: int, cy: int, style: str = "curved") -> None:
    """Draw nose bridge between lens rims."""
    if style == "straight":
        draw.line([(lx, cy), (rx, cy)], fill=color, width=stroke)
    else:
        # Quadratic Bezier approximated as a polyline
        pts = []
        for t in range(21):
            tt = t / 20.0
            bx = (1 - tt) ** 2 * lx + 2 * (1 - tt) * tt * CX + tt ** 2 * rx
            by = (1 - tt) ** 2 * cy + 2 * (1 - tt) * tt * (cy - 14) + tt ** 2 * cy
            pts.append((int(bx), int(by)))
        draw.line(pts, fill=color, width=stroke)


# ---------------------------------------------------------------------------
# Individual shape drawers
# ---------------------------------------------------------------------------

def _draw_round(draw: ImageDraw.ImageDraw, fc: Tuple, stroke: int) -> None:
    r = 68
    draw.ellipse([LCX - r, ECY - r, LCX + r, ECY + r], outline=fc, width=stroke)
    draw.ellipse([RCX - r, ECY - r, RCX + r, ECY + r], outline=fc, width=stroke)
    _bridge(draw, fc, stroke, LCX + r, RCX - r, ECY - 2, "curved")
    _temple_lines(draw, fc, stroke)


def _draw_oval(draw: ImageDraw.ImageDraw, fc: Tuple, stroke: int) -> None:
    rx, ry = 78, 58
    draw.ellipse([LCX - rx, ECY - ry, LCX + rx, ECY + ry], outline=fc, width=stroke)
    draw.ellipse([RCX - rx, ECY - ry, RCX + rx, ECY + ry], outline=fc, width=stroke)
    _bridge(draw, fc, stroke, LCX + rx, RCX - rx, ECY - 4, "curved")
    _temple_lines(draw, fc, stroke)


def _draw_rectangle(draw: ImageDraw.ImageDraw, fc: Tuple, stroke: int) -> None:
    lw, lh, r = 148, 90, 12
    draw.rounded_rectangle([LCX - lw//2, ECY - lh//2, LCX + lw//2, ECY + lh//2],
                            radius=r, outline=fc, width=stroke)
    draw.rounded_rectangle([RCX - lw//2, ECY - lh//2, RCX + lw//2, ECY + lh//2],
                            radius=r, outline=fc, width=stroke)
    _bridge(draw, fc, stroke, LCX + lw//2, RCX - lw//2, ECY - 4, "straight")
    _temple_lines(draw, fc, stroke)


def _draw_square(draw: ImageDraw.ImageDraw, fc: Tuple, stroke: int) -> None:
    s = 118
    r = 16
    draw.rounded_rectangle([LCX - s//2, ECY - s//2, LCX + s//2, ECY + s//2],
                            radius=r, outline=fc, width=stroke)
    draw.rounded_rectangle([RCX - s//2, ECY - s//2, RCX + s//2, ECY + s//2],
                            radius=r, outline=fc, width=stroke)
    _bridge(draw, fc, stroke, LCX + s//2, RCX - s//2, ECY, "straight")
    _temple_lines(draw, fc, stroke)


def _draw_wayfarer(draw: ImageDraw.ImageDraw, fc: Tuple, stroke: int) -> None:
    """Trapezoidal wayfarer: wider top, narrower bottom, slight inward curve."""
    def wayfarer_poly(cx: int) -> list:
        w_top, w_bot, h = 140, 120, 100
        top_y = ECY - 55
        bot_y = ECY + 45
        return [
            (cx - w_top//2, top_y),
            (cx + w_top//2, top_y),
            (cx + w_bot//2, bot_y),
            (cx - w_bot//2, bot_y),
        ]
    draw.polygon(wayfarer_poly(LCX), outline=fc, width=stroke)
    draw.polygon(wayfarer_poly(RCX), outline=fc, width=stroke)
    _bridge(draw, fc, stroke, LCX + 60, RCX - 60, ECY - 44, "curved")
    _temple_lines(draw, fc, stroke)


def _draw_aviator(draw: ImageDraw.ImageDraw, fc: Tuple, stroke: int) -> None:
    """Classic aviator: flat top, teardrop bottom."""
    def aviator_poly(cx: int) -> list:
        w, h_top, h_bot = 138, 38, 80
        top_y = ECY - h_top
        pts = []
        # flat top bar
        pts.append((cx - w//2, top_y))
        pts.append((cx + w//2, top_y))
        # teardrop bottom arc (12 points)
        for i in range(13):
            a = math.pi * i / 12  # 0 → π (bottom semicircle)
            px = cx + int((w//2) * math.cos(math.pi - a))
            py = ECY + int(h_bot * math.sin(a))
            pts.append((px, py))
        return pts
    draw.polygon(aviator_poly(LCX), outline=fc, width=stroke - 2 if stroke > 4 else stroke)
    draw.polygon(aviator_poly(RCX), outline=fc, width=stroke - 2 if stroke > 4 else stroke)
    # double bridge bar
    bridge_y = ECY - 32
    draw.line([(LCX + 69, bridge_y), (RCX - 69, bridge_y)], fill=fc, width=stroke)
    bridge_y2 = ECY - 18
    _bridge(draw, fc, stroke, LCX + 69, RCX - 69, bridge_y2, "curved")
    _temple_lines(draw, fc, stroke)


def _draw_cat_eye(draw: ImageDraw.ImageDraw, fc: Tuple, stroke: int) -> None:
    """Cat eye: upsweep on outer corner."""
    def cat_poly(cx: int, flip: bool = False) -> list:
        w, h = 140, 100
        x0 = cx - w // 2
        x1 = cx + w // 2
        y_inner = ECY - 20
        y_outer = ECY - 55  # lifted outer corner
        y_bot = ECY + 45
        pts = [
            (x0, y_inner),       # inner top (lower)
            (x1, y_outer),       # outer top (lifted)
            (x1, y_bot),         # outer bottom
            (x0, y_bot),         # inner bottom
        ]
        return pts
    draw.polygon(cat_poly(LCX), outline=fc, width=stroke)
    draw.polygon(cat_poly(RCX), outline=fc, width=stroke)
    _bridge(draw, fc, stroke, LCX + 70, RCX - 70, ECY - 18, "curved")
    _temple_lines(draw, fc, stroke)


def _draw_browline(draw: ImageDraw.ImageDraw, fc: Tuple, stroke: int) -> None:
    """Browline: thick top bar, thin bottom rim."""
    lw, lh, r = 148, 88, 10
    top_y = ECY - lh // 2

    for cx in (LCX, RCX):
        # Thick browline (top half)
        draw.rounded_rectangle(
            [cx - lw//2, top_y, cx + lw//2, top_y + lh // 2],
            radius=r, outline=fc, width=stroke + 4)
        # Thin lower rim
        draw.rounded_rectangle(
            [cx - lw//2, top_y + lh//2 - 2, cx + lw//2, top_y + lh],
            radius=4, outline=fc, width=max(3, stroke - 4))
    _bridge(draw, fc, stroke, LCX + lw//2, RCX - lw//2, top_y + 6, "curved")
    _temple_lines(draw, fc, stroke)


def _draw_rimless(draw: ImageDraw.ImageDraw, fc: Tuple, stroke: int) -> None:
    """Rimless: only mounting points, bridge, and temples visible."""
    rx, ry = 72, 52
    # Very faint lens outline
    faint = fc[:3] + (50,)
    draw.ellipse([LCX - rx, ECY - ry, LCX + rx, ECY + ry], outline=faint, width=2)
    draw.ellipse([RCX - rx, ECY - ry, RCX + rx, ECY + ry], outline=faint, width=2)
    # Screws / mounts
    for pt in [(LCX + rx, ECY), (RCX - rx, ECY)]:
        draw.ellipse([pt[0]-5, pt[1]-5, pt[0]+5, pt[1]+5], fill=fc)
    _bridge(draw, fc, max(4, stroke - 2), LCX + rx + 4, RCX - rx - 4, ECY - 6, "curved")
    _temple_lines(draw, fc, stroke)


def _draw_geometric(draw: ImageDraw.ImageDraw, fc: Tuple, stroke: int) -> None:
    """Geometric hexagonal lenses."""
    def hex_poly(cx: int) -> list:
        r = 80
        pts = []
        for i in range(6):
            a = math.pi / 6 + i * math.pi / 3
            pts.append((cx + int(r * math.cos(a)), ECY + int(r * 0.85 * math.sin(a))))
        return pts
    draw.polygon(hex_poly(LCX), outline=fc, width=stroke)
    draw.polygon(hex_poly(RCX), outline=fc, width=stroke)
    _bridge(draw, fc, stroke, LCX + 70, RCX - 70, ECY - 4, "straight")
    _temple_lines(draw, fc, stroke)


# ---------------------------------------------------------------------------
# Lens tint fill helpers
# ---------------------------------------------------------------------------

def _fill_lens_region(img: Image.Image, shape: str, tint_rgba: Tuple[int, int, int, int]) -> None:
    """
    Fills the lens interior with a subtle semi-transparent tint to simulate
    optical glass (anti-glare coating). Works on RGBA images.
    """
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    ns = shape.lower()
    rx, ry = 72, 52
    lh = 88

    if "round" in ns:
        od.ellipse([LCX-66, ECY-66, LCX+66, ECY+66], fill=tint_rgba)
        od.ellipse([RCX-66, ECY-66, RCX+66, ECY+66], fill=tint_rgba)
    elif "oval" in ns:
        od.ellipse([LCX-75, ECY-55, LCX+75, ECY+55], fill=tint_rgba)
        od.ellipse([RCX-75, ECY-55, RCX+75, ECY+55], fill=tint_rgba)
    elif "square" in ns:
        od.rounded_rectangle([LCX-56, ECY-56, LCX+56, ECY+56], radius=14, fill=tint_rgba)
        od.rounded_rectangle([RCX-56, ECY-56, RCX+56, ECY+56], radius=14, fill=tint_rgba)
    elif "rectangle" in ns:
        od.rounded_rectangle([LCX-72, ECY-43, LCX+72, ECY+43], radius=10, fill=tint_rgba)
        od.rounded_rectangle([RCX-72, ECY-43, RCX+72, ECY+43], radius=10, fill=tint_rgba)
    elif "wayfarer" in ns or "cat" in ns or "browline" in ns:
        od.rounded_rectangle([LCX-68, ECY-48, LCX+68, ECY+44], radius=12, fill=tint_rgba)
        od.rounded_rectangle([RCX-68, ECY-48, RCX+68, ECY+44], radius=12, fill=tint_rgba)
    elif "aviator" in ns:
        od.ellipse([LCX-68, ECY-36, LCX+68, ECY+76], fill=tint_rgba)
        od.ellipse([RCX-68, ECY-36, RCX+68, ECY+76], fill=tint_rgba)
    elif "geometric" in ns:
        for cx in (LCX, RCX):
            pts = []
            for i in range(6):
                a = math.pi / 6 + i * math.pi / 3
                pts.append((cx + int(74 * math.cos(a)), ECY + int(63 * math.sin(a))))
            od.polygon(pts, fill=tint_rgba)
    # Rimless: no fill

    img.alpha_composite(overlay)


def _add_specular_glint(img: Image.Image, shape: str) -> None:
    """Add a soft white specular highlight (anti-glare glint) on upper-left lens area."""
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for cx in (LCX, RCX):
        gx, gy = cx - 28, ECY - 22
        # small elongated highlight
        od.ellipse([gx - 22, gy - 8, gx + 22, gy + 8], fill=(255, 255, 255, 55))
    # Gaussian blur to soften
    glint = overlay.filter(ImageFilter.GaussianBlur(radius=4))
    img.alpha_composite(glint)


def _add_frame_shadow(img: Image.Image) -> None:
    """Add a subtle downward drop-shadow beneath the frame."""
    # Create shadow from alpha channel
    r, g, b, a = img.split()
    shadow_alpha = a.filter(ImageFilter.GaussianBlur(radius=8))
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    shadow.putalpha(shadow_alpha)
    # Darken shadow
    shadow_arr = np.array(shadow)
    shadow_arr[:, :, :3] = 0   # black shadow
    shadow_arr[:, :, 3] = (shadow_arr[:, :, 3] * 0.35).astype(np.uint8)

    # Shift shadow down by 5px
    shifted = np.zeros_like(shadow_arr)
    shifted[5:, :] = shadow_arr[:-5, :]

    shadow_img = Image.fromarray(shifted, "RGBA")
    base = Image.new("RGBA", img.size, (0, 0, 0, 0))
    base.alpha_composite(shadow_img)
    base.alpha_composite(img)
    img.paste(base, (0, 0))


# ---------------------------------------------------------------------------
# Main generator class
# ---------------------------------------------------------------------------

class FrameAssetGenerator:
    """
    Generates photorealistic transparent PNG spectacle frame assets.
    Returns PIL RGBA images.
    """

    MATERIAL_STROKE = {
        "acetate": 14,
        "plastic": 13,
        "metal": 6,
        "titanium": 5,
        "stainless": 6,
        "rimless": 3,
        "semi-rimless": 5,
        "default": 10,
    }

    def generate(
        self,
        shape: str,
        color: str = "#111827",
        material: str = "Acetate",
        category: str = "Normal Glasses",
    ) -> Image.Image:
        """
        Generate a 600×220 RGBA PNG for the given frame shape and color.

        Args:
            shape:    Optical frame shape (Round, Oval, Rectangle, Square,
                      Wayfarer, Aviator, Cat Eye, Browline, Rimless, Geometric)
            color:    Hex color string e.g. '#8B4513'
            material: Material name for stroke-width selection

        Returns:
            PIL Image in RGBA mode, 600×220 pixels.
        """
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        mat_key = material.lower().split()[0] if material else "default"
        stroke = self.MATERIAL_STROKE.get(mat_key, self.MATERIAL_STROKE["default"])

        # Parse frame color
        try:
            fc = _hex_to_rgba(color) if color.startswith("#") else (17, 24, 39, 255)
        except Exception:
            fc = (17, 24, 39, 255)
        fc_rgb = fc[:3]

        ns = shape.lower()

        # 1. Draw lens tint (darker tinted lenses for Sunglasses vs subtle anti-glare tint)
        is_sunglasses = "sun" in (category or "").lower()
        if is_sunglasses:
            tint = (20, 24, 30, 155)
        else:
            tint = fc_rgb + (12,)   # very translucent tint matching frame color
        _fill_lens_region(img, ns, tint)

        # 2. Draw the frame outline
        fc_full = fc_rgb + (255,)
        if "round" in ns:
            _draw_round(draw, fc_full, stroke)
        elif "oval" in ns:
            _draw_oval(draw, fc_full, stroke)
        elif "square" in ns:
            _draw_square(draw, fc_full, stroke)
        elif "rectangle" in ns:
            _draw_rectangle(draw, fc_full, stroke)
        elif "wayfarer" in ns:
            _draw_wayfarer(draw, fc_full, stroke)
        elif "aviator" in ns or "pilot" in ns:
            _draw_aviator(draw, fc_full, stroke)
        elif "cat" in ns:
            _draw_cat_eye(draw, fc_full, stroke)
        elif "browline" in ns:
            _draw_browline(draw, fc_full, stroke)
        elif "rimless" in ns:
            _draw_rimless(draw, fc_full, stroke)
        else:
            _draw_geometric(draw, fc_full, stroke)

        # 3. Metallic sheen on metal/titanium frames
        if mat_key in ("metal", "titanium", "stainless"):
            _add_metallic_sheen(img, fc_rgb)

        # 4. Specular glint (anti-glare)
        if "rimless" not in ns:
            _add_specular_glint(img, ns)

        # 5. Drop shadow
        _add_frame_shadow(img)

        return img

    def generate_bytes(self, shape: str, color: str = "#111827",
                       material: str = "Acetate", category: str = "Normal Glasses") -> bytes:
        """Return PNG bytes of the generated frame."""
        img = self.generate(shape, color, material, category=category)
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        return buf.getvalue()


def _add_metallic_sheen(img: Image.Image, base_rgb: Tuple[int, int, int]) -> None:
    """Add a linear gradient sheen to simulate brushed metal or polished chrome."""
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    light = _lighten(base_rgb, 0.5)
    arr = np.array(overlay, dtype=np.uint8)
    h, w = arr.shape[:2]
    # Diagonal gradient
    for y in range(h):
        alpha_val = int(30 * math.sin(math.pi * y / h))
        arr[y, :, 0] = light[0]
        arr[y, :, 1] = light[1]
        arr[y, :, 2] = light[2]
        arr[y, :, 3] = alpha_val
    sheen = Image.fromarray(arr, "RGBA")
    img.alpha_composite(sheen)


# ---------------------------------------------------------------------------
# Colour name → hex lookup (mirrors frameSvg.ts getColorHex)
# ---------------------------------------------------------------------------

def color_name_to_hex(color_name: str) -> str:
    c = color_name.lower()
    if any(k in c for k in ("tortoise", "havana", "amber")): return "#8B4513"
    if any(k in c for k in ("gold", "champagne", "bronze")): return "#D4AF37"
    if any(k in c for k in ("silver", "platinum")):          return "#C0C0C0"
    if any(k in c for k in ("blue", "cobalt")):              return "#1E3A8A"
    if any(k in c for k in ("grey", "gunmetal", "slate")):   return "#4B5563"
    if any(k in c for k in ("crystal", "clear", "transparent")): return "#94A3B8"
    if "rose" in c:                                          return "#B76E79"
    if any(k in c for k in ("bordeaux", "burgundy", "crimson")): return "#800020"
    if "olive" in c:                                         return "#556B2F"
    if "black" in c:                                         return "#111111"
    if "brown" in c:                                         return "#6B3A2A"
    if "red" in c:                                           return "#C0392B"
    return "#111827"


# Module-level singleton
frame_asset_gen = FrameAssetGenerator()
