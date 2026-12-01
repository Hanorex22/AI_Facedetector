-- AI Spectacle Advisor Schema DDL (PostgreSQL / SQLite compatible)

CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'customer',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS brands (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    origin_country VARCHAR(100),
    description TEXT
);

CREATE TABLE IF NOT EXISTS frames (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    brand VARCHAR(100) NOT NULL,
    brand_id VARCHAR(50) REFERENCES brands(id),
    shape VARCHAR(50) NOT NULL,
    color VARCHAR(100) NOT NULL,
    color_family VARCHAR(50) NOT NULL,
    size VARCHAR(20) NOT NULL,
    material VARCHAR(100) NOT NULL,
    style VARCHAR(50) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    stock_status VARCHAR(20) DEFAULT 'IN_STOCK',
    image_url TEXT NOT NULL,
    tryon_asset_url TEXT,
    description TEXT,
    compatibility JSON,
    is_featured BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS analyses (
    id VARCHAR(36) PRIMARY KEY,
    session_id VARCHAR(100) NOT NULL,
    quality_score FLOAT NOT NULL,
    quality_details JSON,
    face_detected BOOLEAN DEFAULT TRUE,
    confidence FLOAT,
    face_shape VARCHAR(50) NOT NULL,
    face_shape_confidence FLOAT,
    primary_shape VARCHAR(50),
    secondary_shape VARCHAR(50),
    scores_breakdown JSON,
    eyebrow_profile JSON,
    eye_profile JSON,
    proportions JSON,
    skin_tone VARCHAR(50),
    undertone VARCHAR(50),
    facial_contrast VARCHAR(50),
    recommended_frame_size VARCHAR(20),
    recommended_colors JSON,
    recommended_shapes JSON,
    top_recommendations JSON,
    image_path TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS favorites (
    id VARCHAR(36) PRIMARY KEY,
    session_id VARCHAR(100) NOT NULL,
    frame_id VARCHAR(50) REFERENCES frames(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS try_on_sessions (
    id VARCHAR(36) PRIMARY KEY,
    session_id VARCHAR(100) NOT NULL,
    frame_id VARCHAR(50) REFERENCES frames(id),
    adjustments JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
