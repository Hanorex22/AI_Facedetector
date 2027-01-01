"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  Camera,
  RotateCcw,
  Sliders,
  ChevronLeft,
  ChevronRight,
  Download,
  Heart,
  SlidersHorizontal,
  ArrowLeft,
  Check,
  Cpu,
  AlertCircle,
  RefreshCw,
} from "lucide-react";
import {
  getFrame,
  getFrames,
  saveTryOnSnapshot,
  toggleFavorite,
  getFrameAssetUrl,
  getFrameAssetMeta,
  type FrameTryOnAnchors,
} from "@/lib/api";
import { useSession } from "@/hooks/useSession";
import { Frame } from "@/types";
import {
  initFaceMesh,
  detectLandmarks,
  resetSmoother,
  isFaceMeshReady,
  getFaceMeshError,
  type FaceAnchors,
  type FaceDetectionResult,
} from "@/lib/faceMesh";

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------
const FRAME_ASSET_CACHE: Record<string, HTMLImageElement> = {};
const FRAME_ANCHORS_CACHE: Record<string, Partial<FrameTryOnAnchors>> = {};
const FALLBACK_FRAME_ASPECT = 220 / 600;
const FRAME_WIDTH_IPD_RATIO = 1.98;
const FRAME_WIDTH_EYE_SPAN_RATIO = 1.34;
const DEFAULT_LENS_SPAN_NORM = 0.50;
const DEFAULT_EYE_LINE_Y_NORM = 0.48;
const FACE_LOST_GRACE_MS = 550;

type TryOnStage =
  | "Initialising camera..."
  | "Detecting face..."
  | "Loading selected frame..."
  | "Aligning spectacle..."
  | "Virtual try-on ready";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/** Load exact database frame asset into HTMLImageElement and cache by frameId + version. */
function loadFrameImage(frameId: string, cacheKey?: string): Promise<HTMLImageElement> {
  const key = `${frameId}:${cacheKey || ""}`;
  const cached = FRAME_ASSET_CACHE[key];
  if (cached && cached.complete && cached.naturalWidth > 0) {
    return Promise.resolve(cached);
  }
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    const base = getFrameAssetUrl(frameId);
    img.src = cacheKey ? `${base}?v=${encodeURIComponent(cacheKey)}` : base;
    img.onload = () => {
      if (img.naturalWidth > 0) {
        FRAME_ASSET_CACHE[key] = img;
        resolve(img);
      } else {
        reject(new Error("Loaded frame image is empty."));
      }
    };
    img.onerror = () => reject(new Error("Failed to load selected product image."));
  });
}

/** Load exact normalized anchor metadata computed from the frame PNG. */
async function loadFrameAnchors(frameId: string, cacheKey?: string): Promise<Partial<FrameTryOnAnchors>> {
  const key = `${frameId}:${cacheKey || ""}`;
  if (FRAME_ANCHORS_CACHE[key]) return FRAME_ANCHORS_CACHE[key];
  try {
    const meta = await getFrameAssetMeta(frameId, cacheKey);
    const anchors = meta?.anchors || {};
    FRAME_ANCHORS_CACHE[key] = anchors;
    return anchors;
  } catch (_) {
    return {};
  }
}

interface DrawRect {
  dx: number;
  dy: number;
  dw: number;
  dh: number;
}

/**
 * Compute Lenskart-style anchor-locked overlay geometry from:
 *   - Customer MediaPipe landmarks (iris centers, outer eye corners, nose bridge, cheeks)
 *   - Head orientation (roll, yaw, pitch)
 *   - Exact product PNG geometry (lensCenterDistNorm, bridgeX, eyeLineYNorm)
 *   - Physical DB dimensions when available
 */
function computeOverlay(
  cw: number,
  ch: number,
  anchors: FaceAnchors | null,
  scale: number,
  offsetX: number,
  offsetY: number,
  rotationDeg: number,
  yawDeg: number,
  pitchDeg: number = 0,
  frameSizeLabel: string = "Medium",
  imgAspect: number = FALLBACK_FRAME_ASPECT,
  drawRect?: DrawRect,
  frameDimensions?: Record<string, any> | null,
  productAnchors?: Partial<FrameTryOnAnchors> | null,
) {
  const rx0 = drawRect ? drawRect.dx : 0;
  const ry0 = drawRect ? drawRect.dy : 0;
  const rw = drawRect ? drawRect.dw : cw;
  const rh = drawRect ? drawRect.dh : ch;

  const anchorBridgeX =
    productAnchors?.bridgeX && productAnchors.bridgeX >= 0.40 && productAnchors.bridgeX <= 0.60
      ? productAnchors.bridgeX
      : 0.50;
  const anchorEyeLineY =
    productAnchors?.eyeLineYNorm && productAnchors.eyeLineYNorm >= 0.28 && productAnchors.eyeLineYNorm <= 0.64
      ? productAnchors.eyeLineYNorm
      : DEFAULT_EYE_LINE_Y_NORM;
  const lensSpanNorm =
    productAnchors?.lensCenterDistNorm &&
    productAnchors.lensCenterDistNorm >= 0.34 &&
    productAnchors.lensCenterDistNorm <= 0.68
      ? productAnchors.lensCenterDistNorm
      : DEFAULT_LENS_SPAN_NORM;

  let eyeCX = rx0 + rw * 0.5;
  let eyeCY = ry0 + rh * 0.42;
  let frameW = rw * 0.42;
  let rollRad = 0;

  if (anchors) {
    const lx = rx0 + anchors.leftEyeCenter.x * rw;
    const ly = ry0 + anchors.leftEyeCenter.y * rh;
    const rx = rx0 + anchors.rightEyeCenter.x * rw;
    const ry = ry0 + anchors.rightEyeCenter.y * rh;

    const eyesMidX = (lx + rx) / 2;
    const eyesMidY = (ly + ry) / 2;

    // Anchor horizontally at eyes midpoint blended gently with nose bridge saddle (6)
    const nbMid = anchors.noseBridgeMid || anchors.noseBridgeTop;
    if (nbMid) {
      const nbX = rx0 + nbMid.x * rw;
      const nbY = ry0 + nbMid.y * rh;
      eyeCX = eyesMidX * 0.84 + nbX * 0.16;
      // Align pupil eye-line directly with eyes (only 8% bridge-mid anchor so upper rim never covers eyebrows)
      eyeCY = eyesMidY * 0.92 + nbY * 0.08;
    } else {
      eyeCX = eyesMidX;
      eyeCY = eyesMidY;
    }

    // Subtle vertical adjustment for head pitch
    eyeCY += (pitchDeg / 25) * (rh * 0.010);

    const ipdPx = Math.hypot(rx - lx, ry - ly);

    // Primary scale: match the frame's ACTUAL measured lens-center spacing to customer IPD
    const lensAnchoredW = (ipdPx * 0.99) / lensSpanNorm;

    // Cross-check with outer eye corner span for stability across wide/close-set eyes
    let spanRefW = ipdPx * FRAME_WIDTH_IPD_RATIO;
    if (anchors.leftEyeOuter && anchors.rightEyeOuter) {
      const lox = rx0 + anchors.leftEyeOuter.x * rw;
      const loy = ry0 + anchors.leftEyeOuter.y * rh;
      const rox = rx0 + anchors.rightEyeOuter.x * rw;
      const roy = ry0 + anchors.rightEyeOuter.y * rh;
      const outerSpanPx = Math.hypot(rox - lox, roy - loy);
      if (outerSpanPx > ipdPx) {
        spanRefW = outerSpanPx * FRAME_WIDTH_EYE_SPAN_RATIO;
      }
    }

    frameW = lensAnchoredW * 0.72 + spanRefW * 0.28;

    // Clamp proportionally to outer cheekbone width (0.82 - 0.98) so frames sit naturally
    if (anchors.leftCheek && anchors.rightCheek) {
      const lcx = rx0 + anchors.leftCheek.x * rw;
      const rcx = rx0 + anchors.rightCheek.x * rw;
      const faceW = Math.abs(rcx - lcx);
      if (faceW > 20) {
        frameW = Math.max(faceW * 0.82, Math.min(faceW * 0.98, frameW));
      }
    }

    rollRad = Math.atan2(ry - ly, rx - lx);
  }

  // Factor physical frame dimensions when stored in DB
  let dimRatio = 1.0;
  if (frameDimensions && frameDimensions.lensWidthMm) {
    const lensW = Number(frameDimensions.lensWidthMm);
    const bridgeW = Number(frameDimensions.bridgeWidthMm || 18);
    if (!Number.isNaN(lensW) && lensW >= 38 && lensW <= 65) {
      const totalFrontMm = lensW * 2 + bridgeW + 16;
      dimRatio = Math.max(0.90, Math.min(1.10, totalFrontMm / 138));
    }
  }

  const sizeMultiplier =
    dimRatio !== 1.0
      ? dimRatio
      : frameSizeLabel.toLowerCase() === "small"
      ? 0.94
      : frameSizeLabel.toLowerCase() === "large"
      ? 1.05
      : 1.0;

  const finalW = frameW * sizeMultiplier * scale;
  const safeAspect = imgAspect > 0.08 && imgAspect < 1.2 ? imgAspect : FALLBACK_FRAME_ASPECT;
  const finalH = finalW * safeAspect;
  const finalX = eyeCX + offsetX;
  const finalY = eyeCY + offsetY;
  const finalAngle = rollRad + (rotationDeg * Math.PI) / 180;

  return {
    finalX,
    finalY,
    finalW,
    finalH,
    finalAngle,
    yawDeg,
    anchorBridgeX,
    anchorEyeLineY,
  };
}

