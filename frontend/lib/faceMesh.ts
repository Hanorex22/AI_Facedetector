/**
 * Client-side MediaPipe Face Mesh wrapper for browser WASM.
 *
 * Provides real-time facial landmark detection at 30 FPS for the
 * virtual try-on live camera mode. Runs entirely in the browser
 * without any backend round-trip.
 *
 * Key landmark indices used (MediaPipe 468/478 refine_landmarks):
 *   468 = left iris center   (requires refine_landmarks)
 *   473 = right iris center
 *   33  = left eye outer corner
 *   133 = left eye inner corner
 *   362 = right eye inner corner
 *   263 = right eye outer corner
 *   168 = nose bridge top
 *   6   = nose bridge mid
 *   1   = nose tip
 *   234 = left cheek
 *   454 = right cheek
 */

export interface FaceLandmarkPoint {
  x: number; // normalized 0–1
  y: number; // normalized 0–1
  z: number; // depth
}

export interface FaceAnchors {
  leftEyeCenter: FaceLandmarkPoint;
  rightEyeCenter: FaceLandmarkPoint;
  leftEyeInner: FaceLandmarkPoint;
  rightEyeInner: FaceLandmarkPoint;
  leftEyeOuter: FaceLandmarkPoint;
  rightEyeOuter: FaceLandmarkPoint;
  noseBridgeTop: FaceLandmarkPoint;
  noseBridgeMid: FaceLandmarkPoint;
  noseTip: FaceLandmarkPoint;
  leftCheek: FaceLandmarkPoint;
  rightCheek: FaceLandmarkPoint;
}

export interface FaceDetectionResult {
  detected: boolean;
  confidence: number;
  anchors: FaceAnchors | null;
  /** Estimated yaw: positive = head turned right (degrees) */
  yawDeg: number;
  /** Estimated pitch: positive = head tilted down (degrees) */
  pitchDeg: number;
  /** Head roll / tilt in radians */
  rollRad: number;
  /** Inter-pupillary distance in normalized units */
  ipdNorm: number;
}

// ---------------------------------------------------------------------------
// Key landmark indices
// ---------------------------------------------------------------------------
const IDX = {
  LEFT_EYE_OUTER:  33,
  LEFT_EYE_INNER:  133,
  LEFT_EYE_TOP:    159,
  LEFT_EYE_BOT:    145,
  RIGHT_EYE_INNER: 362,
  RIGHT_EYE_OUTER: 263,
  RIGHT_EYE_TOP:   386,
  RIGHT_EYE_BOT:   374,
  LEFT_IRIS:       468, // only with refine_landmarks
  RIGHT_IRIS:      473,
  NOSE_BRIDGE_TOP: 168,
  NOSE_BRIDGE_MID: 6,
  NOSE_TIP:        1,
  LEFT_CHEEK:      234,
  RIGHT_CHEEK:     454,
  FOREHEAD:        10,
  CHIN:            152,
} as const;

// ---------------------------------------------------------------------------
// Exponential Moving Average smoother (in-browser)
// ---------------------------------------------------------------------------
class EMAFilter {
  private state: Record<string, number> = {};
  constructor(private alpha: number = 0.28) {}

  smooth(key: string, val: number): number {
    if (!(key in this.state)) { this.state[key] = val; return val; }
    this.state[key] = this.alpha * val + (1 - this.alpha) * this.state[key];
    return this.state[key];
  }

  smoothPt(key: string, x: number, y: number): [number, number] {
    return [this.smooth(`${key}_x`, x), this.smooth(`${key}_y`, y)];
  }

  reset() { this.state = {}; }
}

// ---------------------------------------------------------------------------
// Face Mesh Manager (singleton)
// ---------------------------------------------------------------------------
type MPFaceMeshResult = { multiFaceLandmarks?: Array<Array<{ x: number; y: number; z: number }>> };

let _faceMesh: any = null;
let _isInitializing = false;
let _initPromise: Promise<void> | null = null;
const _ema = new EMAFilter(0.28);

/**
 * Lazily initialise MediaPipe FaceMesh WASM.
 * Safe to call multiple times — returns the same promise.
 */
export async function initFaceMesh(): Promise<boolean> {
  if (_faceMesh) return true;
  if (_initPromise) { await _initPromise; return !!_faceMesh; }

  _initPromise = (async () => {
    try {
      // Dynamic import — only loads WASM when actually needed
      const mpFaceMesh = await import(
        /* webpackChunkName: "mediapipe-face-mesh" */
        "@mediapipe/face_mesh"
      );

      const fm = new mpFaceMesh.FaceMesh({
        locateFile: (file: string) =>
          `https://cdn.jsdelivr.net/npm/@mediapipe/face_mesh/${file}`,
      });

      fm.setOptions({
        maxNumFaces: 1,
        refineLandmarks: true,      // enables iris centers at idx 468/473
        minDetectionConfidence: 0.5,
        minTrackingConfidence: 0.5,
      });

      // Wrap callback-style API into a promise queue
      let _resolve: ((r: MPFaceMeshResult) => void) | null = null;
      fm.onResults((results: MPFaceMeshResult) => {
        if (_resolve) { _resolve(results); _resolve = null; }
      });

      // Attach the promise-based send method
      (fm as any)._sendAsync = (input: HTMLVideoElement | HTMLImageElement) =>
        new Promise<MPFaceMeshResult>((res) => { _resolve = res; fm.send({ image: input }); });

      _faceMesh = fm;
    } catch (err) {
      console.warn("[FaceMesh] MediaPipe init failed — falling back to heuristic mode:", err);
      _faceMesh = null;
    }
  })();

  await _initPromise;
  return !!_faceMesh;
}

