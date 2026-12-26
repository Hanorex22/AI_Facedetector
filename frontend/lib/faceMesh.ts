/**
 * Client-side MediaPipe Face Mesh wrapper for browser WASM.
 *
 * Loads local WASM/model assets from /mediapipe/face_mesh/ (bundled in public/)
 * for fast startup without CDN stalls, and extracts smoothed facial landmarks
 * including iris centers, eye corners, nose bridge, cheeks, and face boundaries.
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
  leftTemple?: FaceLandmarkPoint;
  rightTemple?: FaceLandmarkPoint;
  leftEar?: FaceLandmarkPoint;
  rightEar?: FaceLandmarkPoint;
  forehead?: FaceLandmarkPoint;
  chin?: FaceLandmarkPoint;
  faceCenter?: FaceLandmarkPoint;
}

export interface FaceDetectionResult {
  detected: boolean;
  confidence: number;
  anchors: FaceAnchors | null;
  /** Estimated yaw: positive = head turned right in viewer space (degrees) */
  yawDeg: number;
  /** Estimated pitch: positive = head tilted down (degrees) */
  pitchDeg: number;
  /** Head roll / tilt in radians */
  rollRad: number;
  /** Inter-pupillary distance in normalized units */
  ipdNorm: number;
  /** Outer eye-corner distance in normalized units */
  eyeSpanNorm?: number;
}

const IDX = {
  LEFT_EYE_OUTER:  33,
  LEFT_EYE_INNER:  133,
  LEFT_EYE_TOP:    159,
  LEFT_EYE_BOT:    145,
  RIGHT_EYE_INNER: 362,
  RIGHT_EYE_OUTER: 263,
  RIGHT_EYE_TOP:   386,
  RIGHT_EYE_BOT:   374,
  LEFT_IRIS:       468,
  RIGHT_IRIS:      473,
  NOSE_BRIDGE_TOP: 168,
  NOSE_BRIDGE_MID: 6,
  NOSE_TIP:        1,
  LEFT_CHEEK:      234,
  RIGHT_CHEEK:     454,
  LEFT_TEMPLE:     162,
  RIGHT_TEMPLE:    389,
  LEFT_EAR_TRAGUS: 127,
  RIGHT_EAR_TRAGUS: 356,
  FOREHEAD:        10,
  CHIN:            152,
} as const;

// ---------------------------------------------------------------------------
// Velocity-adaptive EMA smoother (eliminates jitter while tracking fast motion)
// ---------------------------------------------------------------------------
class AdaptiveEMAFilter {
  private state: Record<string, number> = {};

  smooth(key: string, val: number): number {
    if (!(key in this.state)) {
      this.state[key] = val;
      return val;
    }
    const delta = Math.abs(val - this.state[key]);
    // Fast head motion uses responsive alpha; still pose uses tight smoothing
    const alpha = delta > 0.025 ? 0.55 : delta > 0.008 ? 0.36 : 0.22;
    this.state[key] = alpha * val + (1 - alpha) * this.state[key];
    return this.state[key];
  }

  smoothPt(key: string, x: number, y: number, z: number = 0): FaceLandmarkPoint {
    return {
      x: this.smooth(`${key}_x`, x),
      y: this.smooth(`${key}_y`, y),
      z: this.smooth(`${key}_z`, z),
    };
  }

  reset() {
    this.state = {};
  }
}

type MPFaceMeshResult = {
  multiFaceLandmarks?: Array<Array<{ x: number; y: number; z: number }>>;
};

let _faceMesh: any = null;
let _initPromise: Promise<boolean> | null = null;
let _lastInitError: string | null = null;
const _ema = new AdaptiveEMAFilter();

export function getFaceMeshError(): string | null {
  return _lastInitError;
}

/**
 * Lazily initialise MediaPipe FaceMesh WASM from local public assets.
 * Concurrent callers await the same promise; failed inits can be retried.
 */