/**
 * Validate geometric fitting alignment before showing Try-On as ready.
 */
function validateFitting(
  anchors: FaceAnchors | null,
  confidence: number,
  yawDeg: number,
  finalW: number,
  rw: number,
  drawRect?: DrawRect
): { valid: boolean; warning: string | null } {
  if (!anchors) return { valid: false, warning: "No facial landmarks detected yet." };
  if (confidence < 0.65) {
    return { valid: false, warning: "Low facial landmark confidence — move to brighter, even lighting." };
  }
  if (Math.abs(yawDeg) > 28) {
    return { valid: false, warning: "Head turned too far — face closer to the camera for accurate fitting." };
  }
  const rx0 = drawRect ? drawRect.dx : 0;
  const activeW = drawRect ? drawRect.dw : rw;
  if (anchors.leftCheek && anchors.rightCheek) {
    const faceW = Math.abs((anchors.rightCheek.x - anchors.leftCheek.x) * activeW);
    if (faceW > 20) {
      const ratio = finalW / faceW;
      if (ratio < 0.68 || ratio > 1.28) {
        return { valid: false, warning: "Frame scale out of normal facial proportion — adjust Frame Scale or center face." };
      }
    }
  }
  const lcx = rx0 + anchors.leftEyeCenter.x * activeW;
  const rcx = rx0 + anchors.rightEyeCenter.x * activeW;
  if (rcx - lcx < 16) {
    return { valid: false, warning: "Move closer so both eyes are clearly visible." };
  }
  return { valid: true, warning: null };
}

/**
 * Draw the connected spectacle assembly in proper depth layers:
 *   Layer 1: Customer face video/photo (already rendered on canvas)
 *   Layer 2: Rear temple arms extending from exact frame hinges towards
 *            estimated left/right ear/temple landmarks, with yaw-based
 *            perspective & head-side occlusion so the far-side arm hides
 *            behind the head as the customer turns.
 *   Layer 3: Exact processed front spectacle frame PNG (clear lenses or
 *            preserved Sunglasses tint, hinges, nose bridge, nose pads).
 *   Layer 4: Subtle hinge junction highlights locking arms to front frame.
 */