/**
 * Run landmark detection on a video element (live camera frame).
 * Returns a FaceDetectionResult with smoothed landmark positions.
 */
export async function detectLandmarks(
  source: HTMLVideoElement | HTMLImageElement,
  smooth: boolean = true
): Promise<FaceDetectionResult> {
  const empty: FaceDetectionResult = {
    detected: false, confidence: 0, anchors: null,
    yawDeg: 0, pitchDeg: 0, rollRad: 0, ipdNorm: 0,
  };

  if (!_faceMesh) return empty;

  try {
    const results: MPFaceMeshResult = await (_faceMesh as any)._sendAsync(source);
    if (!results?.multiFaceLandmarks?.length) return empty;

    const lms = results.multiFaceLandmarks[0];
    if (!lms || lms.length < 468) return empty;

    const lm = (idx: number) => lms[idx] ?? { x: 0.5, y: 0.5, z: 0 };

    // Eye centers: use iris if available (idx ≥ 468), else compute from corners
    const hasIris = lms.length >= 478;
    let leX = hasIris ? lm(IDX.LEFT_IRIS).x  : (lm(IDX.LEFT_EYE_OUTER).x  + lm(IDX.LEFT_EYE_INNER).x)  / 2;
    let leY = hasIris ? lm(IDX.LEFT_IRIS).y  : (lm(IDX.LEFT_EYE_TOP).y    + lm(IDX.LEFT_EYE_BOT).y)    / 2;
    let reX = hasIris ? lm(IDX.RIGHT_IRIS).x : (lm(IDX.RIGHT_EYE_INNER).x + lm(IDX.RIGHT_EYE_OUTER).x) / 2;
    let reY = hasIris ? lm(IDX.RIGHT_IRIS).y : (lm(IDX.RIGHT_EYE_TOP).y   + lm(IDX.RIGHT_EYE_BOT).y)   / 2;

    if (smooth) {
      [leX, leY] = _ema.smoothPt("le", leX, leY);
      [reX, reY] = _ema.smoothPt("re", reX, reY);
    }

    // IPD
    const ipdNorm = Math.sqrt((reX - leX) ** 2 + (reY - leY) ** 2);

    // Roll
    const rollRad = Math.atan2(reY - leY, reX - leX);

    // Yaw from cheek asymmetry
    const lcX = lm(IDX.LEFT_CHEEK).x;
    const rcX = lm(IDX.RIGHT_CHEEK).x;
    const faceW = rcX - lcX;
    const eyeCX = (leX + reX) / 2;
    const leftH = eyeCX - lcX;
    const rightH = rcX - eyeCX;
    const yawDeg = faceW > 0 ? Math.max(-35, Math.min(35, ((rightH - leftH) / faceW) * 60)) : 0;

    // Pitch from nose tip vs eye midpoint
    const eyeCY = (leY + reY) / 2;
    const ntY = lm(IDX.NOSE_TIP).y;
    const faceH = lm(IDX.CHIN).y - lm(IDX.FOREHEAD).y;
    const pitchDeg = faceH > 0 ? Math.max(-25, Math.min(25, ((ntY - eyeCY) / faceH - 0.3) * 40)) : 0;

    const anchors: FaceAnchors = {
      leftEyeCenter:  { x: leX,                     y: leY,                     z: lm(IDX.LEFT_IRIS).z },
      rightEyeCenter: { x: reX,                     y: reY,                     z: lm(IDX.RIGHT_IRIS).z },
      leftEyeInner:   { x: lm(IDX.LEFT_EYE_INNER).x,  y: lm(IDX.LEFT_EYE_INNER).y,  z: 0 },
      rightEyeInner:  { x: lm(IDX.RIGHT_EYE_INNER).x, y: lm(IDX.RIGHT_EYE_INNER).y, z: 0 },
      leftEyeOuter:   { x: lm(IDX.LEFT_EYE_OUTER).x,  y: lm(IDX.LEFT_EYE_OUTER).y,  z: 0 },
      rightEyeOuter:  { x: lm(IDX.RIGHT_EYE_OUTER).x, y: lm(IDX.RIGHT_EYE_OUTER).y, z: 0 },
      noseBridgeTop:  { x: lm(IDX.NOSE_BRIDGE_TOP).x,  y: lm(IDX.NOSE_BRIDGE_TOP).y,  z: 0 },
      noseBridgeMid:  { x: lm(IDX.NOSE_BRIDGE_MID).x,  y: lm(IDX.NOSE_BRIDGE_MID).y,  z: 0 },
      noseTip:        { x: lm(IDX.NOSE_TIP).x,          y: lm(IDX.NOSE_TIP).y,          z: 0 },
      leftCheek:      { x: lcX,                     y: lm(IDX.LEFT_CHEEK).y,  z: 0 },
      rightCheek:     { x: rcX,                     y: lm(IDX.RIGHT_CHEEK).y, z: 0 },
    };

    return { detected: true, confidence: 0.95, anchors, yawDeg, pitchDeg, rollRad, ipdNorm };

  } catch (err) {
    console.warn("[FaceMesh] Detection error:", err);
    return empty;
  }
}

/** Reset the EMA smoother (call when switching frames or restarting camera). */
export function resetSmoother() {
  _ema.reset();
}

/** True if MediaPipe has been loaded successfully. */
export function isFaceMeshReady(): boolean {
  return !!_faceMesh;
}