export async function initFaceMesh(timeoutMs: number = 15000): Promise<boolean> {
  if (_faceMesh) return true;
  if (_initPromise) return _initPromise;

  _lastInitError = null;
  _initPromise = (async () => {
    try {
      const mpFaceMesh = await import(
        /* webpackChunkName: "mediapipe-face_mesh" */
        "@mediapipe/face_mesh"
      );

      const FaceMeshCtor = mpFaceMesh.FaceMesh || (window as any).FaceMesh;
      if (!FaceMeshCtor) {
        throw new Error("MediaPipe FaceMesh constructor unavailable.");
      }

      const fm = new FaceMeshCtor({
        locateFile: (file: string) => `/mediapipe/face_mesh/${file}`,
      });

      fm.setOptions({
        maxNumFaces: 1,
        refineLandmarks: true,
        minDetectionConfidence: 0.5,
        minTrackingConfidence: 0.5,
      });

      let pendingResolve: ((r: MPFaceMeshResult) => void) | null = null;
      fm.onResults((results: MPFaceMeshResult) => {
        if (pendingResolve) {
          const r = pendingResolve;
          pendingResolve = null;
          r(results);
        }
      });

      (fm as any)._sendAsync = (input: HTMLVideoElement | HTMLImageElement | HTMLCanvasElement) =>
        new Promise<MPFaceMeshResult>((resolve, reject) => {
          const timer = setTimeout(() => {
            if (pendingResolve === resolve) {
              pendingResolve = null;
              reject(new Error("Landmark inference timeout"));
            }
          }, 3000);
          pendingResolve = (res: MPFaceMeshResult) => {
            clearTimeout(timer);
            resolve(res);
          };
          try {
            Promise.resolve(fm.send({ image: input })).catch((err: any) => {
              clearTimeout(timer);
              pendingResolve = null;
              reject(err);
            });
          } catch (err) {
            clearTimeout(timer);
            pendingResolve = null;
            reject(err);
          }
        });

      // Warm up / verify WASM load with timeout guard
      const warmupPromise = (async () => {
        if (typeof fm.initialize === "function") {
          await fm.initialize();
        }
      })();

      await Promise.race([
        warmupPromise,
        new Promise((_, rej) =>
          setTimeout(() => rej(new Error("Face landmark model initialization timed out.")), timeoutMs)
        ),
      ]);

      _faceMesh = fm;
      return true;
    } catch (err: any) {
      _lastInitError = err?.message || "MediaPipe FaceMesh initialization failed.";
      console.warn("[FaceMesh] Initialization error:", _lastInitError);
      _faceMesh = null;
      _initPromise = null;
      return false;
    }
  })();

  return _initPromise;
}

/**
 * Run landmark detection on a video, image, or canvas element.
 * When `mirrorX` is true (e.g., front selfie camera displayed mirrored),
 * returned coordinates match the horizontally mirrored viewer frame accurately.
 */
