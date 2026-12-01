"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  Glasses,
  Camera,
  RotateCcw,
  Sliders,
  ChevronLeft,
  ChevronRight,
  Download,
  Share2,
  Heart,
  Eye,
  SlidersHorizontal,
  ArrowLeft,
  Check,
  Cpu,
  AlertCircle,
  RefreshCw,
} from "lucide-react";
import { getFrame, getFrames, saveTryOnSnapshot, toggleFavorite, getFrameAssetUrl } from "@/lib/api";
import { useSession } from "@/hooks/useSession";
import { Frame } from "@/types";
import {
  initFaceMesh,
  detectLandmarks,
  resetSmoother,
  isFaceMeshReady,
  type FaceAnchors,
  type FaceDetectionResult,
} from "@/lib/faceMesh";

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------
const FRAME_ASSET_CACHE: Record<string, HTMLImageElement> = {};
const FRAME_ASPECT = 220 / 600; // PNG asset native aspect ratio
const FRAME_WIDTH_IPD_RATIO = 2.15; // optical standard: frame ≈ 2.15× IPD

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/** Load a frame PNG asset into an HTMLImageElement and cache it. */
function loadFrameImage(frameId: string): Promise<HTMLImageElement> {
  if (FRAME_ASSET_CACHE[frameId]) return Promise.resolve(FRAME_ASSET_CACHE[frameId]);
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.src = getFrameAssetUrl(frameId);
    img.onload = () => { FRAME_ASSET_CACHE[frameId] = img; resolve(img); };
    img.onerror = reject;
  });
}

/** Compute overlay geometry from face landmarks. */
function computeOverlay(
  cw: number, ch: number,
  anchors: FaceAnchors | null,
  scale: number, offsetX: number, offsetY: number, rotationDeg: number,
  yawDeg: number,
) {
  let eyeCX = cw * 0.5;
  let eyeCY = ch * 0.42;
  let frameW = cw * 0.56;
  let rollRad = 0;

  if (anchors) {
    const lx = anchors.leftEyeCenter.x  * cw;
    const ly = anchors.leftEyeCenter.y  * ch;
    const rx = anchors.rightEyeCenter.x * cw;
    const ry = anchors.rightEyeCenter.y * ch;

    eyeCX = (lx + rx) / 2;
    eyeCY = (ly + ry) / 2;

    // Blend with nose bridge for accurate vertical position
    const nb = anchors.noseBridgeTop || anchors.noseBridgeMid;
    if (nb) eyeCY = eyeCY * 0.6 + nb.y * ch * 0.4;

    const ipd = Math.sqrt((rx - lx) ** 2 + (ry - ly) ** 2);
    frameW = ipd * FRAME_WIDTH_IPD_RATIO;
    rollRad = Math.atan2(ry - ly, rx - lx);
  }

  const finalW = frameW * scale;
  const finalH = finalW * FRAME_ASPECT;
  const finalX = eyeCX + offsetX;
  const finalY = eyeCY + offsetY;
  const finalAngle = rollRad + (rotationDeg * Math.PI) / 180;

  return { finalX, finalY, finalW, finalH, finalAngle, yawDeg };
}