function drawSpectacleOverlay(
  ctx: CanvasRenderingContext2D,
  frameImg: HTMLImageElement,
  cw: number,
  ch: number,
  anchors: FaceAnchors | null,
  scale: number,
  offsetX: number,
  offsetY: number,
  rotationDeg: number,
  yawDeg: number,
  pitchDeg: number = 0,
  frameSizeLabel: string = "Medium",
  isSunglasses: boolean = false,
  drawRect?: DrawRect,
  frameDimensions?: Record<string, any> | null,
  productAnchors?: Partial<FrameTryOnAnchors> | null,
): void {
  if (!frameImg || !frameImg.complete || !frameImg.naturalWidth) return;

  const imgAspect = frameImg.naturalHeight / Math.max(1, frameImg.naturalWidth);
  const {
    finalX,
    finalY,
    finalW,
    finalH,
    finalAngle,
    anchorBridgeX,
    anchorEyeLineY,
  } = computeOverlay(
    cw,
    ch,
    anchors,
    scale,
    offsetX,
    offsetY,
    rotationDeg,
    yawDeg,
    pitchDeg,
    frameSizeLabel,
    imgAspect,
    drawRect,
    frameDimensions,
    productAnchors,
  );

  // Transform helper matching front-frame local coords -> canvas world coords
  const yawRad = (yawDeg * Math.PI) / 180;
  const applyYaw = Math.abs(yawDeg) > 2.5;
  const yawScaleX = applyYaw ? Math.max(0.72, Math.cos(yawRad * 0.92)) : 1;
  const yawSkewY = applyYaw ? Math.sin(yawRad) * 0.08 : 0;

  const drawX = -finalW * anchorBridgeX;
  const drawY = -finalH * anchorEyeLineY;

  const localToWorld = (lx: number, ly: number): { x: number; y: number } => {
    const px = yawScaleX * lx;
    const py = yawSkewY * lx + ly;
    const cosA = Math.cos(finalAngle);
    const sinA = Math.sin(finalAngle);
    return {
      x: finalX + cosA * px - sinA * py,
      y: finalY + sinA * px + cosA * py,
    };
  };

  // Exact hinge locations in local & world coordinates from processed product image
  const lhxNorm = productAnchors?.leftHingeX ?? 0.04;
  const lhyNorm = productAnchors?.leftHingeY ?? Math.min(0.42, anchorEyeLineY * 0.68);
  const rhxNorm = productAnchors?.rightHingeX ?? 0.96;
  const rhyNorm = productAnchors?.rightHingeY ?? Math.min(0.42, anchorEyeLineY * 0.68);

  const leftHingeW = localToWorld(drawX + finalW * lhxNorm, drawY + finalH * lhyNorm);
  const rightHingeW = localToWorld(drawX + finalW * rhxNorm, drawY + finalH * rhyNorm);

  const templeColor = productAnchors?.templeColorHex || "#27272a";
  const armThickness = Math.max(
    2.2,
    Math.min(7.5, finalH * (productAnchors?.templeThicknessNorm ?? 0.045) * 0.9)
  );

  // -------------------------------------------------------------------------
  // LAYER 2: Connected rear temple arms extending toward customer's ears
  // (Rendered BEHIND the front frame, with yaw-based side occlusion)
  // -------------------------------------------------------------------------
  if (anchors) {
    const rx0 = drawRect ? drawRect.dx : 0;
    const ry0 = drawRect ? drawRect.dy : 0;
    const rw = drawRect ? drawRect.dw : cw;
    const rh = drawRect ? drawRect.dh : ch;

    const drawRearTemple = (
      side: "left" | "right",
      hinge: { x: number; y: number },
      earPt?: { x: number; y: number },
      templePt?: { x: number; y: number },
      cheekPt?: { x: number; y: number },
    ) => {
      // Visibility/occlusion driven by head yaw:
      // yawDeg > 0 => right cheek/ear faces camera (right visible), left ear hidden behind head
      // yawDeg < 0 => left cheek/ear faces camera (left visible), right ear hidden behind head
      const sideFactor = side === "right" ? yawDeg : -yawDeg;

      // On straight front-facing poses (|yaw| <= 4 deg), temples recede straight into depth
      // behind the front frame endpieces rather than sticking out sideways.
      if (Math.abs(yawDeg) <= 4.0) {
        return;
      }

      // Hide far-side arm smoothly behind the head when turned away
      let opacity = 0.0;
      if (sideFactor > 4.0) {
        opacity = Math.min(0.86, 0.35 + ((sideFactor - 4.0) / 18.0) * 0.51);
      }
      if (opacity <= 0.04) return;

      // Extend smoothly from exact outer hinge toward visible ear/temple landmark along head side
      const refPt = earPt || templePt || cheekPt;
      const sideDir = side === "left" ? -1 : 1;
      let targetX = hinge.x + sideDir * finalW * 0.14;
      let targetY = hinge.y + finalH * 0.12;

      if (refPt) {
        const refX = rx0 + refPt.x * rw;
        const refY = ry0 + refPt.y * rh;
        const dx = refX - hinge.x;
        // Only extend outward/backward toward the ear side (never inward across the lens/eye)
        const outwardDx = side === "left" ? Math.min(-4, dx) : Math.max(4, dx);
        const maxReachX = finalW * 0.28;
        targetX =
          hinge.x +
          (side === "left"
            ? Math.max(-maxReachX, outwardDx)
            : Math.min(maxReachX, outwardDx));
        targetY = refY * 0.50 + (hinge.y + finalH * 0.10) * 0.50;
      }

      const armLen = Math.hypot(targetX - hinge.x, targetY - hinge.y);
      if (armLen < 4) return;

      const ctrlX = (hinge.x + targetX) * 0.5;
      const ctrlY = hinge.y + (targetY - hinge.y) * 0.22;

      ctx.save();
      ctx.globalAlpha = opacity;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";

      // Subtle shadow behind temple arm against cheek/temple skin
      ctx.strokeStyle = "rgba(0, 0, 0, 0.26)";
      ctx.lineWidth = armThickness + 1.4;
      ctx.beginPath();
      ctx.moveTo(hinge.x, hinge.y + 1.2);
      ctx.quadraticCurveTo(ctrlX, ctrlY + 1.2, targetX, targetY + 1.2);
      ctx.stroke();

      // Product-colored temple arm tapering softly toward the ear
      const grad = ctx.createLinearGradient(hinge.x, hinge.y, targetX, targetY);
      grad.addColorStop(0, templeColor);
      grad.addColorStop(0.75, templeColor);
      grad.addColorStop(1, "rgba(0, 0, 0, 0.30)");
      ctx.strokeStyle = grad;
      ctx.lineWidth = armThickness;
      ctx.beginPath();
      ctx.moveTo(hinge.x, hinge.y);
      ctx.quadraticCurveTo(ctrlX, ctrlY, targetX, targetY);
      ctx.stroke();

      ctx.restore();
    };

    drawRearTemple("left", leftHingeW, anchors.leftEar, anchors.leftTemple, anchors.leftCheek);
    drawRearTemple("right", rightHingeW, anchors.rightEar, anchors.rightTemple, anchors.rightCheek);
  }

  // -------------------------------------------------------------------------
  // LAYER 3: Exact processed front spectacle frame PNG
  // -------------------------------------------------------------------------
  ctx.save();
  ctx.translate(finalX, finalY);
  ctx.rotate(finalAngle);

  if (applyYaw) {
    ctx.transform(yawScaleX, yawSkewY, 0, 1, 0, 0);
  }

  // Soft natural contact shadow beneath frame bridge & rims
  ctx.shadowColor = "rgba(0, 0, 0, 0.30)";
  ctx.shadowBlur = 9;
  ctx.shadowOffsetY = 3;

  // Draw the exact product image so its measured (bridgeX, eyeLineY) pins onto (0, 0)
  ctx.drawImage(frameImg, drawX, drawY, finalW, finalH);

  ctx.shadowColor = "transparent";
  ctx.shadowBlur = 0;
  ctx.shadowOffsetY = 0;

  // Very subtle upper specular glint on clear Normal Glasses only (keep Sunglasses original tint untouched)
  if (!isSunglasses) {
    ctx.globalAlpha = 0.05;
    ctx.fillStyle = "#ffffff";
    ctx.beginPath();
    ctx.ellipse(-finalW * 0.25, -finalH * 0.10, finalW * 0.045, finalH * 0.03, -0.35, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.ellipse(finalW * 0.25, -finalH * 0.10, finalW * 0.045, finalH * 0.03, -0.35, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalAlpha = 1.0;
  }

  ctx.restore();

  // -------------------------------------------------------------------------
  // LAYER 4: Subtle hinge connector pin highlights locking arms to front edges
  // -------------------------------------------------------------------------
  if (anchors) {
    ctx.save();
    ctx.fillStyle = templeColor;
    ctx.globalAlpha = 0.65;
    const pinR = Math.max(1.5, Math.min(3.2, armThickness * 0.45));
    for (const hPt of [leftHingeW, rightHingeW]) {
      ctx.beginPath();
      ctx.arc(hPt.x, hPt.y, pinR, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }
}

function resolveStaticPhotoUrl(url: string | null): string | null {
  if (!url) return null;
  if (url.startsWith("/storage/") && typeof window !== "undefined" && window.location.port !== "3000" && window.location.protocol !== "https:") {
    const apiBase = process.env.NEXT_PUBLIC_API_URL || `${window.location.protocol}//${window.location.hostname}:8000/api/v1`;
    return `${apiBase.replace(/\/api\/v1\/?$/, "")}${url}`;
  }
  return url;
}

// ---------------------------------------------------------------------------
// Page component
// ---------------------------------------------------------------------------

export default function TryOnPage() {
  const params = useParams();
  const router = useRouter();
  const initialFrameId = params?.frameId as string;
  const { sessionId, activeProfile, lastPhotoUrl } = useSession();

  const [currentFrame, setCurrentFrame] = useState<Frame | null>(null);
  const [siblingFrames, setSiblingFrames] = useState<Frame[]>([]);
  const [frameIndex, setFrameIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [frameLoadError, setFrameLoadError] = useState<string | null>(null);
  const [assetError, setAssetError] = useState<string | null>(null);
  const [assetLoading, setAssetLoading] = useState(false);

  const [isCameraMode, setIsCameraMode] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [fitWarning, setFitWarning] = useState<string | null>(null);
  const [tryOnStage, setTryOnStage] = useState<TryOnStage>("Loading selected frame...");
  const [isSaved, setIsSaved] = useState(false);
  const [isFavorited, setIsFavorited] = useState(false);

  // Manual Fit Adjustments (preserved)
  const [scale, setScale] = useState(1.0);
  const [offsetY, setOffsetY] = useState(0);
  const [offsetX, setOffsetX] = useState(0);
  const [rotationDeg, setRotationDeg] = useState(0);

  // MediaPipe live tracking state
  const [mpReady, setMpReady] = useState(false);
  const [faceDetected, setFaceDetected] = useState(false);
  const [mpStatus, setMpStatus] = useState<"idle" | "loading" | "ready" | "error">("idle");
  const [facingMode, setFacingMode] = useState<"user" | "environment">("user");

  // Mutable refs for 30 FPS canvas rendering without stale React closures
  const detectionRef = useRef<FaceDetectionResult | null>(null);
  const lastStableDetectionRef = useRef<{ res: FaceDetectionResult; at: number } | null>(null);
  const staticDetectionRef = useRef<FaceDetectionResult | null>(null);
  const frameImgRef = useRef<HTMLImageElement | null>(null);
  const frameAnchorsRef = useRef<Partial<FrameTryOnAnchors> | null>(null);
  const bgImgRef = useRef<HTMLImageElement | null>(null);
  const activeFrameIdRef = useRef<string>("");
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const animIdRef = useRef<number>(0);
  const detectingRef = useRef(false);
  const touchStartRef = useRef<{ x: number; y: number; dist?: number; time: number } | null>(null);

  // -------------------------------------------------------------------------
  // 1. Load exact selected frame by ID + same-category sibling catalog
  // -------------------------------------------------------------------------
  const loadSelectedProduct = useCallback(async (targetId: string) => {
    try {
      setLoading(true);
      setFrameLoadError(null);
      setTryOnStage("Loading selected frame...");

      const exactFrame = await getFrame(targetId);
      if (!exactFrame || exactFrame.id !== targetId) {
        throw new Error(`Product '${targetId}' could not be retrieved from the database.`);
      }
      setCurrentFrame(exactFrame);
      activeFrameIdRef.current = exactFrame.id;

      // Load sibling frames strictly within the same category (Normal Glasses vs Sunglasses)
      const cat = exactFrame.category || "Normal Glasses";
      const siblingsRes = await getFrames({ category: cat, limit: 100 });
      const items = siblingsRes.items || [];
      const hasExact = items.some((f) => f.id === exactFrame.id);
      const list = hasExact ? items : [exactFrame, ...items];
      setSiblingFrames(list);
      setFrameIndex(Math.max(0, list.findIndex((f) => f.id === exactFrame.id)));
    } catch (err: any) {
      console.error("Failed to load exact try-on frame:", err);
      setCurrentFrame(null);
      setFrameLoadError(
        err?.message || "Unable to load the selected frame from the inventory database."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!initialFrameId) {
      setFrameLoadError("No frame ID specified.");
      setLoading(false);
      return;
    }
    loadSelectedProduct(initialFrameId);
  }, [initialFrameId, loadSelectedProduct]);

  // -------------------------------------------------------------------------
  // 2. Load cached background photo when in static mode + detect landmarks if missing
  // -------------------------------------------------------------------------
  useEffect(() => {
    const resolved = resolveStaticPhotoUrl(lastPhotoUrl);
    if (!resolved) {
      bgImgRef.current = null;
      staticDetectionRef.current = null;
      return;
    }
    let cancelled = false;
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = async () => {
      if (cancelled || img.naturalWidth <= 0) return;
      bgImgRef.current = img;
      renderCanvas();

      // Always prefer fresh browser MediaPipe iris/nose landmarks for static photo mode
      try {
        const ok = isFaceMeshReady() ? true : await initFaceMesh();
        if (ok && !cancelled) {
          const det = await detectLandmarks(img, false, false);
          if (det.detected && !cancelled) {
            staticDetectionRef.current = det;
            renderCanvas();
          }
        }
      } catch (_) {}
    };
    img.onerror = () => {
      if (!cancelled) {
        bgImgRef.current = null;
        renderCanvas();
      }
    };
    img.src = resolved;
    return () => {
      cancelled = true;
    };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lastPhotoUrl]);

  // -------------------------------------------------------------------------
  // 3. Load exact product overlay PNG whenever currentFrame changes
  // -------------------------------------------------------------------------
  const loadActiveOverlayAsset = useCallback(async (frame: Frame) => {
    const expectedId = frame.id;
    activeFrameIdRef.current = expectedId;
    frameImgRef.current = null;
    frameAnchorsRef.current = null;
    setAssetError(null);
    setAssetLoading(true);
    setTryOnStage("Loading selected frame...");

    try {
      const cacheKey = `v6_${frame.image_url || ""}_${frame.category || ""}_${frame.shape || ""}`;
      const [img, productAnchors] = await Promise.all([
        loadFrameImage(frame.id, cacheKey),
        loadFrameAnchors(frame.id, cacheKey),
      ]);
      if (activeFrameIdRef.current !== expectedId) return;
      frameImgRef.current = img;
      frameAnchorsRef.current = productAnchors;
      setTryOnStage(isCameraMode ? (faceDetected ? "Virtual try-on ready" : "Detecting face...") : "Virtual try-on ready");
      renderCanvas();
    } catch (err: any) {
      if (activeFrameIdRef.current !== expectedId) return;
      frameImgRef.current = null;
      frameAnchorsRef.current = null;
      setAssetError(err?.message || `Failed to load product image for ${frame.name}.`);
      renderCanvas();
    } finally {
      if (activeFrameIdRef.current === expectedId) {
        setAssetLoading(false);
      }
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isCameraMode, faceDetected]);

  useEffect(() => {
    if (!currentFrame) return;
    loadActiveOverlayAsset(currentFrame);
  }, [currentFrame, loadActiveOverlayAsset]);

  // -------------------------------------------------------------------------
  // 4. Canvas composite renderer (used both on demand & in animation loop)
  // -------------------------------------------------------------------------
  const drawComposite = useCallback((ctx: CanvasRenderingContext2D, cw: number, ch: number) => {
    ctx.clearRect(0, 0, cw, ch);

    const drawContainRect = (mediaW: number, mediaH: number): DrawRect => {
      const s = Math.min(cw / Math.max(1, mediaW), ch / Math.max(1, mediaH));
      const dw = mediaW * s;
      const dh = mediaH * s;
      return { dx: (cw - dw) / 2, dy: (ch - dh) / 2, dw, dh };
    };

    const drawCoverRect = (mediaW: number, mediaH: number): DrawRect => {
      const s = Math.max(cw / Math.max(1, mediaW), ch / Math.max(1, mediaH));
      const dw = mediaW * s;
      const dh = mediaH * s;
      return { dx: (cw - dw) / 2, dy: (ch - dh) / 2, dw, dh };
    };

    let drawRect: DrawRect | undefined;
    if (isCameraMode && videoRef.current && videoRef.current.readyState >= 2) {
      const video = videoRef.current;
      const vw = video.videoWidth || cw;
      const vh = video.videoHeight || ch;
      const rect = drawCoverRect(vw, vh);
      drawRect = rect;

      ctx.fillStyle = "#0B0F17";
      ctx.fillRect(0, 0, cw, ch);
      ctx.save();
      if (facingMode === "user") {
        ctx.translate(cw, 0);
        ctx.scale(-1, 1);
      }
      ctx.drawImage(video, rect.dx, rect.dy, rect.dw, rect.dh);
      ctx.restore();
    } else if (bgImgRef.current && bgImgRef.current.complete && bgImgRef.current.naturalWidth > 0) {
      const bgImg = bgImgRef.current;
      const rect = drawContainRect(bgImg.naturalWidth, bgImg.naturalHeight);
      drawRect = rect;
      ctx.fillStyle = "#0B0F17";
      ctx.fillRect(0, 0, cw, ch);
      ctx.drawImage(bgImg, rect.dx, rect.dy, rect.dw, rect.dh);
    } else {
      ctx.fillStyle = "#111827";
      ctx.fillRect(0, 0, cw, ch);
      ctx.fillStyle = "#e5e7eb";
      ctx.beginPath();
      ctx.ellipse(cw / 2, ch * 0.46, cw * 0.27, ch * 0.35, 0, 0, Math.PI * 2);
      ctx.fill();
    }

    if (!frameImgRef.current) return;

    // Select active facial landmarks (live detection or static profile/detected landmarks)
    let activeRes: FaceDetectionResult | null = null;
    if (isCameraMode) {
      const live = detectionRef.current;
      if (live?.detected && live.anchors) {
        activeRes = live;
      } else if (
        lastStableDetectionRef.current &&
        Date.now() - lastStableDetectionRef.current.at <= FACE_LOST_GRACE_MS
      ) {
        activeRes = lastStableDetectionRef.current.res;
      }
    } else {
      // Prefer fresh browser MediaPipe iris/nose landmarks over coarser backend fallback
      if (staticDetectionRef.current?.detected && staticDetectionRef.current.anchors) {
        activeRes = staticDetectionRef.current;
      } else {
        const storedAnchors = (activeProfile?.facialLandmarks as any)?.anchors as FaceAnchors | null;
        if (storedAnchors) {
          activeRes = {
            detected: true,
            confidence: 0.9,
            anchors: storedAnchors,
            yawDeg: activeProfile?.faceDetection?.rotation?.yaw || 0,
            pitchDeg: activeProfile?.faceDetection?.rotation?.pitch || 0,
            rollRad: 0,
            ipdNorm: 0.2,
          };
        }
      }
    }

    const anchors = activeRes?.anchors ?? null;
    const yawDeg = activeRes?.yawDeg ?? 0;
    const pitchDeg = activeRes?.pitchDeg ?? 0;
    const isSunglasses = (currentFrame?.category || "").toLowerCase().includes("sun");
    const frameDims = (currentFrame?.compatibility as any)?.dimensions || null;

    // In camera mode, pause showing the overlay if face tracking is lost past grace window
    if (isCameraMode && !anchors && mpReady) {
      return;
    }

    if (anchors) {
      const imgAspect = frameImgRef.current.naturalHeight / Math.max(1, frameImgRef.current.naturalWidth);
      const ov = computeOverlay(
        cw, ch, anchors, scale, offsetX, offsetY, rotationDeg, yawDeg, pitchDeg,
        currentFrame?.size || "Medium", imgAspect, drawRect, frameDims, frameAnchorsRef.current
      );
      const check = validateFitting(anchors, activeRes?.confidence ?? 0.9, yawDeg, ov.finalW, cw, drawRect);
      setFitWarning((prev) => (prev === check.warning ? prev : check.warning));
    }

    drawSpectacleOverlay(
      ctx,
      frameImgRef.current,
      cw,
      ch,
      anchors,
      scale,
      offsetX,
      offsetY,
      rotationDeg,
      yawDeg,
      pitchDeg,
      currentFrame?.size || "Medium",
      isSunglasses,
      drawRect,
      frameDims,
      frameAnchorsRef.current,
    );
  }, [isCameraMode, facingMode, activeProfile, currentFrame, scale, offsetX, offsetY, rotationDeg, mpReady]);

  const renderCanvas = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    drawComposite(ctx, canvas.width, canvas.height);
  }, [drawComposite]);

  useEffect(() => {
    if (!isCameraMode) renderCanvas();
  }, [isCameraMode, renderCanvas]);

  // -------------------------------------------------------------------------
  // 5. Live camera animation loop with MediaPipe face tracking
  // -------------------------------------------------------------------------
  useEffect(() => {
    if (!isCameraMode) return;

    const runDetect = async () => {
      const video = videoRef.current;
      if (!video || video.readyState < 2 || detectingRef.current || !mpReady) return;
      detectingRef.current = true;
      try {
        const result = await detectLandmarks(video, true, facingMode === "user");
        detectionRef.current = result;
        if (result.detected && result.anchors) {
          lastStableDetectionRef.current = { res: result, at: Date.now() };
          setFaceDetected(true);
          if (frameImgRef.current) {
            setTryOnStage("Virtual try-on ready");
          } else {
            setTryOnStage("Aligning spectacle...");
          }
        } else {
          const withinGrace =
            lastStableDetectionRef.current &&
            Date.now() - lastStableDetectionRef.current.at <= FACE_LOST_GRACE_MS;
          if (!withinGrace) {
            setFaceDetected(false);
            setTryOnStage("Detecting face...");
          }
        }
      } catch (_) {
      } finally {
        detectingRef.current = false;
      }
    };

    let frameCount = 0;
    const loop = () => {
      renderCanvas();
      frameCount++;
      if (frameCount % 2 === 0) runDetect();
      animIdRef.current = requestAnimationFrame(loop);
    };
    animIdRef.current = requestAnimationFrame(loop);

    return () => {
      cancelAnimationFrame(animIdRef.current);
      detectionRef.current = null;
      lastStableDetectionRef.current = null;
    };
  }, [isCameraMode, mpReady, facingMode, renderCanvas]);

  // Stop camera on unmount
  useEffect(() => {
    return () => {
      cancelAnimationFrame(animIdRef.current);
      streamRef.current?.getTracks().forEach((t) => t.stop());
    };
  }, []);

  // -------------------------------------------------------------------------
  // 6. Camera start / stop & flip
  // -------------------------------------------------------------------------
  const startCameraMode = async (targetFacing: "user" | "environment" = facingMode) => {
    setCameraError(null);
    setTryOnStage("Initialising camera...");
    try {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: targetFacing, width: { ideal: 1280 }, height: { ideal: 720 } },
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      resetSmoother();
      detectionRef.current = null;
      lastStableDetectionRef.current = null;
      setIsCameraMode(true);
      setTryOnStage("Detecting face...");

      if (!isFaceMeshReady()) {
        setMpStatus("loading");
        const ok = await initFaceMesh();
        setMpStatus(ok ? "ready" : "error");
        setMpReady(ok);
        if (!ok) {
          setCameraError(
            getFaceMeshError() ||
              "Real-time face landmark model could not initialize; retry camera or adjust fit manually."
          );
        }
      } else {
        setMpStatus("ready");
        setMpReady(true);
      }
    } catch (err: any) {
      setCameraError(
        err?.name === "NotAllowedError"
          ? "Camera permission denied. Please allow camera access in browser settings and retry."
          : "Unable to access camera for live try-on. Check device camera availability."
      );
      setIsCameraMode(false);
    }
  };

  const toggleFacingMode = () => {
    const nextMode = facingMode === "user" ? "environment" : "user";
    setFacingMode(nextMode);
    startCameraMode(nextMode);
  };

  const stopCameraMode = () => {
    cancelAnimationFrame(animIdRef.current);
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    detectionRef.current = null;
    lastStableDetectionRef.current = null;
    setIsCameraMode(false);
    setFaceDetected(false);
    setTryOnStage(frameImgRef.current ? "Virtual try-on ready" : "Loading selected frame...");
    setTimeout(() => renderCanvas(), 60);
  };

  // -------------------------------------------------------------------------
  // Touch Gestures for Mobile (Pan to move, Pinch to scale, Double-tap reset)
  // -------------------------------------------------------------------------
  const handleTouchStart = (e: React.TouchEvent<HTMLCanvasElement>) => {
    const now = Date.now();
    if (e.touches.length === 1) {
      if (touchStartRef.current && now - touchStartRef.current.time < 300) {
        setScale(1.0);
        setOffsetX(0);
        setOffsetY(0);
        setRotationDeg(0);
        touchStartRef.current = null;
        return;
      }
      touchStartRef.current = { x: e.touches[0].clientX, y: e.touches[0].clientY, time: now };
    } else if (e.touches.length === 2) {
      const dx = e.touches[0].clientX - e.touches[1].clientX;
      const dy = e.touches[0].clientY - e.touches[1].clientY;
      touchStartRef.current = {
        x: (e.touches[0].clientX + e.touches[1].clientX) / 2,
        y: (e.touches[0].clientY + e.touches[1].clientY) / 2,
        dist: Math.hypot(dx, dy),
        time: now,
      };
    }
  };

  const handleTouchMove = (e: React.TouchEvent<HTMLCanvasElement>) => {
    if (!touchStartRef.current) return;
    if (e.touches.length === 1) {
      const dx = e.touches[0].clientX - touchStartRef.current.x;
      const dy = e.touches[0].clientY - touchStartRef.current.y;
      setOffsetX((prev) => prev + dx * 0.7);
      setOffsetY((prev) => prev + dy * 0.7);
      touchStartRef.current.x = e.touches[0].clientX;
      touchStartRef.current.y = e.touches[0].clientY;
    } else if (e.touches.length === 2 && touchStartRef.current.dist) {
      const dx = e.touches[0].clientX - e.touches[1].clientX;
      const dy = e.touches[0].clientY - e.touches[1].clientY;
      const dist = Math.hypot(dx, dy);
      const ratio = dist / touchStartRef.current.dist;
      setScale((prev) => Math.max(0.65, Math.min(1.8, prev * (1 + (ratio - 1) * 0.5))));
      touchStartRef.current.dist = dist;
    }
  };

  const handleTouchEnd = () => {
    touchStartRef.current = null;
  };

  // -------------------------------------------------------------------------
  // 7. Explicit frame switching (restricted to same category, exact DB ID)
  // -------------------------------------------------------------------------
  const selectExplicitFrame = useCallback(
    async (target: Frame, idx: number) => {
      setFrameIndex(idx);
      setIsSaved(false);
      setAssetError(null);
      try {
        // Fetch fresh exact record by DB ID to ensure synchronized product details
        const fresh = await getFrame(target.id);
        setCurrentFrame(fresh);
      } catch (_) {
        setCurrentFrame(target);
      }
      // Keep URL synchronized without forcing full page reload
      if (typeof window !== "undefined") {
        window.history.replaceState(null, "", `/try-on/${target.id}`);
      }
    },
    []
  );

  const switchFrame = (direction: "prev" | "next") => {
    if (!siblingFrames.length) return;
    let newIdx = direction === "next" ? frameIndex + 1 : frameIndex - 1;
    if (newIdx < 0) newIdx = siblingFrames.length - 1;
    if (newIdx >= siblingFrames.length) newIdx = 0;
    selectExplicitFrame(siblingFrames[newIdx], newIdx);
  };

  // -------------------------------------------------------------------------
  // 8. Capture & Download exact rendered face + spectacle overlay
  // -------------------------------------------------------------------------
  const buildSnapshotDataUrl = (): string | null => {
    const canvas = canvasRef.current;
    if (!canvas) return null;
    const out = document.createElement("canvas");
    out.width = canvas.width;
    out.height = canvas.height;
    const ctx = out.getContext("2d");
    if (!ctx) return null;
    drawComposite(ctx, out.width, out.height);
    return out.toDataURL("image/png");
  };

  const captureTryOnSnapshot = async () => {
    if (!currentFrame) return;
    try {
      const dataUrl = buildSnapshotDataUrl();
      if (!dataUrl) return;
      try {
        const savedList = JSON.parse(localStorage.getItem("spectacle_snapshots") || "[]");
        savedList.unshift({
          frameId: currentFrame.id,
          frameName: currentFrame.name,
          date: new Date().toISOString(),
          dataUrl,
        });
        localStorage.setItem("spectacle_snapshots", JSON.stringify(savedList.slice(0, 10)));
      } catch (_) {}

      await saveTryOnSnapshot(sessionId, currentFrame.id, dataUrl, {
        scale,
        offsetX,
        offsetY,
        rotation: rotationDeg,
      });
      setIsSaved(true);
    } catch (err: any) {
      console.error("Snapshot capture failed:", err);
      setAssetError(err?.message || "Unable to capture try-on snapshot.");
    }
  };

  const downloadSnapshot = () => {
    try {
      const dataUrl = buildSnapshotDataUrl();
      if (!dataUrl) return;
      const link = document.createElement("a");
      link.download = `tryon_${currentFrame?.name.toLowerCase().replace(/\s+/g, "_") || "frame"}.png`;
      link.href = dataUrl;
      link.click();
    } catch (err: any) {
      setAssetError(err?.message || "Unable to download try-on image.");
    }
  };

  const handleToggleFav = async () => {
    if (!currentFrame) return;
    const res = await toggleFavorite(sessionId, currentFrame.id);
    setIsFavorited(res.isFavorite);
  };

  // -------------------------------------------------------------------------
  // Loading & error states (never stuck in infinite spinner)
  // -------------------------------------------------------------------------
  if (loading) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center p-6 space-y-4">
        <div className="h-14 w-14 rounded-full border-4 border-luxury-accent/20 border-t-luxury-accent animate-spin" />
        <p className="font-serif text-lg text-white">Loading selected frame...</p>
      </div>
    );
  }

  if (frameLoadError || !currentFrame) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center p-6 space-y-4 text-center max-w-md mx-auto">
        <AlertCircle className="h-12 w-12 text-red-400" />
        <h2 className="font-serif text-2xl font-bold text-white">Selected Frame Unavailable</h2>
        <p className="text-sm text-slate-300">
          {frameLoadError || "The requested eyewear product could not be loaded from the database."}
        </p>
        <div className="flex gap-3 pt-2">
          <button
            onClick={() => initialFrameId && loadSelectedProduct(initialFrameId)}
            className="gold-gradient-btn rounded-full px-5 py-2.5 text-xs font-semibold flex items-center gap-1.5"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Retry
          </button>
          <Link
            href="/frames"
            className="rounded-full border border-luxury-border bg-luxury-card px-5 py-2.5 text-xs font-semibold text-slate-200 hover:text-white"
          >
            Explore Catalog
          </Link>
        </div>
      </div>
    );
  }

  const categoryLabel = currentFrame.category || "Normal Glasses";

  // -------------------------------------------------------------------------
  // Render
  // -------------------------------------------------------------------------
  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      {/* Top Bar Navigation & Live Pipeline Status */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          onClick={() => router.back()}
          className="flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Results
        </button>

        <div className="flex flex-wrap items-center gap-3">
          {/* Status badge */}
          <div
            className={`flex items-center gap-1.5 rounded-full px-3 py-1 text-[11px] font-semibold border ${
              assetError
                ? "bg-red-950/50 border-red-500/40 text-red-300"
                : tryOnStage === "Virtual try-on ready"
                ? "bg-emerald-950/40 border-emerald-500/40 text-emerald-300"
                : "bg-amber-950/40 border-amber-500/40 text-amber-300"
            }`}
          >
            <Cpu className="h-3 w-3" />
            {assetError ? "Image Error" : assetLoading ? "Loading selected frame..." : tryOnStage}
          </div>

          <button
            onClick={() => (isCameraMode ? stopCameraMode() : startCameraMode())}
            className={`flex items-center gap-2 rounded-full px-4 py-2 text-xs font-semibold border transition-all ${
              isCameraMode
                ? "bg-emerald-500 text-slate-900 border-emerald-400 shadow-lg shadow-emerald-500/25"
                : "bg-luxury-card border-luxury-border text-slate-300 hover:text-white"
            }`}
          >
            <Camera className="h-4 w-4" />
            {isCameraMode ? "Live Camera (Active)" : "Switch to Live Camera"}
          </button>

          {isCameraMode && (
            <button
              onClick={toggleFacingMode}
              className="rounded-full border border-luxury-border bg-luxury-card p-2 text-slate-300 hover:text-white hover:border-luxury-accent transition-all shadow-md"
              title="Flip Camera (Front / Rear)"
            >
              <RefreshCw className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>

      {/* Camera or Frame Asset Error Banners */}
      {cameraError && (
        <div className="rounded-xl border border-amber-500/40 bg-amber-950/40 p-3.5 text-xs text-amber-200 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 text-amber-400 shrink-0" />
            <span>{cameraError}</span>
          </div>
          <button
            onClick={() => startCameraMode(facingMode)}
            className="shrink-0 rounded-full bg-amber-500/20 border border-amber-400/40 px-3 py-1 font-semibold hover:bg-amber-500/30"
          >
            Retry Camera
          </button>
        </div>
      )}

      {assetError && (
        <div className="rounded-xl border border-red-500/40 bg-red-950/40 p-3.5 text-xs text-red-200 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 text-red-400 shrink-0" />
            <span>{assetError}</span>
          </div>
          <button
            onClick={() => loadActiveOverlayAsset(currentFrame)}
            className="shrink-0 rounded-full bg-red-500/20 border border-red-400/40 px-3 py-1 font-semibold hover:bg-red-500/30"
          >
            Retry Image
          </button>
        </div>
      )}

      {/* Main Try-On Interactive Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left / Center: Canvas Viewer */}
        <div className="lg:col-span-8 flex flex-col items-center">
          <div className="relative w-full max-w-2xl aspect-[4/3] rounded-3xl overflow-hidden glass-panel-gold border border-luxury-border shadow-2xl bg-luxury-dark touch-none">
            <video ref={videoRef} playsInline muted className="hidden" />

            <canvas
              ref={canvasRef}
              width={800}
              height={600}
              onTouchStart={handleTouchStart}
              onTouchMove={handleTouchMove}
              onTouchEnd={handleTouchEnd}
              className="w-full h-full object-cover cursor-grab active:cursor-grabbing"
            />

            {/* Face lost / fitting validation HUD indicator (never baked into captured PNG) */}
            {isCameraMode && mpReady && !faceDetected && (
              <div className="pointer-events-none absolute top-4 left-1/2 -translate-x-1/2 rounded-full bg-black/75 border border-amber-400/50 px-4 py-1.5 text-xs font-semibold text-amber-300 backdrop-blur-md">
                Move into view & face camera — detecting face landmarks
              </div>
            )}
            {fitWarning && (faceDetected || !isCameraMode) && (
              <div className="pointer-events-none absolute top-4 left-1/2 -translate-x-1/2 rounded-full bg-black/75 border border-amber-400/50 px-4 py-1.5 text-xs font-semibold text-amber-300 backdrop-blur-md">
                {fitWarning}
              </div>
            )}

            {/* Loading spinner overlay only while actively fetching frame overlay */}
            {assetLoading && (
              <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center bg-black/40 backdrop-blur-[1px] gap-2">
                <div className="h-9 w-9 rounded-full border-3 border-luxury-accent/30 border-t-luxury-accent animate-spin" />
                <span className="text-xs font-semibold text-white">Loading selected frame...</span>
              </div>
            )}

            {/* Previous Frame Overlay Arrow (within same category) */}
            <button
              onClick={() => switchFrame("prev")}
              className="absolute left-4 top-1/2 -translate-y-1/2 p-3 rounded-full bg-luxury-dark/70 border border-luxury-border/60 text-white hover:bg-luxury-card hover:border-luxury-accent transition-all shadow-lg backdrop-blur-sm"
              title={`Previous ${categoryLabel}`}
            >
              <ChevronLeft className="h-6 w-6" />
            </button>

            {/* Next Frame Overlay Arrow (within same category) */}
            <button
              onClick={() => switchFrame("next")}
              className="absolute right-4 top-1/2 -translate-y-1/2 p-3 rounded-full bg-luxury-dark/70 border border-luxury-border/60 text-white hover:bg-luxury-card hover:border-luxury-accent transition-all shadow-lg backdrop-blur-sm"
              title={`Next ${categoryLabel}`}
            >
              <ChevronRight className="h-6 w-6" />
            </button>

            {/* Frame Badge Overlay */}
            <div className="absolute bottom-4 left-4 right-4 flex items-center justify-between bg-luxury-dark/80 backdrop-blur-md rounded-2xl p-4 border border-luxury-border/60">
              <div>
                <div className="flex items-center gap-2">
                  {currentFrame.brand && (
                    <span className="text-[10px] uppercase font-bold tracking-wider text-luxury-accent">
                      {currentFrame.brand}
                    </span>
                  )}
                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-luxury-card border border-luxury-border text-slate-300">
                    {categoryLabel}
                  </span>
                </div>
                <h4 className="font-serif text-base font-bold text-white leading-tight">
                  {currentFrame.name}
                </h4>
                <span className="text-xs text-slate-300">
                  {currentFrame.shape} • {currentFrame.color}
                  {currentFrame.price !== null && currentFrame.price !== undefined
                    ? ` • $${Number(currentFrame.price).toFixed(2)}`
                    : ""}
                </span>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={captureTryOnSnapshot}
                  className="gold-gradient-btn rounded-xl px-4 py-2 text-xs font-semibold flex items-center gap-1.5 shadow-md shadow-luxury-accent/20"
                >
                  {isSaved ? <Check className="h-4 w-4" /> : <Camera className="h-4 w-4" />}
                  {isSaved ? "Saved" : "Capture"}
                </button>
                <button
                  onClick={downloadSnapshot}
                  className="p-2.5 rounded-xl border border-luxury-border bg-luxury-card text-slate-300 hover:text-white"
                  title="Download Image"
                >
                  <Download className="h-4 w-4" />
                </button>
              </div>
            </div>
          </div>

          {/* Quick Thumbnails Switcher (strictly same category) */}
          <div className="w-full max-w-2xl mt-4 space-y-1.5">
            <div className="flex items-center justify-between text-[11px] text-slate-400 px-1">
              <span>{categoryLabel} Collection ({siblingFrames.length})</span>
              <span>Exact DB Product Active: <strong className="text-slate-200">{currentFrame.name}</strong></span>
            </div>
            <div className="flex items-center gap-3 overflow-x-auto py-2">
              {siblingFrames.slice(0, 12).map((f, i) => (
                <button
                  key={f.id}
                  onClick={() => selectExplicitFrame(f, i)}
                  className={`shrink-0 w-24 p-2 rounded-xl border text-center transition-all ${
                    f.id === currentFrame.id
                      ? "border-luxury-accent bg-luxury-card shadow-md shadow-luxury-accent/20"
                      : "border-luxury-border bg-luxury-card/50 hover:border-slate-500"
                  }`}
                >
                  <div className="w-full h-8 flex items-center justify-center overflow-hidden">
                    <img
                      src={`${getFrameAssetUrl(f.id)}?v=${encodeURIComponent(f.image_url || f.shape)}`}
                      alt={f.name}
                      className="w-full h-full object-contain"
                      loading="lazy"
                    />
                  </div>
                  <span className="text-[10px] text-slate-300 block truncate mt-1">
                    {f.name}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Right Column: Fine-Tuning Fit Controls & Frame Details */}
        <div className="lg:col-span-4 space-y-6">
          {/* Fit Adjustment Controls (preserved) */}
          <div className="glass-panel rounded-2xl p-6 border border-luxury-border space-y-5">
            <div className="flex items-center justify-between border-b border-luxury-border/60 pb-3">
              <h4 className="font-serif text-lg font-bold text-white flex items-center gap-2">
                <Sliders className="h-4 w-4 text-luxury-accent" />
                Fit Adjustments
              </h4>
              <button
                onClick={() => {
                  setScale(1.0);
                  setOffsetY(0);
                  setOffsetX(0);
                  setRotationDeg(0);
                }}
                className="text-[11px] text-luxury-accent hover:underline flex items-center gap-1"
              >
                <RotateCcw className="h-3 w-3" /> Reset
              </button>
            </div>

            {/* Frame Scale */}
            <div className="space-y-1.5">
              <div className="flex justify-between text-xs">
                <span className="text-slate-300">Frame Scale</span>
                <span className="text-luxury-accent font-semibold">{Math.round(scale * 100)}%</span>
              </div>
              <input
                type="range"
                min="0.75"
                max="1.35"
                step="0.02"
                value={scale}
                onChange={(e) => setScale(parseFloat(e.target.value))}
                className="w-full accent-luxury-accent h-1.5 bg-luxury-dark rounded-lg cursor-pointer"
              />
            </div>

            {/* Nose Bridge Height */}
            <div className="space-y-1.5">
              <div className="flex justify-between text-xs">
                <span className="text-slate-300">Nose Bridge Height</span>
                <span className="text-slate-300">{offsetY} px</span>
              </div>
              <input
                type="range"
                min="-40"
                max="40"
                step="1"
                value={offsetY}
                onChange={(e) => setOffsetY(parseInt(e.target.value))}
                className="w-full accent-luxury-accent h-1.5 bg-luxury-dark rounded-lg cursor-pointer"
              />
            </div>

            {/* Horizontal Centering */}
            <div className="space-y-1.5">
              <div className="flex justify-between text-xs">
                <span className="text-slate-300">Horizontal Centering</span>
                <span className="text-slate-300">{offsetX} px</span>
              </div>
              <input
                type="range"
                min="-30"
                max="30"
                step="1"
                value={offsetX}
                onChange={(e) => setOffsetX(parseInt(e.target.value))}
                className="w-full accent-luxury-accent h-1.5 bg-luxury-dark rounded-lg cursor-pointer"
              />
            </div>

            {/* Pantoscopic Tilt */}
            <div className="space-y-1.5">
              <div className="flex justify-between text-xs">
                <span className="text-slate-300">Pantoscopic Tilt / Angle</span>
                <span className="text-slate-300">{rotationDeg}°</span>
              </div>
              <input
                type="range"
                min="-15"
                max="15"
                step="0.5"
                value={rotationDeg}
                onChange={(e) => setRotationDeg(parseFloat(e.target.value))}
                className="w-full accent-luxury-accent h-1.5 bg-luxury-dark rounded-lg cursor-pointer"
              />
            </div>
          </div>

          {/* Frame Specifications */}
          <div className="glass-panel rounded-2xl p-6 border border-luxury-border space-y-4">
            <h4 className="font-serif text-lg font-bold text-white">Frame Specifications</h4>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="bg-luxury-card p-3 rounded-xl border border-luxury-border">
                <span className="text-slate-400 block text-[10px]">Category</span>
                <span className="font-semibold text-white">{categoryLabel}</span>
              </div>
              <div className="bg-luxury-card p-3 rounded-xl border border-luxury-border">
                <span className="text-slate-400 block text-[10px]">Frame Shape</span>
                <span className="font-semibold text-white">{currentFrame.shape}</span>
              </div>
              <div className="bg-luxury-card p-3 rounded-xl border border-luxury-border">
                <span className="text-slate-400 block text-[10px]">Color Finish</span>
                <span className="font-semibold text-white">{currentFrame.color}</span>
              </div>
              <div className="bg-luxury-card p-3 rounded-xl border border-luxury-border">
                <span className="text-slate-400 block text-[10px]">Material / Fit</span>
                <span className="font-semibold text-white">{currentFrame.material} • {currentFrame.size}</span>
              </div>
            </div>

            <p className="text-xs text-slate-300 leading-relaxed font-light">
              {currentFrame.description}
            </p>

            {/* Actions */}
            <div className="pt-2 flex gap-3">
              <button
                onClick={handleToggleFav}
                className={`flex-1 flex items-center justify-center gap-2 rounded-xl py-3 text-xs font-semibold border transition-colors ${
                  isFavorited
                    ? "bg-red-500/20 border-red-500/40 text-red-400"
                    : "bg-luxury-card border-luxury-border text-slate-200 hover:text-white"
                }`}
              >
                <Heart className="h-4 w-4 fill-current" />
                {isFavorited ? "Saved to Favorites" : "Add to Wishlist"}
              </button>

              <Link
                href={`/compare?frame1=${currentFrame.id}`}
                className="flex-1 flex items-center justify-center gap-2 rounded-xl py-3 text-xs font-semibold border border-luxury-border bg-luxury-card text-slate-200 hover:text-white transition-colors"
              >
                <SlidersHorizontal className="h-4 w-4" />
                Compare Frame
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
