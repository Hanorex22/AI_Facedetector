from typing import List, Dict, Any

SEED_BRANDS = [
    {"id": "brand_rayban", "name": "Ray-Ban", "origin_country": "Italy", "description": "Timeless icon of American eyewear, crafted in Italy."},
    {"id": "brand_oliverpeoples", "name": "Oliver Peoples", "origin_country": "USA", "description": "Sophisticated vintage-inspired luxury eyewear born in West Hollywood."},
    {"id": "brand_warbyparker", "name": "Warby Parker", "origin_country": "USA", "description": "Contemporary, accessible designer optical frames with modern aesthetics."},
    {"id": "brand_tomford", "name": "Tom Ford", "origin_country": "Italy", "description": "Bold, glamorous eyewear featuring the signature iconic metal T temple."},
    {"id": "brand_persol", "name": "Persol", "origin_country": "Italy", "description": "Handcrafted Italian excellence since 1917, featuring patented Meflecto flexibility."},
    {"id": "brand_lindberg", "name": "LINDBERG", "origin_country": "Denmark", "description": "Minimalist Danish titanium luxury, screwless and ultra-lightweight."},
    {"id": "brand_moscot", "name": "MOSCOT", "origin_country": "USA", "description": "Heritage Lower East Side New York eyewear institution since 1915."},
    {"id": "brand_gucci", "name": "Gucci", "origin_country": "Italy", "description": "High-fashion avant-garde and retro Italian luxury spectacles."}
]