export async function detectLandmarks(
  source: HTMLVideoElement | HTMLImageElement | HTMLCanvasElement,
  smooth: boolean = true,
  mirrorX: boolean = false
): Promise<FaceDetectionResult> {
  const empty: FaceDetectionResult = {
    detected: false,
    confidence: 0,
    anchors: null,
    yawDeg: 0,
    pitchDeg: 0,
    rollRad: 0,
    ipdNorm: 0,
  };

  if (!_faceMesh) return empty;

  try {
    const results: MPFaceMeshResult = await (_faceMesh as any)._sendAsync(source);
    if (!results?.multiFaceLandmarks?.length) return empty;

    const lms = results.multiFaceLandmarks[0];
    if (!lms || lms.length < 468) return empty;

    const lm = (idx: number) => lms[idx] ?? { x: 0.5, y: 0.5, z: 0 };
    const mapX = (x: number) => (mirrorX ? 1 - x : x);

    const hasIris = lms.length >= 478;
    const rawLeftIris = lm(IDX.LEFT_IRIS);
    const rawRightIris = lm(IDX.RIGHT_IRIS);

    let rawLeX = hasIris
      ? rawLeftIris.x
      : (lm(IDX.LEFT_EYE_OUTER).x + lm(IDX.LEFT_EYE_INNER).x) / 2;
    let rawLeY = hasIris
      ? rawLeftIris.y
      : (lm(IDX.LEFT_EYE_TOP).y + lm(IDX.LEFT_EYE_BOT).y) / 2;
    let rawReX = hasIris
      ? rawRightIris.x
      : (lm(IDX.RIGHT_EYE_INNER).x + lm(IDX.RIGHT_EYE_OUTER).x) / 2;
    let rawReY = hasIris
      ? rawRightIris.y
      : (lm(IDX.RIGHT_EYE_TOP).y + lm(IDX.RIGHT_EYE_BOT).y) / 2;

    // In mirrored view, subject's right eye (higher raw X) moves to left side of canvas
    const leftEyeSrc = mirrorX
      ? {
          x: mapX(rawReX),
          y: rawReY,
          z: rawRightIris.z,
          innerX: mapX(lm(IDX.RIGHT_EYE_INNER).x),
          innerY: lm(IDX.RIGHT_EYE_INNER).y,
          outerX: mapX(lm(IDX.RIGHT_EYE_OUTER).x),
          outerY: lm(IDX.RIGHT_EYE_OUTER).y,
          cheekX: mapX(lm(IDX.RIGHT_CHEEK).x),
          cheekY: lm(IDX.RIGHT_CHEEK).y,
          templeX: mapX(lm(IDX.RIGHT_TEMPLE).x),
          templeY: lm(IDX.RIGHT_TEMPLE).y,
          earX: mapX(lm(IDX.RIGHT_EAR_TRAGUS).x),
          earY: lm(IDX.RIGHT_EAR_TRAGUS).y,
        }
      : {
          x: mapX(rawLeX),
          y: rawLeY,
          z: rawLeftIris.z,
          innerX: mapX(lm(IDX.LEFT_EYE_INNER).x),
          innerY: lm(IDX.LEFT_EYE_INNER).y,
          outerX: mapX(lm(IDX.LEFT_EYE_OUTER).x),
          outerY: lm(IDX.LEFT_EYE_OUTER).y,
          cheekX: mapX(lm(IDX.LEFT_CHEEK).x),
          cheekY: lm(IDX.LEFT_CHEEK).y,
          templeX: mapX(lm(IDX.LEFT_TEMPLE).x),
          templeY: lm(IDX.LEFT_TEMPLE).y,
          earX: mapX(lm(IDX.LEFT_EAR_TRAGUS).x),
          earY: lm(IDX.LEFT_EAR_TRAGUS).y,
        };

    const rightEyeSrc = mirrorX
      ? {
          x: mapX(rawLeX),
          y: rawLeY,
          z: rawLeftIris.z,
          innerX: mapX(lm(IDX.LEFT_EYE_INNER).x),
          innerY: lm(IDX.LEFT_EYE_INNER).y,
          outerX: mapX(lm(IDX.LEFT_EYE_OUTER).x),
          outerY: lm(IDX.LEFT_EYE_OUTER).y,
          cheekX: mapX(lm(IDX.LEFT_CHEEK).x),
          cheekY: lm(IDX.LEFT_CHEEK).y,
          templeX: mapX(lm(IDX.LEFT_TEMPLE).x),
          templeY: lm(IDX.LEFT_TEMPLE).y,
          earX: mapX(lm(IDX.LEFT_EAR_TRAGUS).x),
          earY: lm(IDX.LEFT_EAR_TRAGUS).y,
        }
      : {
          x: mapX(rawReX),
          y: rawReY,
          z: rawRightIris.z,
          innerX: mapX(lm(IDX.RIGHT_EYE_INNER).x),
          innerY: lm(IDX.RIGHT_EYE_INNER).y,
          outerX: mapX(lm(IDX.RIGHT_EYE_OUTER).x),
          outerY: lm(IDX.RIGHT_EYE_OUTER).y,
          cheekX: mapX(lm(IDX.RIGHT_CHEEK).x),
          cheekY: lm(IDX.RIGHT_CHEEK).y,
          templeX: mapX(lm(IDX.RIGHT_TEMPLE).x),
          templeY: lm(IDX.RIGHT_TEMPLE).y,
          earX: mapX(lm(IDX.RIGHT_EAR_TRAGUS).x),
          earY: lm(IDX.RIGHT_EAR_TRAGUS).y,
        };

    const nbTopRaw = lm(IDX.NOSE_BRIDGE_TOP);
    const nbMidRaw = lm(IDX.NOSE_BRIDGE_MID);
    const noseTipRaw = lm(IDX.NOSE_TIP);
    const foreheadRaw = lm(IDX.FOREHEAD);
    const chinRaw = lm(IDX.CHIN);

    const smoothOrRaw = (key: string, x: number, y: number, z: number = 0): FaceLandmarkPoint =>
      smooth ? _ema.smoothPt(key, x, y, z) : { x, y, z };

    const leftEyeCenter = smoothOrRaw("le", leftEyeSrc.x, leftEyeSrc.y, leftEyeSrc.z);
    const rightEyeCenter = smoothOrRaw("re", rightEyeSrc.x, rightEyeSrc.y, rightEyeSrc.z);
    const leftEyeInner = smoothOrRaw("lei", leftEyeSrc.innerX, leftEyeSrc.innerY);
    const leftEyeOuter = smoothOrRaw("leo", leftEyeSrc.outerX, leftEyeSrc.outerY);
    const rightEyeInner = smoothOrRaw("rei", rightEyeSrc.innerX, rightEyeSrc.innerY);
    const rightEyeOuter = smoothOrRaw("reo", rightEyeSrc.outerX, rightEyeSrc.outerY);
    const noseBridgeTop = smoothOrRaw("nbt", mapX(nbTopRaw.x), nbTopRaw.y, nbTopRaw.z);
    const noseBridgeMid = smoothOrRaw("nbm", mapX(nbMidRaw.x), nbMidRaw.y, nbMidRaw.z);
    const noseTip = smoothOrRaw("nt", mapX(noseTipRaw.x), noseTipRaw.y, noseTipRaw.z);
    const leftCheek = smoothOrRaw("lc", leftEyeSrc.cheekX, leftEyeSrc.cheekY);
    const rightCheek = smoothOrRaw("rc", rightEyeSrc.cheekX, rightEyeSrc.cheekY);
    const leftTemple = smoothOrRaw("lt", leftEyeSrc.templeX, leftEyeSrc.templeY);
    const rightTemple = smoothOrRaw("rt", rightEyeSrc.templeX, rightEyeSrc.templeY);
    const leftEar = smoothOrRaw("lear", leftEyeSrc.earX, leftEyeSrc.earY);
    const rightEar = smoothOrRaw("rear", rightEyeSrc.earX, rightEyeSrc.earY);
    const forehead = smoothOrRaw("fh", mapX(foreheadRaw.x), foreheadRaw.y);
    const chin = smoothOrRaw("ch", mapX(chinRaw.x), chinRaw.y);

    const ipdNorm = Math.hypot(
      rightEyeCenter.x - leftEyeCenter.x,
      rightEyeCenter.y - leftEyeCenter.y
    );
    const eyeSpanNorm = Math.hypot(
      rightEyeOuter.x - leftEyeOuter.x,
      rightEyeOuter.y - leftEyeOuter.y
    );
    const rollRad = Math.atan2(
      rightEyeCenter.y - leftEyeCenter.y,
      rightEyeCenter.x - leftEyeCenter.x
    );

    const faceW = rightCheek.x - leftCheek.x;
    const eyeCX = (leftEyeCenter.x + rightEyeCenter.x) / 2;
    const leftH = eyeCX - leftCheek.x;
    const rightH = rightCheek.x - eyeCX;
    const yawDeg =
      faceW > 0.02
        ? Math.max(-35, Math.min(35, ((rightH - leftH) / faceW) * 65))
        : 0;

    const eyeCY = (leftEyeCenter.y + rightEyeCenter.y) / 2;
    const faceH = chin.y - forehead.y;
    const pitchDeg =
      faceH > 0.05
        ? Math.max(-25, Math.min(25, ((noseTip.y - eyeCY) / faceH - 0.3) * 40))
        : 0;

    const anchors: FaceAnchors = {
      leftEyeCenter,
      rightEyeCenter,
      leftEyeInner,
      rightEyeInner,
      leftEyeOuter,
      rightEyeOuter,
      noseBridgeTop,
      noseBridgeMid,
      noseTip,
      leftCheek,
      rightCheek,
      leftTemple,
      rightTemple,
      leftEar,
      rightEar,
      forehead,
      chin,
      faceCenter: {
        x: (leftCheek.x + rightCheek.x) / 2,
        y: (forehead.y + chin.y) / 2,
        z: 0,
      },
    };

    return {
      detected: true,
      confidence: 0.95,
      anchors,
      yawDeg,
      pitchDeg,
      rollRad,
      ipdNorm,
      eyeSpanNorm,
    };
  } catch (err) {
    console.warn("[FaceMesh] Detection error:", err);
    return empty;
  }
}

export function resetSmoother() {
  _ema.reset();
}

export function isFaceMeshReady(): boolean {
  return !!_faceMesh;
}