/** Draw the real PNG spectacle frame with yaw perspective and lens tint. */
function drawSpectacleOverlay(
  ctx: CanvasRenderingContext2D,
  frameImg: HTMLImageElement,
  cw: number, ch: number,
  anchors: FaceAnchors | null,
  scale: number, offsetX: number, offsetY: number, rotationDeg: number,
  yawDeg: number,
): void {
  if (!frameImg || !frameImg.complete || !frameImg.naturalWidth) return;

  const { finalX, finalY, finalW, finalH, finalAngle } =
    computeOverlay(cw, ch, anchors, scale, offsetX, offsetY, rotationDeg, yawDeg);

  ctx.save();
  ctx.translate(finalX, finalY);
  ctx.rotate(finalAngle);

  // 3D yaw perspective: compress one side using transform
  if (Math.abs(yawDeg) > 3) {
    const compress = Math.min(0.45, Math.abs(yawDeg) / 90 * 0.5);
    if (yawDeg > 0) {
      // head turned right: squish right side
      ctx.transform(1 - compress * 0.7, 0, compress * 0.15, 1, 0, 0);
    } else {
      // head turned left: squish left side
      ctx.transform(1 - compress * 0.7, 0, -compress * 0.15, 1, 0, 0);
    }
  }

  // Drop shadow beneath frame
  ctx.shadowColor = "rgba(0, 0, 0, 0.40)";
  ctx.shadowBlur = 14;
  ctx.shadowOffsetY = 5;

  // Draw real PNG frame (transparent background preserved)
  ctx.drawImage(frameImg, -finalW / 2, -finalH / 2, finalW, finalH);

  // Remove shadow for lens tint layer
  ctx.shadowColor = "transparent";
  ctx.shadowBlur = 0;
  ctx.shadowOffsetY = 0;

  // Subtle anti-glare lens tint (optical glass simulation)
  ctx.globalAlpha = 0.04;
  ctx.fillStyle = "#ffffff";
  // Left lens region
  ctx.beginPath();
  ctx.ellipse(-finalW * 0.25, 0, finalW * 0.22, finalH * 0.45, 0, 0, Math.PI * 2);
  ctx.fill();
  // Right lens region
  ctx.beginPath();
  ctx.ellipse(finalW * 0.25, 0, finalW * 0.22, finalH * 0.45, 0, 0, Math.PI * 2);
  ctx.fill();

  // Specular glint (tiny bright highlight on upper-left of each lens)
  ctx.globalAlpha = 0.18;
  ctx.fillStyle = "#ffffff";
  ctx.beginPath();
  ctx.ellipse(-finalW * 0.31, -finalH * 0.12, finalW * 0.06, finalH * 0.04, -0.4, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.ellipse(finalW * 0.19, -finalH * 0.12, finalW * 0.06, finalH * 0.04, -0.4, 0, Math.PI * 2);
  ctx.fill();

  ctx.globalAlpha = 1.0;
  ctx.restore();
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
  const [allFrames, setAllFrames]       = useState<Frame[]>([]);
  const [frameIndex, setFrameIndex]     = useState(0);
  const [loading, setLoading]           = useState(true);
  const [isCameraMode, setIsCameraMode] = useState(false);
  const [capturedSnapshot, setCapturedSnapshot] = useState<string | null>(null);
  const [isSaved, setIsSaved]           = useState(false);
  const [isFavorited, setIsFavorited]   = useState(false);

  // Manual optical fine-tuning controls (existing — unchanged)
  const [scale, setScale]               = useState(1.0);
  const [offsetY, setOffsetY]           = useState(0);
  const [offsetX, setOffsetX]           = useState(0);
  const [rotationDeg, setRotationDeg]   = useState(0);

  // MediaPipe live tracking state
  const [mpReady, setMpReady]           = useState(false);
  const [faceDetected, setFaceDetected] = useState(false);
  const [mpStatus, setMpStatus]         = useState<"idle"|"loading"|"ready"|"error">("idle");
  const [facingMode, setFacingMode]     = useState<"user" | "environment">("user");

  // Live detection result ref (avoid re-renders in animation loop)
  const detectionRef = useRef<FaceDetectionResult | null>(null);
  const frameImgRef  = useRef<HTMLImageElement | null>(null);
  const canvasRef    = useRef<HTMLCanvasElement | null>(null);
  const videoRef     = useRef<HTMLVideoElement | null>(null);
  const streamRef    = useRef<MediaStream | null>(null);
  const animIdRef    = useRef<number>(0);
  const detectingRef = useRef(false);
  const touchStartRef = useRef<{ x: number; y: number; dist?: number; time: number } | null>(null);

  // -------------------------------------------------------------------------
  // 1. Load catalog frames
  // -------------------------------------------------------------------------
  useEffect(() => {
    async function loadCatalog() {
      try {
        setLoading(true);
        const data = await getFrames({ limit: 50 });
        setAllFrames(data.items);
        const target = data.items.find((f) => f.id === initialFrameId) || data.items[0];
        if (target) {
          setCurrentFrame(target);
          const idx = data.items.findIndex((f) => f.id === target.id);
          if (idx !== -1) setFrameIndex(idx);
        }
      } catch (err) {
        console.error("Failed to load try-on frame:", err);
      } finally {
        setLoading(false);
      }
    }
    loadCatalog();
  }, [initialFrameId]);

  // -------------------------------------------------------------------------
  // 2. Load real PNG frame asset whenever frame changes
  // -------------------------------------------------------------------------
  useEffect(() => {
    if (!currentFrame) return;
    frameImgRef.current = null; // clear while loading
    loadFrameImage(currentFrame.id)
      .then((img) => { frameImgRef.current = img; renderCanvas(); })
      .catch((e) => console.error("Frame asset load error:", e));
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentFrame]);

  // -------------------------------------------------------------------------
  // 3. Re-render on slider adjustments
  // -------------------------------------------------------------------------
  useEffect(() => {
    if (!isCameraMode) renderCanvas();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scale, offsetX, offsetY, rotationDeg, isCameraMode]);

  // -------------------------------------------------------------------------
  // 4. Canvas render function
  // -------------------------------------------------------------------------
  const renderCanvas = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const cw = canvas.width;
    const ch = canvas.height;

    ctx.clearRect(0, 0, cw, ch);

    // Determine background
    if (isCameraMode && videoRef.current && videoRef.current.readyState >= 2) {
      // Mirror the camera feed
      ctx.save();
      ctx.translate(cw, 0);
      ctx.scale(-1, 1);
      ctx.drawImage(videoRef.current, 0, 0, cw, ch);
      ctx.restore();
    } else if (lastPhotoUrl) {
      const bgImg = new Image();
      bgImg.src = lastPhotoUrl;
      if (bgImg.complete && bgImg.naturalWidth) {
        ctx.drawImage(bgImg, 0, 0, cw, ch);
      } else {
        bgImg.onload = () => {
          ctx.drawImage(bgImg, 0, 0, cw, ch);
          overlayFrame(ctx, cw, ch);
        };
        return;
      }
    } else {
      // Mannequin silhouette placeholder
      ctx.fillStyle = "#111827";
      ctx.fillRect(0, 0, cw, ch);
      ctx.fillStyle = "#e5e7eb";
      ctx.beginPath();
      ctx.ellipse(cw / 2, ch * 0.46, cw * 0.27, ch * 0.35, 0, 0, Math.PI * 2);
      ctx.fill();
    }

    overlayFrame(ctx, cw, ch);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isCameraMode, lastPhotoUrl, scale, offsetX, offsetY, rotationDeg, activeProfile]);

  /** Draw spectacle overlay using landmarks from activeProfile or live detection */
  const overlayFrame = (ctx: CanvasRenderingContext2D, cw: number, ch: number) => {
    if (!frameImgRef.current) return;

    // Live camera mode: use real-time MediaPipe detection
    const liveAnchors   = isCameraMode ? (detectionRef.current?.anchors ?? null) : null;
    const liveYaw       = isCameraMode ? (detectionRef.current?.yawDeg  ?? 0)    : 0;
    const liveDetected  = isCameraMode ? (detectionRef.current?.detected ?? false) : true;

    // Static photo mode: use stored profile landmarks
    const staticAnchors = !isCameraMode
      ? ((activeProfile?.facialLandmarks as any)?.anchors as FaceAnchors | null ?? null)
      : null;

    const anchors = liveAnchors ?? staticAnchors;
    const yawDeg  = liveYaw;

    // Confidence gate: if in camera mode and face not detected, show hint
    if (isCameraMode && !liveDetected && mpReady) {
      ctx.save();
      ctx.fillStyle = "rgba(0,0,0,0.55)";
      ctx.fillRect(0, ch * 0.82, cw, ch * 0.18);
      ctx.fillStyle = "#fbbf24";
      ctx.font = "bold 13px Inter, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("👁  Move closer — face not detected", cw / 2, ch * 0.92);
      ctx.restore();
    }

    drawSpectacleOverlay(
      ctx, frameImgRef.current, cw, ch,
      anchors, scale, offsetX, offsetY, rotationDeg, yawDeg,
    );
  };

  // -------------------------------------------------------------------------
  // 5. Live camera animation loop with MediaPipe detection
  // -------------------------------------------------------------------------
  useEffect(() => {
    if (!isCameraMode) return;

    const detect = async () => {
      const video = videoRef.current;
      if (video && video.readyState >= 2 && !detectingRef.current && mpReady) {
        detectingRef.current = true;
        try {
          const result = await detectLandmarks(video, true);
          detectionRef.current = result;
          setFaceDetected(result.detected);
        } catch (_) {}
        detectingRef.current = false;
      }
    };

    let frameCount = 0;
    const loop = () => {
      renderCanvas();
      // Run MediaPipe every 2nd frame (keeps ~30 FPS render, ~15 FPS detection)
      frameCount++;
      if (frameCount % 2 === 0) detect();
      animIdRef.current = requestAnimationFrame(loop);
    };
    animIdRef.current = requestAnimationFrame(loop);

    return () => {
      cancelAnimationFrame(animIdRef.current);
      detectionRef.current = null;
    };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isCameraMode, mpReady, scale, offsetX, offsetY, rotationDeg]);

  // -------------------------------------------------------------------------
  // -------------------------------------------------------------------------
  // 6. Camera start / stop & flip
  // -------------------------------------------------------------------------
  const startCameraMode = async (targetFacing: "user" | "environment" = facingMode) => {
    try {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: targetFacing, width: 1280, height: 720 },
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      resetSmoother();
      setIsCameraMode(true);

      // Lazy-init MediaPipe after camera is ready
      if (!isFaceMeshReady()) {
        setMpStatus("loading");
        const ok = await initFaceMesh();
        setMpStatus(ok ? "ready" : "error");
        setMpReady(ok);
      } else {
        setMpStatus("ready");
        setMpReady(true);
      }
    } catch (err) {
      alert("Unable to access camera for live try-on. Check device permissions.");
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
    setIsCameraMode(false);
    setFaceDetected(false);
    setTimeout(() => renderCanvas(), 100);
  };

  // -------------------------------------------------------------------------
  // Touch Gestures for Mobile (Pan to move, Pinch to scale, Double-tap reset)
  // -------------------------------------------------------------------------
  const handleTouchStart = (e: React.TouchEvent<HTMLCanvasElement>) => {
    const now = Date.now();
    if (e.touches.length === 1) {
      // Double tap detector (< 300ms)
      if (touchStartRef.current && now - touchStartRef.current.time < 300) {
        setScale(1.0);
        setOffsetX(0);
        setOffsetY(0);
        setRotationDeg(0);
        touchStartRef.current = null;
        return;
      }
      touchStartRef.current = {
        x: e.touches[0].clientX,
        y: e.touches[0].clientY,
        time: now,
      };
    } else if (e.touches.length === 2) {
      const dx = e.touches[0].clientX - e.touches[1].clientX;
      const dy = e.touches[0].clientY - e.touches[1].clientY;
      const dist = Math.sqrt(dx * dx + dy * dy);
      touchStartRef.current = {
        x: (e.touches[0].clientX + e.touches[1].clientX) / 2,
        y: (e.touches[0].clientY + e.touches[1].clientY) / 2,
        dist,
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
      const dist = Math.sqrt(dx * dx + dy * dy);
      const ratio = dist / touchStartRef.current.dist;
      setScale((prev) => Math.max(0.65, Math.min(1.8, prev * (1 + (ratio - 1) * 0.5))));
      touchStartRef.current.dist = dist;
    }
  };

  const handleTouchEnd = () => {
    if (touchStartRef.current) {
      touchStartRef.current = null;
    }
  };

  // -------------------------------------------------------------------------
  // 7. Frame switching
  // -------------------------------------------------------------------------
  const switchFrame = (direction: "prev" | "next") => {
    if (!allFrames.length) return;
    let newIdx = direction === "next" ? frameIndex + 1 : frameIndex - 1;
    if (newIdx < 0) newIdx = allFrames.length - 1;
    if (newIdx >= allFrames.length) newIdx = 0;
    setFrameIndex(newIdx);
    setCurrentFrame(allFrames[newIdx]);
    setIsSaved(false);
  };

  // -------------------------------------------------------------------------
  // 8. Capture / Download
  // -------------------------------------------------------------------------
  const captureTryOnSnapshot = async () => {
    const canvas = canvasRef.current;
    if (!canvas || !currentFrame) return;
    const dataUrl = canvas.toDataURL("image/png");
    setCapturedSnapshot(dataUrl);
    // Offline caching in localStorage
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

    try {
      await saveTryOnSnapshot(sessionId, currentFrame.id, dataUrl, { scale, offsetY, rotation: rotationDeg });
      setIsSaved(true);
    } catch (_) {}
  };

  const downloadSnapshot = () => {
    if (!canvasRef.current) return;
    const link = document.createElement("a");
    link.download = `tryon_${currentFrame?.name.toLowerCase().replace(/\s+/g, "_") || "frame"}.png`;
    link.href = canvasRef.current.toDataURL("image/png");
    link.click();
  };

  const handleToggleFav = async () => {
    if (!currentFrame) return;
    const res = await toggleFavorite(sessionId, currentFrame.id);
    setIsFavorited(res.isFavorite);
  };

  // -------------------------------------------------------------------------
  // Loading state
  // -------------------------------------------------------------------------
  if (loading || !currentFrame) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center p-6 space-y-4">
        <div className="h-14 w-14 rounded-full border-4 border-luxury-accent/20 border-t-luxury-accent animate-spin" />
        <p className="font-serif text-lg text-white">Initializing Virtual Try-On Canvas...</p>
      </div>
    );
  }

  // -------------------------------------------------------------------------
  // Render
  // -------------------------------------------------------------------------
  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8 space-y-8">
      {/* Top Bar Navigation */}
      <div className="flex items-center justify-between">
        <button
          onClick={() => router.back()}
          className="flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Results
        </button>

        <div className="flex items-center gap-3">
          {/* MediaPipe status badge */}
          {isCameraMode && (
            <div className={`flex items-center gap-1.5 rounded-full px-3 py-1 text-[10px] font-semibold border ${
              mpStatus === "ready"
                ? "bg-emerald-950/40 border-emerald-500/40 text-emerald-300"
                : mpStatus === "loading"
                ? "bg-amber-950/40 border-amber-500/40 text-amber-300"
                : "bg-red-950/40 border-red-500/40 text-red-300"
            }`}>
              <Cpu className="h-3 w-3" />
              {mpStatus === "ready" ? "AI Tracking Active" : mpStatus === "loading" ? "Loading AI…" : "Heuristic Mode"}
            </div>
          )}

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

      {/* Main Try-On Interactive Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left / Center: Canvas Viewer */}
        <div className="lg:col-span-8 flex flex-col items-center">
          <div className="relative w-full max-w-2xl aspect-[4/3] rounded-3xl overflow-hidden glass-panel-gold border border-luxury-border shadow-2xl bg-luxury-dark touch-none">
            {/* Hidden video stream element for camera mode */}
            <video ref={videoRef} playsInline muted className="hidden" />

            {/* High-Resolution Virtual Try-On Canvas with Touch Gestures */}
            <canvas
              ref={canvasRef}
              width={800}
              height={600}
              onTouchStart={handleTouchStart}
              onTouchMove={handleTouchMove}
              onTouchEnd={handleTouchEnd}
              className="w-full h-full object-cover cursor-grab active:cursor-grabbing"
            />

            {/* Previous Frame Overlay Arrow */}
            <button
              onClick={() => switchFrame("prev")}
              className="absolute left-4 top-1/2 -translate-y-1/2 p-3 rounded-full bg-luxury-dark/70 border border-luxury-border/60 text-white hover:bg-luxury-card hover:border-luxury-accent transition-all shadow-lg backdrop-blur-sm"
              title="Previous Frame"
            >
              <ChevronLeft className="h-6 w-6" />
            </button>

            {/* Next Frame Overlay Arrow */}
            <button
              onClick={() => switchFrame("next")}
              className="absolute right-4 top-1/2 -translate-y-1/2 p-3 rounded-full bg-luxury-dark/70 border border-luxury-border/60 text-white hover:bg-luxury-card hover:border-luxury-accent transition-all shadow-lg backdrop-blur-sm"
              title="Next Frame"
            >
              <ChevronRight className="h-6 w-6" />
            </button>

            {/* Frame Badge Overlay */}
            <div className="absolute bottom-4 left-4 right-4 flex items-center justify-between bg-luxury-dark/80 backdrop-blur-md rounded-2xl p-4 border border-luxury-border/60">
              <div>
                <span className="text-[10px] uppercase font-bold tracking-wider text-luxury-accent">
                  {currentFrame.brand}
                </span>
                <h4 className="font-serif text-base font-bold text-white leading-tight">
                  {currentFrame.name}
                </h4>
                <span className="text-xs text-slate-300">
                  {currentFrame.shape} • {currentFrame.color} • ${currentFrame.price}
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

          {/* Quick Thumbnails Switcher — now uses real PNG assets */}
          <div className="w-full max-w-2xl mt-4 flex items-center gap-3 overflow-x-auto py-2">
            {allFrames.slice(0, 10).map((f, i) => (
              <button
                key={f.id}
                onClick={() => { setFrameIndex(i); setCurrentFrame(f); }}
                className={`shrink-0 w-24 p-2 rounded-xl border text-center transition-all ${
                  f.id === currentFrame.id
                    ? "border-luxury-accent bg-luxury-card shadow-md shadow-luxury-accent/20"
                    : "border-luxury-border bg-luxury-card/50 hover:border-slate-500"
                }`}
              >
                <div className="w-full h-8 flex items-center justify-center overflow-hidden">
                  {/* Real PNG thumbnail */}
                  <img
                    src={getFrameAssetUrl(f.id)}
                    alt={f.name}
                    className="w-full h-auto object-contain"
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

        {/* Right Column: Fine-Tuning Fit Controls & Frame Details */}
        <div className="lg:col-span-4 space-y-6">
          {/* Fit Adjustment Controls — layout and labels exactly preserved */}
          <div className="glass-panel rounded-2xl p-6 border border-luxury-border space-y-5">
            <div className="flex items-center justify-between border-b border-luxury-border/60 pb-3">
              <h4 className="font-serif text-lg font-bold text-white flex items-center gap-2">
                <Sliders className="h-4 w-4 text-luxury-accent" />
                Fit Adjustments
              </h4>
              <button
                onClick={() => { setScale(1.0); setOffsetY(0); setOffsetX(0); setRotationDeg(0); }}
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
                type="range" min="0.75" max="1.35" step="0.02" value={scale}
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
                type="range" min="-40" max="40" step="1" value={offsetY}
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
                type="range" min="-30" max="30" step="1" value={offsetX}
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
                type="range" min="-15" max="15" step="0.5" value={rotationDeg}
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
                <span className="text-slate-400 block text-[10px]">Silhouette</span>
                <span className="font-semibold text-white">{currentFrame.shape}</span>
              </div>
              <div className="bg-luxury-card p-3 rounded-xl border border-luxury-border">
                <span className="text-slate-400 block text-[10px]">Material</span>
                <span className="font-semibold text-white">{currentFrame.material}</span>
              </div>
              <div className="bg-luxury-card p-3 rounded-xl border border-luxury-border">
                <span className="text-slate-400 block text-[10px]">Color Finish</span>
                <span className="font-semibold text-white">{currentFrame.color}</span>
              </div>
              <div className="bg-luxury-card p-3 rounded-xl border border-luxury-border">
                <span className="text-slate-400 block text-[10px]">Optical Fit</span>
                <span className="font-semibold text-white">{currentFrame.size}</span>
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
