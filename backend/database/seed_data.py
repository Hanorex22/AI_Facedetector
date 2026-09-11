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
    # 1. Wayfarer - Tortoise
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
    # 2. Square - Matte Black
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
    # 3. Round - Antique Gold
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
    # 4. Rectangle - Gunmetal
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
    # 5. Aviator - Polished Gold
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
    # 6. Browline - Black & Silver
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
    # 7. Cat Eye - Gloss Havana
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
    # 8. Oval - Crystal Clear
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
    },
    # 9. Geometric - Octagonal Silver
    {
        "id": "FRAME_009",
        "name": "Octagonal Wire Sculpt",
        "brand": "Oliver Peoples",
        "brand_id": "brand_oliverpeoples",
        "shape": "Geometric",
        "color": "Brushed Silver",
        "color_family": "Silver",
        "size": "Medium",
        "material": "Titanium",
        "style": "Modern",
        "price": 410.0,
        "stock_status": "IN_STOCK",
        "is_featured": True,
        "image_url": "/frames/geometric_silver.png",
        "tryon_asset_url": "/frames/geometric_silver.png",
        "description": "Eight-sided handcrafted titanium frame bringing subtle geometric interest to classic round proportions.",
        "compatibility": {
            "preferredFaceShapes": ["ROUND", "OVAL"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["LOW", "MEDIUM"]
        }
    },
    # 10. Rimless - Minimalist Platinum
    {
        "id": "FRAME_010",
        "name": "Titan Minimal Rimless",
        "brand": "LINDBERG",
        "brand_id": "brand_lindberg",
        "shape": "Rimless",
        "color": "Platinum Titanium",
        "color_family": "Silver",
        "size": "Small",
        "material": "Titanium",
        "style": "Minimal",
        "price": 590.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/rimless_silver.png",
        "tryon_asset_url": "/frames/rimless_silver.png",
        "description": "Pure frameless optical design ensuring unobstructed vision and seamless integration with delicate facial features.",
        "compatibility": {
            "preferredFaceShapes": ["HEART", "OVAL"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["LOW"]
        }
    },
    # 11. Semi-Rimless - Muted Gunmetal
    {
        "id": "FRAME_011",
        "name": "Half-Rim Executive",
        "brand": "Warby Parker",
        "brand_id": "brand_warbyparker",
        "shape": "Semi-rimless",
        "color": "Muted Gunmetal",
        "color_family": "Grey",
        "size": "Medium",
        "material": "Stainless Steel & Acetate",
        "style": "Professional",
        "price": 175.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/semirimless_gunmetal.png",
        "tryon_asset_url": "/frames/semirimless_gunmetal.png",
        "description": "Clean brow bar with nylon-suspended lower lens rim providing featherlight daily comfort.",
        "compatibility": {
            "preferredFaceShapes": ["HEART", "DIAMOND", "OVAL"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["MEDIUM"]
        }
    },
    # 12. Pilot - Amber Bronze
    {
        "id": "FRAME_012",
        "name": "Steve McQueen Pilot",
        "brand": "Persol",
        "brand_id": "brand_persol",
        "shape": "Pilot",
        "color": "Warm Amber Bronze",
        "color_family": "Gold",
        "size": "Large",
        "material": "Acetate & Metal",
        "style": "Bold",
        "price": 340.0,
        "stock_status": "IN_STOCK",
        "is_featured": True,
        "image_url": "/frames/pilot_bronze.png",
        "tryon_asset_url": "/frames/pilot_bronze.png",
        "description": "Bold teardrop keyhole bridge pilot spectacles embodying effortless mid-century cinematic charisma.",
        "compatibility": {
            "preferredFaceShapes": ["SQUARE", "OVAL", "TRIANGLE"],
            "preferredUndertones": ["WARM", "NEUTRAL"],
            "contrastLevel": ["MEDIUM", "HIGH"]
        }
    },
    # 13. Round - Rich Havana Acetate
    {
        "id": "FRAME_013",
        "name": "Miltzen Round Classic",
        "brand": "MOSCOT",
        "brand_id": "brand_moscot",
        "shape": "Round",
        "color": "Dark Havana",
        "color_family": "Tortoise",
        "size": "Medium",
        "material": "Acetate",
        "style": "Classic",
        "price": 320.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/round_havana.png",
        "tryon_asset_url": "/frames/round_havana.png",
        "description": "Full-vue round spectacles introduced in the 1930s, featuring real rivets and keyhole nose bridge.",
        "compatibility": {
            "preferredFaceShapes": ["SQUARE", "RECTANGLE", "HEART"],
            "preferredUndertones": ["WARM", "NEUTRAL"],
            "contrastLevel": ["HIGH"]
        }
    },
    # 14. Rectangle - Deep Cobalt Blue
    {
        "id": "FRAME_014",
        "name": "Cadence Deep Cobalt",
        "brand": "Warby Parker",
        "brand_id": "brand_warbyparker",
        "shape": "Rectangle",
        "color": "Deep Ocean Blue",
        "color_family": "Blue",
        "size": "Medium",
        "material": "Acetate",
        "style": "Modern",
        "price": 145.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/rectangle_blue.png",
        "tryon_asset_url": "/frames/rectangle_blue.png",
        "description": "Contemporary structured rectangular frame in bespoke multi-layered crystalline navy acetate.",
        "compatibility": {
            "preferredFaceShapes": ["ROUND", "OVAL"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["MEDIUM", "HIGH"]
        }
    },
    # 15. Wayfarer - Black Polar
    {
        "id": "FRAME_015",
        "name": "Original Wayfarer Optical",
        "brand": "Ray-Ban",
        "brand_id": "brand_rayban",
        "shape": "Wayfarer",
        "color": "Polished Black",
        "color_family": "Black",
        "size": "Large",
        "material": "Acetate",
        "style": "Bold",
        "price": 185.0,
        "stock_status": "IN_STOCK",
        "is_featured": True,
        "image_url": "/frames/wayfarer_black.png",
        "tryon_asset_url": "/frames/wayfarer_black.png",
        "description": "The quintessential rock-and-roll optical silhouette with pronounced forward pantoscopic tilt.",
        "compatibility": {
            "preferredFaceShapes": ["ROUND", "OVAL", "RECTANGLE"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["HIGH"]
        }
    },
    # 16. Oval - Warm Champagne
    {
        "id": "FRAME_016",
        "name": "Champagne Crystalline Oval",
        "brand": "Oliver Peoples",
        "brand_id": "brand_oliverpeoples",
        "shape": "Oval",
        "color": "Champagne Honey",
        "color_family": "Crystal",
        "size": "Medium",
        "material": "Acetate",
        "style": "Minimal",
        "price": 385.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/oval_champagne.png",
        "tryon_asset_url": "/frames/oval_champagne.png",
        "description": "Warm translucency that creates an ultra-soft, radiant contour around the eye socket.",
        "compatibility": {
            "preferredFaceShapes": ["SQUARE", "DIAMOND", "HEART"],
            "preferredUndertones": ["WARM", "NEUTRAL"],
            "contrastLevel": ["LOW", "MEDIUM"]
        }
    },
    # 17. Square - Rose Gold Wire
    {
        "id": "FRAME_017",
        "name": "Finley Square Wire",
        "brand": "Oliver Peoples",
        "brand_id": "brand_oliverpeoples",
        "shape": "Square",
        "color": "Rose Gold",
        "color_family": "Gold",
        "size": "Small",
        "material": "Titanium",
        "style": "Classic",
        "price": 435.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/square_rosegold.png",
        "tryon_asset_url": "/frames/square_rosegold.png",
        "description": "Delicate Japanese titanium square wire frame featuring hand-engraved feather filigree temples.",
        "compatibility": {
            "preferredFaceShapes": ["ROUND", "OVAL"],
            "preferredUndertones": ["WARM", "COOL", "NEUTRAL"],
            "contrastLevel": ["LOW", "MEDIUM"]
        }
    },
    # 18. Geometric - Hexagonal Black
    {
        "id": "FRAME_018",
        "name": "Hexagonal Flat Wire",
        "brand": "Ray-Ban",
        "brand_id": "brand_rayban",
        "shape": "Geometric",
        "color": "Matte Black & Gold",
        "color_family": "Black",
        "size": "Medium",
        "material": "Metal",
        "style": "Modern",
        "price": 170.0,
        "stock_status": "IN_STOCK",
        "is_featured": True,
        "image_url": "/frames/geometric_black.png",
        "tryon_asset_url": "/frames/geometric_black.png",
        "description": "Evolution of round with flat profiles and subtle six-corner faceted angles.",
        "compatibility": {
            "preferredFaceShapes": ["ROUND", "OVAL"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["MEDIUM", "HIGH"]
        }
    },
    # 19. Cat Eye - Bordeaux Crimson
    {
        "id": "FRAME_019",
        "name": "Bordeaux Wing Cat-Eye",
        "brand": "Tom Ford",
        "brand_id": "brand_tomford",
        "shape": "Cat Eye",
        "color": "Deep Bordeaux",
        "color_family": "Brown",
        "size": "Small",
        "material": "Acetate",
        "style": "Bold",
        "price": 395.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/cateye_bordeaux.png",
        "tryon_asset_url": "/frames/cateye_bordeaux.png",
        "description": "Rich wine-toned cat eye frame with sculpted temple curves and elegant gold branding.",
        "compatibility": {
            "preferredFaceShapes": ["DIAMOND", "TRIANGLE", "SQUARE"],
            "preferredUndertones": ["WARM", "COOL"],
            "contrastLevel": ["MEDIUM", "HIGH"]
        }
    },
    # 20. Browline - Amber Tortoise & Gold
    {
        "id": "FRAME_020",
        "name": "Callan Browline",
        "brand": "Persol",
        "brand_id": "brand_persol",
        "shape": "Browline",
        "color": "Madreterra Tortoise & Gold",
        "color_family": "Tortoise",
        "size": "Large",
        "material": "Acetate & Metal",
        "style": "Professional",
        "price": 315.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/browline_amber.png",
        "tryon_asset_url": "/frames/browline_amber.png",
        "description": "Distinguished Italian browline with flexible Persol Victor flex bridge in variegated earth tones.",
        "compatibility": {
            "preferredFaceShapes": ["DIAMOND", "TRIANGLE", "OVAL"],
            "preferredUndertones": ["WARM", "NEUTRAL"],
            "contrastLevel": ["MEDIUM", "HIGH"]
        }
    },
    # 21. Rectangle - Olive Woodgrain
    {
        "id": "FRAME_021",
        "name": "Woodgrain Forest Rectangle",
        "brand": "Warby Parker",
        "brand_id": "brand_warbyparker",
        "shape": "Rectangle",
        "color": "Olive Forest Matte",
        "color_family": "Brown",
        "size": "Large",
        "material": "Acetate",
        "style": "Casual",
        "price": 145.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/rectangle_olive.png",
        "tryon_asset_url": "/frames/rectangle_olive.png",
        "description": "Subtle green-brown earthy tones providing calm distinction for wide face profiles.",
        "compatibility": {
            "preferredFaceShapes": ["ROUND", "OVAL"],
            "preferredUndertones": ["WARM", "NEUTRAL"],
            "contrastLevel": ["MEDIUM"]
        }
    },
    # 22. Aviator - Matte Gunmetal
    {
        "id": "FRAME_022",
        "name": "Stealth Aviator Wire",
        "brand": "Tom Ford",
        "brand_id": "brand_tomford",
        "shape": "Aviator",
        "color": "Matte Gunmetal",
        "color_family": "Grey",
        "size": "Large",
        "material": "Titanium",
        "style": "Modern",
        "price": 450.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/aviator_gunmetal.png",
        "tryon_asset_url": "/frames/aviator_gunmetal.png",
        "description": "Cross-bridge aviator with integrated nose bridge dampeners and weighted temple tips for balance.",
        "compatibility": {
            "preferredFaceShapes": ["SQUARE", "TRIANGLE", "OVAL"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["MEDIUM", "HIGH"]
        }
    },
    # 23. Round - Panto Keyhole
    {
        "id": "FRAME_023",
        "name": "Lemtosh Panto Round",
        "brand": "MOSCOT",
        "brand_id": "brand_moscot",
        "shape": "Round",
        "color": "Classic Blonde Tortoise",
        "color_family": "Tortoise",
        "size": "Small",
        "material": "Acetate",
        "style": "Classic",
        "price": 330.0,
        "stock_status": "IN_STOCK",
        "is_featured": True,
        "image_url": "/frames/round_blonde.png",
        "tryon_asset_url": "/frames/round_blonde.png",
        "description": "The definitive downtown Manhattan intellectual frame, favored by artists, authors, and visionaries.",
        "compatibility": {
            "preferredFaceShapes": ["SQUARE", "RECTANGLE", "DIAMOND"],
            "preferredUndertones": ["WARM", "NEUTRAL"],
            "contrastLevel": ["MEDIUM"]
        }
    },
    # 24. Square - Bold Thick Acetate
    {
        "id": "FRAME_024",
        "name": "Garrick Heavy Square",
        "brand": "Cutler and Gross",
        "brand_id": "brand_oliverpeoples",
        "shape": "Square",
        "color": "Gloss Ink Black",
        "color_family": "Black",
        "size": "Large",
        "material": "9mm Italian Acetate",
        "style": "Bold",
        "price": 460.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/square_thick.png",
        "tryon_asset_url": "/frames/square_thick.png",
        "description": "Thick-gauge architectural beveled acetate frame designed for uncompromising presence.",
        "compatibility": {
            "preferredFaceShapes": ["ROUND", "OVAL"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["HIGH"]
        }
    },
    # 25. Oval - Wire Rimless Hybrid
    {
        "id": "FRAME_025",
        "name": "Aura Rimless Oval",
        "brand": "Silhouette",
        "brand_id": "brand_lindberg",
        "shape": "Rimless",
        "color": "Brushed Champagne Gold",
        "color_family": "Gold",
        "size": "Small",
        "material": "High-Tech Titanium",
        "style": "Minimal",
        "price": 410.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/rimless_gold.png",
        "tryon_asset_url": "/frames/rimless_gold.png",
        "description": "Austrian hinge-free rimless optics providing nearly invisible face presence with extreme durability.",
        "compatibility": {
            "preferredFaceShapes": ["HEART", "OVAL", "SQUARE"],
            "preferredUndertones": ["WARM", "NEUTRAL"],
            "contrastLevel": ["LOW"]
        }
    },
    # 26. Wayfarer - Honey Amber
    {
        "id": "FRAME_026",
        "name": "Hawthorne Warm Wayfarer",
        "brand": "Warby Parker",
        "brand_id": "brand_warbyparker",
        "shape": "Wayfarer",
        "color": "Whiskey Tortoise",
        "color_family": "Tortoise",
        "size": "Small",
        "material": "Acetate",
        "style": "Casual",
        "price": 145.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/wayfarer_whiskey.png",
        "tryon_asset_url": "/frames/wayfarer_whiskey.png",
        "description": "Petite wayfarer silhouette with gentle honey undertones tailored for narrower face widths.",
        "compatibility": {
            "preferredFaceShapes": ["ROUND", "OVAL"],
            "preferredUndertones": ["WARM", "NEUTRAL"],
            "contrastLevel": ["MEDIUM"]
        }
    },
    # 27. Geometric - Wire Octagon Rose Gold
    {
        "id": "FRAME_027",
        "name": "Faceted Octagon Rose",
        "brand": "Gucci",
        "brand_id": "brand_gucci",
        "shape": "Geometric",
        "color": "Rose Gold & Nude",
        "color_family": "Gold",
        "size": "Medium",
        "material": "Stainless Steel",
        "style": "Modern",
        "price": 375.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/geometric_rose.png",
        "tryon_asset_url": "/frames/geometric_rose.png",
        "description": "Faceted polygon rim with micro-engraved Gucci web motif across bridge and temples.",
        "compatibility": {
            "preferredFaceShapes": ["ROUND", "OVAL"],
            "preferredUndertones": ["WARM", "COOL", "NEUTRAL"],
            "contrastLevel": ["LOW", "MEDIUM"]
        }
    },
    # 28. Cat Eye - Crystal Smoke
    {
        "id": "FRAME_028",
        "name": "Smoke Crystal Petite Cat",
        "brand": "Oliver Peoples",
        "brand_id": "brand_oliverpeoples",
        "shape": "Cat Eye",
        "color": "Translucent Smoke Grey",
        "color_family": "Crystal",
        "size": "Small",
        "material": "Acetate",
        "style": "Modern",
        "price": 390.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/cateye_smoke.png",
        "tryon_asset_url": "/frames/cateye_smoke.png",
        "description": "Subtle feline corners rendered in translucent charcoal smoke acetate for modern sophistication.",
        "compatibility": {
            "preferredFaceShapes": ["DIAMOND", "TRIANGLE", "SQUARE"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["LOW", "MEDIUM"]
        }
    },
    # 29. Rectangle - Ultra-Slim Titanium
    {
        "id": "FRAME_029",
        "name": "Air Titanium Rectangle",
        "brand": "LINDBERG",
        "brand_id": "brand_lindberg",
        "shape": "Rectangle",
        "color": "Matte Silver",
        "color_family": "Silver",
        "size": "Small",
        "material": "Titanium Wire",
        "style": "Minimal",
        "price": 520.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/rectangle_silver.png",
        "tryon_asset_url": "/frames/rectangle_silver.png",
        "description": "The world's first rimless titanium wire frame system, providing featherlight weight and resilience.",
        "compatibility": {
            "preferredFaceShapes": ["ROUND", "OVAL"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["LOW"]
        }
    },
    # 30. Browline - Matte Slate
    {
        "id": "FRAME_030",
        "name": "Modernist Slate Browline",
        "brand": "Warby Parker",
        "brand_id": "brand_warbyparker",
        "shape": "Browline",
        "color": "Slate Blue & Matte Silver",
        "color_family": "Blue",
        "size": "Medium",
        "material": "Acetate & Titanium",
        "style": "Modern",
        "price": 195.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/browline_slate.png",
        "tryon_asset_url": "/frames/browline_slate.png",
        "description": "Contemporary interpretation of mid-century browlines utilizing matte blue acetate and brushed silver eyewires.",
        "compatibility": {
            "preferredFaceShapes": ["DIAMOND", "TRIANGLE", "OVAL"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["MEDIUM", "HIGH"]
        }
    },
    # 31. Square - Keyhole Havana
    {
        "id": "FRAME_031",
        "name": "PO3007V Vintage Square",
        "brand": "Persol",
        "brand_id": "brand_persol",
        "shape": "Square",
        "color": "Caffe Tortoise",
        "color_family": "Tortoise",
        "size": "Medium",
        "material": "Acetate",
        "style": "Classic",
        "price": 285.0,
        "stock_status": "IN_STOCK",
        "is_featured": False,
        "image_url": "/frames/square_caffe.png",
        "tryon_asset_url": "/frames/square_caffe.png",
        "description": "Squared acetate frame with the legendary Silver Arrow hinge and iconic keyhole nose bridge.",
        "compatibility": {
            "preferredFaceShapes": ["ROUND", "OVAL"],
            "preferredUndertones": ["WARM", "NEUTRAL"],
            "contrastLevel": ["MEDIUM", "HIGH"]
        }
    },
    # 32. Round - Deep Onyx
    {
        "id": "FRAME_032",
        "name": "Metropolitan Onyx Round",
        "brand": "Tom Ford",
        "brand_id": "brand_tomford",
        "shape": "Round",
        "color": "Deep Gloss Onyx",
        "color_family": "Black",
        "size": "Medium",
        "material": "Acetate",
        "style": "Bold",
        "price": 410.0,
        "stock_status": "IN_STOCK",
        "is_featured": True,
        "image_url": "/frames/round_onyx.png",
        "tryon_asset_url": "/frames/round_onyx.png",
        "description": "Bold round silhouette crafted in ultra-deep Italian gloss black acetate with signature gold T detailing.",
        "compatibility": {
            "preferredFaceShapes": ["SQUARE", "RECTANGLE", "HEART", "DIAMOND"],
            "preferredUndertones": ["COOL", "NEUTRAL"],
            "contrastLevel": ["HIGH"]
        }
    }
]
