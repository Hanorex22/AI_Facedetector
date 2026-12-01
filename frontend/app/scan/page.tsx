"use client";

import { useState, useRef, useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  Camera,
  Upload,
  RefreshCw,
  Sparkles,
  AlertCircle,
  CheckCircle2,
  Sliders,
  ChevronDown,
  ChevronUp,
  Sun,
  Eye,
  Scan,
  X
} from "lucide-react";
import { analyzeFace } from "@/lib/api";
import { useSession } from "@/hooks/useSession";

export default function ScanPage() {
  const router = useRouter();
  const { sessionId, saveAnalysisSession } = useSession();

  const [mode, setMode] = useState<"upload" | "camera">("upload");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [isCameraActive, setIsCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisStage, setAnalysisStage] = useState<string>("Ready");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [showPreferences, setShowPreferences] = useState(false);

  // Customer preferences
  const [preferredStyle, setPreferredStyle] = useState<string>("Classic");
  const [preferredColor, setPreferredColor] = useState<string>("Any");
  const [preferredBudget, setPreferredBudget] = useState<string>("Any");

  const [facingMode, setFacingMode] = useState<"user" | "environment">("user");

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  // Stop camera when switching tabs or unmounting
  useEffect(() => {
    return () => {
      stopCamera();
    };
  }, []);

  const startCamera = async (targetFacing?: "user" | "environment" | unknown) => {
    const activeFacing = (targetFacing === "environment" || targetFacing === "user") ? targetFacing : facingMode;
    setCameraError(null);
    setErrorMessage(null);
    stopCamera();
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: activeFacing,
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setIsCameraActive(true);
    } catch (err: any) {
      console.error("Camera access error:", err);
      setCameraError(
        "Camera permission was denied or is unavailable. Please check your device permissions or upload a photo instead."
      );
      setIsCameraActive(false);
    }
  };

  const toggleFacingMode = () => {
    const nextMode = facingMode === "user" ? "environment" : "user";
    setFacingMode(nextMode);
    startCamera(nextMode);
  };

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    setIsCameraActive(false);
  };

  const handleModeSwitch = (newMode: "upload" | "camera") => {
    setErrorMessage(null);
    setMode(newMode);
    if (newMode === "camera") {
      startCamera();
    } else {
      stopCamera();
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setSelectedFile(file);
      setPreviewUrl(URL.createObjectURL(file));
      setErrorMessage(null);
    }
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const file = e.dataTransfer.files[0];
      setSelectedFile(file);
      setPreviewUrl(URL.createObjectURL(file));
      setErrorMessage(null);
    }
  };

  const captureCameraSnapshot = () => {
    if (!videoRef.current) return;
    const video = videoRef.current;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // Flip horizontally for natural mirror feel
    ctx.translate(canvas.width, 0);
    ctx.scale(-1, 1);
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    const dataUrl = canvas.toDataURL("image/jpeg", 0.92);
    setPreviewUrl(dataUrl);
    stopCamera();
  };

  const retakePhoto = () => {
    setPreviewUrl(null);
    setSelectedFile(null);
    setErrorMessage(null);
    if (mode === "camera") {
      startCamera();
    }
  };

  const runAnalysis = async () => {
    if (!previewUrl && !selectedFile) {
      setErrorMessage("Please capture or upload a photo first.");
      return;
    }

    setAnalyzing(true);
    setErrorMessage(null);

    const stages = [
      "Analyzing image quality...",
      "Detecting facial landmarks...",
      "Classifying geometric face shape...",
      "Analyzing eyebrows & eye alignment...",
      "Estimating skin undertone & contrast...",
      "Calculating 18 aesthetic dimensions...",
      "Ranking curated spectacle frames..."
    ];

    let stageIdx = 0;
    const stageInterval = setInterval(() => {
      stageIdx++;
      if (stageIdx < stages.length) {
        setAnalysisStage(stages[stageIdx]);
      }
    }, 450);

    try {
      const prefs = {
        style: preferredStyle,
        color: preferredColor,
        budget: preferredBudget,
      };

      const result = await analyzeFace(
        selectedFile,
        previewUrl && !selectedFile ? previewUrl : null,
        sessionId,
        prefs
      );

      clearInterval(stageInterval);

      if (result.success) {
        saveAnalysisSession(
          result.analysisId,
          result.profile,
          result.topRecommendations,
          previewUrl || undefined
        );
        router.push(`/analysis/${result.analysisId}`);
      } else {
        setErrorMessage(result.errorMessage || "Photo analysis failed. Please try again.");
      }
    } catch (err: any) {
      clearInterval(stageInterval);
      console.error("Analysis request failed:", err);
      setErrorMessage(
        err.message || "Analysis temporarily failed. Please ensure your face is clearly lit and centered."
      );
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6 lg:px-8">
      {/* Title & Description */}
      <div className="text-center max-w-2xl mx-auto mb-10 space-y-2">
        <span className="text-xs uppercase tracking-widest text-luxury-accent font-semibold">
          Step 1: Face Scan
        </span>
        <h1 className="font-serif text-3xl sm:text-5xl font-bold text-white">
          Optical Face Analysis
        </h1>
        <p className="text-sm sm:text-base text-slate-300 font-light">
          Capture or upload a clear, front-facing photo for personalized spectacle recommendations.
        </p>
      </div>

      {/* Mode Switcher Tabs */}
      <div className="flex justify-center mb-8">
        <div className="inline-flex rounded-full border border-luxury-border bg-luxury-card p-1.5 shadow-inner">
          <button
            onClick={() => handleModeSwitch("upload")}
            className={`flex items-center gap-2 rounded-full px-6 py-2 text-sm font-medium transition-all ${
              mode === "upload"
                ? "gold-gradient-btn shadow-md shadow-luxury-accent/20"
                : "text-slate-400 hover:text-white"
            }`}
          >
            <Upload className="h-4 w-4" />
            Upload Photo
          </button>
          <button
            onClick={() => handleModeSwitch("camera")}
            className={`flex items-center gap-2 rounded-full px-6 py-2 text-sm font-medium transition-all ${
              mode === "camera"
                ? "gold-gradient-btn shadow-md shadow-luxury-accent/20"
                : "text-slate-400 hover:text-white"
            }`}
          >
            <Camera className="h-4 w-4" />
            Use Camera
          </button>
        </div>
      </div>

      {/* Error Alert */}
      {errorMessage && (
        <div className="mb-6 mx-auto max-w-2xl rounded-xl border border-red-500/40 bg-red-950/40 p-4 text-red-200 flex items-start gap-3 text-sm">
          <AlertCircle className="h-5 w-5 text-red-400 shrink-0 mt-0.5" />
          <div className="space-y-1">
            <p className="font-semibold">Analysis Notice</p>
            <p className="text-xs leading-relaxed text-red-300">{errorMessage}</p>
          </div>
        </div>
      )}

      {/* Main View Area */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left / Center: Interactive Scanner Box */}
        <div className="lg:col-span-8 flex flex-col items-center">
          <div className="relative w-full max-w-lg aspect-[4/5] rounded-3xl overflow-hidden glass-panel border border-luxury-border flex flex-col items-center justify-center shadow-2xl bg-luxury-dark/70">
            {/* Analyzing Loading Overlay */}
            {analyzing && (
              <div className="absolute inset-0 z-30 flex flex-col items-center justify-center bg-luxury-dark/90 backdrop-blur-md p-6 text-center space-y-4">
                <div className="relative h-20 w-20">
                  <div className="absolute inset-0 rounded-full border-4 border-luxury-accent/20 border-t-luxury-accent animate-spin" />
                  <Sparkles className="absolute inset-0 m-auto h-8 w-8 text-luxury-accent animate-pulse" />
                </div>
                <div className="space-y-2 max-w-xs">
                  <p className="font-serif text-lg font-bold text-white">
                    Consulting Optical AI
                  </p>
                  <p className="text-xs text-luxury-goldLight animate-pulse font-medium">
                    {analysisStage}
                  </p>
                </div>
              </div>
            )}

            {/* PREVIEW STATE */}
            {previewUrl ? (
              <div className="relative w-full h-full">
                <img
                  src={previewUrl}
                  alt="Face Preview"
                  className="w-full h-full object-cover"
                />
                <button
                  onClick={retakePhoto}
                  className="absolute top-4 right-4 rounded-full bg-luxury-dark/80 p-2.5 text-white hover:bg-luxury-card border border-luxury-border backdrop-blur-md transition-colors"
                  title="Retake photo"
                >
                  <RefreshCw className="h-4 w-4" />
                </button>
              </div>
            ) : mode === "camera" ? (
              /* LIVE CAMERA STATE */
              <div className="relative w-full h-full flex items-center justify-center bg-black">
                {cameraError ? (
                  <div className="p-8 text-center space-y-4 max-w-sm">
                    <AlertCircle className="h-12 w-12 text-amber-400 mx-auto" />
                    <p className="text-sm text-slate-300">{cameraError}</p>
                    <button
                      onClick={() => startCamera()}
                      className="gold-gradient-btn rounded-full px-6 py-2 text-xs font-semibold"
                    >
                      Try Again
                    </button>
                  </div>
                ) : (
                  <>
                    <video
                      ref={videoRef}
                      playsInline
                      muted
                      className="w-full h-full object-cover -scale-x-100"
                    />

                    {/* Face Oval Positioning Guide */}
                    <div className="absolute inset-0 pointer-events-none flex items-center justify-center">
                      <div className="w-[62%] h-[68%] rounded-[50%] border-2 border-dashed border-luxury-accent/70 shadow-[0_0_25px_rgba(212,175,55,0.25)] flex flex-col items-center justify-between py-4">
                        <span className="text-[10px] uppercase font-bold tracking-widest text-luxury-accent bg-luxury-dark/70 px-2 py-0.5 rounded-full backdrop-blur-sm">
                          Align Face Here
                        </span>
                        <div className="w-12 h-0.5 bg-luxury-accent/40 rounded-full" />
                      </div>
                    </div>
                  </>
                )}
              </div>
            ) : (
              /* DRAG & DROP UPLOAD STATE */
              <div
                onDragOver={(e) => e.preventDefault()}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
                className="w-full h-full flex flex-col items-center justify-center p-8 text-center cursor-pointer hover:bg-luxury-card/50 transition-colors border-2 border-dashed border-luxury-border hover:border-luxury-accent/50 rounded-3xl"
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  onChange={handleFileChange}
                  className="hidden"
                />
                <div className="h-16 w-16 rounded-2xl bg-luxury-card flex items-center justify-center text-luxury-accent border border-luxury-border mb-4 shadow-inner">
                  <Upload className="h-7 w-7" />
                </div>
                <h3 className="text-lg font-bold text-white mb-1">
                  Drag & Drop Your Portrait
                </h3>
                <p className="text-xs text-slate-400 mb-4 max-w-xs">
                  Supports high-resolution JPEG, PNG, or WebP. Optimal size 500x500px or larger.
                </p>
                <span className="gold-gradient-btn rounded-full px-5 py-2 text-xs font-semibold">
                  Browse File
                </span>
              </div>
            )}
          </div>

          {/* Action Buttons Below Scanner */}
          <div className="w-full max-w-lg mt-6 flex gap-4">
            {previewUrl ? (
              <>
                <button
                  onClick={retakePhoto}
                  disabled={analyzing}
                  className="flex-1 rounded-full border border-luxury-border bg-luxury-card py-3.5 text-sm font-semibold text-slate-300 hover:bg-luxury-border hover:text-white transition-colors"
                >
                  Retake Photo
                </button>
                <button
                  onClick={runAnalysis}
                  disabled={analyzing}
                  className="flex-1 gold-gradient-btn flex items-center justify-center gap-2 rounded-full py-3.5 text-sm font-semibold shadow-xl shadow-luxury-accent/25"
                >
                  <Sparkles className="h-4 w-4" />
                  Analyze Face
                </button>
              </>
            ) : mode === "camera" && isCameraActive ? (
              <div className="flex w-full items-center gap-3">
                <button
                  onClick={toggleFacingMode}
                  className="rounded-full border border-luxury-border bg-luxury-card p-4 text-slate-300 hover:text-white hover:border-luxury-accent transition-all shadow-lg"
                  title="Flip Camera (Front / Rear)"
                >
                  <RefreshCw className="h-5 w-5" />
                </button>
                <button
                  onClick={captureCameraSnapshot}
                  className="flex-1 gold-gradient-btn flex items-center justify-center gap-2 rounded-full py-4 text-base font-semibold shadow-xl shadow-luxury-accent/25"
                >
                  <Camera className="h-5 w-5" />
                  Capture Portrait
                </button>
              </div>
            ) : null}
          </div>
        </div>

        {/* Right Column: Facial Position Guide & Optional Style Preferences */}
        <div className="lg:col-span-4 space-y-6">
          {/* Facial Position Guidelines */}
          <div className="glass-panel rounded-2xl p-6 space-y-4 border border-luxury-border">
            <h4 className="font-serif text-lg font-bold text-white flex items-center gap-2">
              <Eye className="h-5 w-5 text-luxury-accent" />
              Scanning Guidelines
            </h4>
            <ul className="space-y-3 text-xs text-slate-300">
              <li className="flex items-start gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
                <span><strong>Look directly at the camera:</strong> Keep your head level without tilting up or down.</span>
              </li>
              <li className="flex items-start gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
                <span><strong>Keep your full face visible:</strong> Pull hair back from forehead and cheeks.</span>
              </li>
              <li className="flex items-start gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
                <span><strong>Remove existing spectacles:</strong> Ensure your eyes and eyebrows are fully visible.</span>
              </li>
              <li className="flex items-start gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
                <span><strong>Use even, natural lighting:</strong> Avoid harsh shadows or strong backlights.</span>
              </li>
            </ul>
          </div>

          {/* Optional Preferences Accordion */}
          <div className="glass-panel rounded-2xl p-6 border border-luxury-border space-y-4">
            <button
              onClick={() => setShowPreferences(!showPreferences)}
              className="w-full flex items-center justify-between text-left"
            >
              <div className="flex items-center gap-2 text-sm font-semibold text-white">
                <Sliders className="h-4 w-4 text-luxury-accent" />
                Personal Preferences (Optional)
              </div>
              {showPreferences ? (
                <ChevronUp className="h-4 w-4 text-slate-400" />
              ) : (
                <ChevronDown className="h-4 w-4 text-slate-400" />
              )}
            </button>

            {showPreferences && (
              <div className="pt-2 space-y-4 text-xs border-t border-luxury-border/50">
                {/* Style */}
                <div className="space-y-1.5">
                  <label className="text-slate-400 font-medium">Preferred Frame Style</label>
                  <select
                    value={preferredStyle}
                    onChange={(e) => setPreferredStyle(e.target.value)}
                    className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white focus:border-luxury-accent outline-none"
                  >
                    <option value="Classic">Classic & Timeless</option>
                    <option value="Modern">Modern & Sleek</option>
                    <option value="Professional">Professional & Executive</option>
                    <option value="Casual">Casual & Relaxed</option>
                    <option value="Bold">Bold & Statement</option>
                    <option value="Minimal">Minimalist Wire</option>
                  </select>
                </div>

                {/* Color */}
                <div className="space-y-1.5">
                  <label className="text-slate-400 font-medium">Color Tone Preference</label>
                  <select
                    value={preferredColor}
                    onChange={(e) => setPreferredColor(e.target.value)}
                    className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white focus:border-luxury-accent outline-none"
                  >
                    <option value="Any">AI Harmonized (Recommended)</option>
                    <option value="Dark">Dark (Black, Espresso)</option>
                    <option value="Light">Light & Soft</option>
                    <option value="Metallic">Metallic (Gold, Silver)</option>
                    <option value="Transparent">Transparent Crystal</option>
                  </select>
                </div>

                {/* Budget */}
                <div className="space-y-1.5">
                  <label className="text-slate-400 font-medium">Budget Tier</label>
                  <select
                    value={preferredBudget}
                    onChange={(e) => setPreferredBudget(e.target.value)}
                    className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white focus:border-luxury-accent outline-none"
                  >
                    <option value="Any">All Price Points</option>
                    <option value="Low">Under $150</option>
                    <option value="Medium">$150 – $350</option>
                    <option value="Premium">Luxury Designer ($350+)</option>
                  </select>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
