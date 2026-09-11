"use client";

import { useState, useRef, useEffect } from "react";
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
  Check
} from "lucide-react";
import { getFrame, getFrames, saveTryOnSnapshot, toggleFavorite } from "@/lib/api";
import { useSession } from "@/hooks/useSession";
import { Frame } from "@/types";
import { getFrameSvgDataUri, getColorHex } from "@/lib/frameSvg";

export default function TryOnPage() {
  const params = useParams();
  const router = useRouter();
  const initialFrameId = params?.frameId as string;
  const { sessionId, activeProfile, lastPhotoUrl } = useSession();

  const [currentFrame, setCurrentFrame] = useState<Frame | null>(null);
  const [allFrames, setAllFrames] = useState<Frame[]>([]);
  const [frameIndex, setFrameIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [isCameraMode, setIsCameraMode] = useState(false);
  const [capturedSnapshot, setCapturedSnapshot] = useState<string | null>(null);
  const [isSaved, setIsSaved] = useState(false);
  const [isFavorited, setIsFavorited] = useState(false);

  // Manual optical fine-tuning controls
  const [scale, setScale] = useState(1.0);
  const [offsetY, setOffsetY] = useState(0);
  const [offsetX, setOffsetX] = useState(0);
  const [rotationDeg, setRotationDeg] = useState(0);

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const frameImgRef = useRef<HTMLImageElement | null>(null);

  // 1. Fetch frames and current selection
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

  // 2. Preload spectacle frame SVG image for canvas rendering
  useEffect(() => {
    if (!currentFrame) return;
    const svgUri = getFrameSvgDataUri(currentFrame.shape, getColorHex(currentFrame.color));
    const img = new Image();
    img.src = svgUri;
    img.onload = () => {
      frameImgRef.current = img;
      renderCanvas();
    };
  }, [currentFrame, scale, offsetY, offsetX, rotationDeg]);

  // 3. Render Canvas (Face Background + Spectacle Frame Overlay)
  const renderCanvas = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const cw = canvas.width;
    const ch = canvas.height;

    ctx.clearRect(0, 0, cw, ch);

    // If live camera mode, draw video frame
    if (isCameraMode && videoRef.current && videoRef.current.readyState >= 2) {
      ctx.save();
      ctx.translate(cw, 0);
      ctx.scale(-1, 1);
      ctx.drawImage(videoRef.current, 0, 0, cw, ch);
      ctx.restore();
    } else if (lastPhotoUrl) {
      // Draw uploaded portrait photo
      const bgImg = new Image();
      bgImg.src = lastPhotoUrl;
      if (bgImg.complete) {
        ctx.drawImage(bgImg, 0, 0, cw, ch);
      } else {
        bgImg.onload = () => {
          ctx.drawImage(bgImg, 0, 0, cw, ch);
          drawSpectacleOverlay(ctx, cw, ch);
        };
        return;
      }
    } else {
      // Default clean styling mannequin silhouette
      ctx.fillStyle = "#111827";
      ctx.fillRect(0, 0, cw, ch);
      ctx.fillStyle = "#e5e7eb";
      // Head contour
      ctx.beginPath();
      ctx.ellipse(cw / 2, ch * 0.48, cw * 0.28, ch * 0.36, 0, 0, Math.PI * 2);
      ctx.fill();
    }

    drawSpectacleOverlay(ctx, cw, ch);
  };

  const drawSpectacleOverlay = (ctx: CanvasRenderingContext2D, cw: number, ch: number) => {
    if (!frameImgRef.current) return;

    // Use landmarks from profile if available, otherwise baseline face position
    let eyeCenterX = cw * 0.5;
    let eyeCenterY = ch * 0.44;
    let frameWidth = cw * 0.58;
    let angleRad = 0;

    if (activeProfile?.facialLandmarks?.anchors) {
      const anchors = activeProfile.facialLandmarks.anchors;
      const leftEye = anchors.leftEyeCenter;
      const rightEye = anchors.rightEyeCenter;
      const noseBridge = anchors.noseBridgeTop || anchors.noseBridgeMid;

      if (leftEye && rightEye) {
        const lx = leftEye.x * cw;
        const ly = leftEye.y * ch;
        const rx = rightEye.x * cw;
        const ry = rightEye.y * ch;

        eyeCenterX = (lx + rx) / 2.0;
        eyeCenterY = (ly + ry) / 2.0;
        if (noseBridge) {
          eyeCenterY = (eyeCenterY + noseBridge.y * ch) / 2.0;
        }

        const eyeSpan = Math.sqrt((rx - lx) ** 2 + (ry - ly) ** 2);
        // Optical spectacle width is ~2.1 times eye center distance
        frameWidth = eyeSpan * 2.15;
        angleRad = Math.atan2(ry - ly, rx - lx);
      }
    }

    // Apply manual fine-tuning adjustments
    const finalScale = scale;
    const finalWidth = frameWidth * finalScale;
    const finalHeight = finalWidth * (110 / 300); // 300x110 aspect ratio
    const finalX = eyeCenterX + offsetX;
    const finalY = eyeCenterY + offsetY;
    const finalAngle = angleRad + (rotationDeg * Math.PI) / 180;

    ctx.save();
    ctx.translate(finalX, finalY);
    ctx.rotate(finalAngle);
    // Frame center is at (0, 0)
    ctx.drawImage(
      frameImgRef.current,
      -finalWidth / 2,
      -finalHeight / 2,
      finalWidth,
      finalHeight
    );
    ctx.restore();
  };

  // Continuous animation loop when in camera mode
  useEffect(() => {
    let animId: number;
    if (isCameraMode) {
      const loop = () => {
        renderCanvas();
        animId = requestAnimationFrame(loop);
      };
      animId = requestAnimationFrame(loop);
    } else {
      renderCanvas();
    }
    return () => {
      if (animId) cancelAnimationFrame(animId);
    };
  }, [isCameraMode, currentFrame, scale, offsetY, offsetX, rotationDeg]);

  const startCameraMode = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user", width: 1280, height: 720 },
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setIsCameraMode(true);
    } catch (err) {
      alert("Unable to access camera for live try-on. Check browser permissions.");
    }
  };

  const stopCameraMode = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setIsCameraMode(false);
  };

  const switchFrame = (direction: "prev" | "next") => {
    if (allFrames.length === 0) return;
    let newIdx = direction === "next" ? frameIndex + 1 : frameIndex - 1;
    if (newIdx < 0) newIdx = allFrames.length - 1;
    if (newIdx >= allFrames.length) newIdx = 0;

    setFrameIndex(newIdx);
    setCurrentFrame(allFrames[newIdx]);
    setIsSaved(false);
  };

  const captureTryOnSnapshot = async () => {
    const canvas = canvasRef.current;
    if (!canvas || !currentFrame) return;
    const dataUrl = canvas.toDataURL("image/png");
    setCapturedSnapshot(dataUrl);

    try {
      await saveTryOnSnapshot(sessionId, currentFrame.id, dataUrl, {
        scale,
        offsetY,
        rotation: rotationDeg,
      });
      setIsSaved(true);
    } catch (e) {}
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

  if (loading || !currentFrame) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center p-6 space-y-4">
        <div className="h-14 w-14 rounded-full border-4 border-luxury-accent/20 border-t-luxury-accent animate-spin" />
        <p className="font-serif text-lg text-white">Initializing Virtual Try-On Canvas...</p>
      </div>
    );
  }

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
        </div>
      </div>

      {/* Main Try-On Interactive Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left / Center: Canvas Viewer */}
        <div className="lg:col-span-8 flex flex-col items-center">
          <div className="relative w-full max-w-2xl aspect-[4/3] rounded-3xl overflow-hidden glass-panel-gold border border-luxury-border shadow-2xl bg-luxury-dark">
            {/* Hidden video stream element for camera mode */}
            <video ref={videoRef} playsInline muted className="hidden" />

            {/* High-Resolution Virtual Try-On Canvas */}
            <canvas
              ref={canvasRef}
              width={800}
              height={600}
              className="w-full h-full object-cover"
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

          {/* Quick Thumbnails Switcher */}
          <div className="w-full max-w-2xl mt-4 flex items-center gap-3 overflow-x-auto py-2">
            {allFrames.slice(0, 10).map((f, i) => (
              <button
                key={f.id}
                onClick={() => {
                  setFrameIndex(i);
                  setCurrentFrame(f);
                }}
                className={`shrink-0 w-24 p-2 rounded-xl border text-center transition-all ${
                  f.id === currentFrame.id
                    ? "border-luxury-accent bg-luxury-card shadow-md shadow-luxury-accent/20"
                    : "border-luxury-border bg-luxury-card/50 hover:border-slate-500"
                }`}
              >
                <div className="w-full h-8 flex items-center justify-center">
                  <img
                    src={getFrameSvgDataUri(f.shape, getColorHex(f.color))}
                    alt={f.name}
                    className="w-full h-auto"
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
          {/* Fit Adjustment Controls */}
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

            {/* Scale / Frame Size */}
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

            {/* Vertical Position */}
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

            {/* Horizontal Position */}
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

            {/* Rotation Tilt */}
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