SEED_FRAMES: List[Dict[str, Any]] = [
    {
        "id": "FRAME_001",
        "name": "Classic Tortoise Wayfarer",
        "brand": "Ray-Ban",
        "brand_id": "brand_rayban",
        "shape": "Wayfarer",
        "color": "Havana Tortoise",
        "color_family": "Tortoise",
        "size": "Medium",
        "material": "Acetate",
        "style": "Classic",
        "price": 195.0,
        "stock_status": "IN_STOCK",
        "is_featured": True,
        "image_url": "/frames/wayfarer_tortoise.png",
        "tryon_asset_url": "/frames/wayfarer_tortoise.png",
        "description": "An iconic trapezoidal silhouette handcrafted in rich amber Havana acetate with balanced proportions.",
        "compatibility": {
            "preferredFaceShapes": ["ROUND", "OVAL", "RECTANGLE"],
            "preferredUndertones": ["WARM", "NEUTRAL"],
            "contrastLevel": ["MEDIUM", "HIGH"]
        }
    },
    {
        "id": "FRAME_002",
        "name": "Architectural Matte Square",
        "brand": "Tom Ford",
        "brand_id": "brand_tomford",
        "shape": "Square",
        "color": "Matte Jet Black",
        "color_family": "Black",
        "size": "Medium",
        "material": "Acetate",
        "style": "Modern",
        "price": 380.0,
        "stock_status": "IN_STOCK",
        "is_featured": True,
        "image_url": "/frames/square_black.png",
        "tryon_asset_url": "/frames/square_black.png",
        "description": "Strong geometric square profile with Tom Ford's signature gold T temple accents.",
        "compatibility": {
            "preferredFaceShapes": ["ROUND", "OVAL"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["HIGH"]
        }
    },
    {
        "id": "FRAME_003",
        "name": "O'Malley Heritage Round",
        "brand": "Oliver Peoples",
        "brand_id": "brand_oliverpeoples",
        "shape": "Round",
        "color": "Antique Gold / Amber",
        "color_family": "Gold",
        "size": "Small",
        "material": "Titanium",
        "style": "Classic",
        "price": 420.0,
        "stock_status": "IN_STOCK",
        "is_featured": True,
        "image_url": "/frames/round_gold.png",
        "tryon_asset_url": "/frames/round_gold.png",
        "description": "Artfully rounded wire frame inspired by 1950s academic luminaries, finished in brushed antique gold.",
        "compatibility": {
            "preferredFaceShapes": ["SQUARE", "RECTANGLE", "HEART", "DIAMOND"],
            "preferredUndertones": ["WARM", "NEUTRAL"],
            "contrastLevel": ["LOW", "MEDIUM"]
        }
    },
    {
        "id": "FRAME_004",
        "name": "Linear Titanium Rectangle",
        "brand": "LINDBERG",
        "brand_id": "brand_lindberg",
        "shape": "Rectangle",
        "color": "Gunmetal Grey",
        "color_family": "Grey",
        "size": "Medium",
        "material": "Titanium",
        "style": "Minimal",
        "price": 540.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/rectangle_gunmetal.png",
        "tryon_asset_url": "/frames/rectangle_gunmetal.png",
        "description": "Ultralight Danish titanium rectangle weighing merely 3 grams with screwless architectural hinges.",
        "compatibility": {
            "preferredFaceShapes": ["ROUND", "OVAL"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["LOW", "MEDIUM"]
        }
    },
    {
        "id": "FRAME_005",
        "name": "Cockpit Optical Aviator",
        "brand": "Ray-Ban",
        "brand_id": "brand_rayban",
        "shape": "Aviator",
        "color": "Polished Arista Gold",
        "color_family": "Gold",
        "size": "Large",
        "material": "Stainless Steel",
        "style": "Classic",
        "price": 185.0,
        "stock_status": "IN_STOCK",
        "is_featured": True,
        "image_url": "/frames/aviator_gold.png",
        "tryon_asset_url": "/frames/aviator_gold.png",
        "description": "Double-bridge pilot silhouette engineered for optical lenses with adjustable silicone nose pads.",
        "compatibility": {
            "preferredFaceShapes": ["SQUARE", "OVAL", "TRIANGLE"],
            "preferredUndertones": ["WARM", "NEUTRAL"],
            "contrastLevel": ["MEDIUM"]
        }
    },
    {
        "id": "FRAME_006",
        "name": "Clubmaster Browline",
        "brand": "Ray-Ban",
        "brand_id": "brand_rayban",
        "shape": "Browline",
        "color": "Ebony & Silver",
        "color_family": "Black",
        "size": "Medium",
        "material": "Acetate & Metal",
        "style": "Professional",
        "price": 195.0,
        "stock_status": "IN_STOCK",
        "is_featured": True,
        "image_url": "/frames/browline_black.png",
        "tryon_asset_url": "/frames/browline_black.png",
        "description": "Mid-century intellectual styling with bold acetate browline arches and delicate silver eyewires.",
        "compatibility": {
            "preferredFaceShapes": ["DIAMOND", "TRIANGLE", "OVAL"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["MEDIUM", "HIGH"]
        }
    },
    {
        "id": "FRAME_007",
        "name": "Dolce Vita Cat-Eye",
        "brand": "Gucci",
        "brand_id": "brand_gucci",
        "shape": "Cat Eye",
        "color": "Gloss Havana Tortoise",
        "color_family": "Tortoise",
        "size": "Medium",
        "material": "Acetate",
        "style": "Bold",
        "price": 360.0,
        "stock_status": "IN_STOCK",
        "is_featured": True,
        "image_url": "/frames/cateye_havana.png",
        "tryon_asset_url": "/frames/cateye_havana.png",
        "description": "Uplifted sweeping temples that lift the cheekbones and provide dramatic, elegant eye framing.",
        "compatibility": {
            "preferredFaceShapes": ["DIAMOND", "TRIANGLE", "SQUARE", "OVAL"],
            "preferredUndertones": ["WARM", "NEUTRAL"],
            "contrastLevel": ["MEDIUM", "HIGH"]
        }
    },
    {
        "id": "FRAME_008",
        "name": "Lombard Crystal Oval",
        "brand": "Warby Parker",
        "brand_id": "brand_warbyparker",
        "shape": "Oval",
        "color": "Crystal Clear",
        "color_family": "Crystal",
        "size": "Small",
        "material": "Cellulose Acetate",
        "style": "Minimal",
        "price": 145.0,
        "stock_status": "IN_STOCK",
        "is_featured": True,
        "image_url": "/frames/oval_crystal.png",
        "tryon_asset_url": "/frames/oval_crystal.png",
        "description": "Luminous transparent crystal silhouette that softens strong angular jawlines without overpowering facial features.",
        "compatibility": {
            "preferredFaceShapes": ["SQUARE", "HEART", "RECTANGLE", "DIAMOND"],
            "preferredUndertones": ["COOL", "NEUTRAL", "WARM"],
            "contrastLevel": ["LOW"]
        }
    }
]
