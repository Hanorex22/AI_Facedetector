export interface PhotoQuality {
  overallScore: number;
  isAcceptable: boolean;
  checks: {
    resolution?: boolean;
    lighting?: boolean;
    sharpness?: boolean;
    faceDetected?: boolean;
    facePosition?: boolean;
  };
  metrics?: {
    resolution?: string;
    meanBrightness?: number;
    laplacianSharpness?: number;
    faceConfidence?: number;
  };
  errorMessage?: string;
}

export interface FaceShapeProfile {
  primaryShape: string;
  secondaryShape?: string;
  confidence: number;
  scores: Record<string, number>;
  measurements: Record<string, number>;
}

export interface EyebrowProfile {
  shape: string;
  thickness: string;
  confidence: number;
  metrics: {
    archRatio?: number;
    browToEyeDistance?: number;
    symmetryScore?: number;
  };
}

export interface EyeProfile {
  spacingCategory: string;
  estimatedIpdMm: number;
  ipdNotice: string;
  eyeLevelTiltDeg: number;
  symmetryScore: number;
  metrics: Record<string, any>;
}

export interface SkinToneProfile {
  skinTone: string;
  undertone: string;
  confidence: number;
  purposeNotice?: string;
  metrics?: {
    cielab?: { L: number; a: number; b: number };
    itaDegrees?: number;
    rgbHex?: string;
  };
}

export interface ContrastProfile {
  level: string;
  contrastScore: number;
  recommendedIntensities: string[];
  recommendedColorPalettes: string[];
}

export interface FrameSizeEstimate {
  category: string;
  estimatedLensWidth: string;
  estimatedBridgeWidth: string;
  estimatedTempleLength: string;
  faceWidthCategory: string;
  confidence: number;
  disclaimer: string;
}

export interface CustomerAppearanceProfile {
  analysisId: string;
  photoQuality: PhotoQuality;
  faceDetection: {
    faceDetected: boolean;
    faceCount: number;
    confidence: number;
    bbox: { x: number; y: number; w: number; h: number };
    center: { x: number; y: number };
    rotation: { yaw: number; pitch: number; roll: number };
  };
  facialLandmarks: {
    confidence: number;
    imageWidth: number;
    imageHeight: number;
    anchors: Record<string, { x: number; y: number; z: number }>;
  };
  faceShape: FaceShapeProfile;
  eyebrow: EyebrowProfile;
  eye: EyeProfile;
  facialProportions: {
    upperThird: number;
    middleThird: number;
    lowerThird: number;
    symmetryScore: number;
    goldenRatioFit: number;
    balanceDescription: string;
  };
  skinTone: SkinToneProfile;
  contrast: ContrastProfile;
  frameSize: FrameSizeEstimate;
  recommendedFrameShapes: string[];
  recommendedColors: string[];
  disclaimer: string;
}

export interface RecommendationBreakdown {
  faceShape: number;
  proportion: number;
  size: number;
  eyebrow: number;
  skinTone: number;
  contrast: number;
  style: number;
}

export interface RecommendationItem {
  frameId: string;
  frameName: string;
  brand: string;
  matchScore: number;
  breakdown: RecommendationBreakdown;
  explanation: string;
  price?: number | null;
  shape?: string;
  category?: string;
  color?: string;
  size?: string;
  style?: string;
  image_url?: string;
  tryon_asset_url?: string;
}

export interface Frame {
  id: string;
  name: string;
  brand?: string;
  shape: string;
  category?: string;
  color: string;
  color_family: string;
  size: string;
  material: string;
  style: string;
  price?: number | null;
  stock_status: string;
  image_url: string;
  additional_image_1?: string | null;
  additional_image_2?: string | null;
  tryon_asset_url?: string;
  description?: string;
  is_featured?: boolean;
  compatibility?: Record<string, any>;
  matchScore?: number;
}

export interface AnalysisResponseData {
  success: boolean;
  analysisId: string;
  imagePath?: string;
  profile: CustomerAppearanceProfile;
  topRecommendations: RecommendationItem[];
  normalGlassesRecommendations?: RecommendationItem[];
  sunglassesRecommendations?: RecommendationItem[];
  errorMessage?: string;
}
