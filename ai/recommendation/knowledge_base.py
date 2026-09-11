from typing import Dict, List, Any

# Configurable scoring weights (totaling 100%)
DEFAULT_RECOMMENDATION_WEIGHTS = {
    "faceShape": 0.30,
    "proportion": 0.20,
    "size": 0.15,
    "eyebrow": 0.10,
    "skinTone": 0.10,
    "contrast": 0.10,
    "style": 0.05,
}

# Face shape compatibility matrix
FACE_SHAPE_RULES: Dict[str, Dict[str, Any]] = {
    "ROUND": {
        "preferred": ["Rectangle", "Square", "Wayfarer", "Geometric"],
        "acceptable": ["Browline", "Aviator", "Cat Eye"],
        "avoid": ["Round", "Oval"],
        "reasoning": "Angular frames introduce contrasting structure that sharpens soft facial curves and visually lengthens the face."
    },
    "OVAL": {
        "preferred": ["Square", "Round", "Aviator", "Wayfarer", "Rectangle", "Geometric"],
        "acceptable": ["Browline", "Cat Eye", "Rimless", "Semi-rimless"],
        "avoid": ["Oversized", "Very Narrow"],
        "reasoning": "Naturally balanced oval proportions pair harmoniously with almost all silhouette shapes, especially structured geometric and classic frames."
    },
    "SQUARE": {
        "preferred": ["Round", "Oval", "Aviator", "Pilot", "Cat Eye"],
        "acceptable": ["Wayfarer", "Browline", "Rimless"],
        "avoid": ["Square", "Rectangle"],
        "reasoning": "Curved and rounded silhouettes gently soften defined angular jawlines and add gentle organic balance."
    },
    "RECTANGLE": {
        "preferred": ["Round", "Oval", "Wayfarer", "Aviator"],
        "acceptable": ["Geometric", "Browline", "Cat Eye"],
        "avoid": ["Narrow Rectangle", "Very Small"],
        "reasoning": "Deeper rounded and aviator frames provide vertical breadth that balances facial elongation."
    },
    "HEART": {
        "preferred": ["Round", "Oval", "Rimless", "Semi-rimless", "Wayfarer"],
        "acceptable": ["Aviator", "Rectangle"],
        "avoid": ["Heavy Browline", "Oversized Cat Eye"],
        "reasoning": "Lightweight, bottom-balanced, and rounded frames draw attention downward to balance a wider forehead and tapered chin."
    },
    "DIAMOND": {
        "preferred": ["Oval", "Round", "Cat Eye", "Browline"],
        "acceptable": ["Wayfarer", "Semi-rimless"],
        "avoid": ["Narrow", "Rimless"],
        "reasoning": "Delicate cat-eye and browline frames accent high cheekbones while adding subtle width to narrower temples and chin."
    },
    "TRIANGLE": {
        "preferred": ["Cat Eye", "Browline", "Aviator", "Oval"],
        "acceptable": ["Rectangle", "Wayfarer"],
        "avoid": ["Small Round", "Bottom-heavy"],
        "reasoning": "Top-accented browline and cat-eye styles draw the focal point upward to balance a wider jawline."
    }
}

# Undertone color preferences
UNDERTONE_COLOR_RULES: Dict[str, Dict[str, Any]] = {
    "WARM": {
        "preferred": ["Gold", "Bronze", "Brown", "Tortoise", "Warm Tortoise", "Amber", "Honey", "Olive", "Burgundy"],
        "avoid": ["Bright Silver", "Ice Blue", "Ash Grey"],
        "reasoning": "Rich amber, warm tortoise, and golden metallic tones enhance the natural golden warmth of your complexion."
    },
    "COOL": {
        "preferred": ["Silver", "Gunmetal", "Black", "Cool Blue", "Grey", "Slate", "Cool Burgundy", "Crystal"],
        "avoid": ["Yellow Gold", "Orange Brown", "Warm Copper"],
        "reasoning": "Crisp silver, gunmetal, deep black, and slate blue complement your cool skin undertones with vibrant clarity."
    },
    "NEUTRAL": {
        "preferred": ["Black", "Tortoise", "Brown", "Gold", "Silver", "Gunmetal", "Transparent", "Crystal"],
        "avoid": [],
        "reasoning": "Balanced undertones offer versatile freedom to wear both warm golds and cool metallics with ease."
    }
}

# Eyebrow shape matching guidance
EYEBROW_RULES: Dict[str, Dict[str, Any]] = {
    "STRAIGHT": {
        "preferred_tops": ["Wayfarer", "Rectangle", "Square", "Browline"],
        "reasoning": "A straight upper frame rim harmonizes cleanly with your level eyebrow contour."
    },
    "SOFT_ARCH": {
        "preferred_tops": ["Oval", "Wayfarer", "Round", "Aviator", "Cat Eye"],
        "reasoning": "Gentle upper curves echo your natural soft eyebrow arch without conflicting angles."
    },
    "HIGH_ARCH": {
        "preferred_tops": ["Cat Eye", "Browline", "Round", "Aviator"],
        "reasoning": "Uplifted frame rims frame your high brow arch beautifully without overcrowding."
    },
    "LOW_ARCH": {
        "preferred_tops": ["Rectangle", "Wayfarer", "Square"],
        "reasoning": "Horizontal frame balances low brow spacing effortlessly."
    }
}
