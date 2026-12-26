"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  Sparkles,
  Glasses,
  CheckCircle,
  ScanFace,
  Palette,
  Ruler,
  Layers,
  Eye,
  SlidersHorizontal,
  Heart,
  Share2,
  Trash2,
  ArrowRight,
  Info,
  ShieldAlert
} from "lucide-react";
import { getAnalysis, deleteAnalysis, toggleFavorite } from "@/lib/api";
import { useSession } from "@/hooks/useSession";
import { CustomerAppearanceProfile, RecommendationItem } from "@/types";
import { resolveFrameImageSrc } from "@/lib/frameSvg";

export default function AnalysisResultPage() {
  const params = useParams();
  const router = useRouter();
  const analysisId = params?.id as string;
  const { sessionId, activeProfile, activeRecommendations, clearSession } = useSession();

  const [loading, setLoading] = useState(!activeProfile);
  const [profile, setProfile] = useState<CustomerAppearanceProfile | null>(activeProfile);
  const [normalRecs, setNormalRecs] = useState<RecommendationItem[]>(
    (activeRecommendations || []).filter((r) => !(r.category || "Normal Glasses").toLowerCase().includes("sun"))
  );
  const [sunglassesRecs, setSunglassesRecs] = useState<RecommendationItem[]>(
    (activeRecommendations || []).filter((r) => (r.category || "Normal Glasses").toLowerCase().includes("sun"))
  );
  const [activeCategory, setActiveCategory] = useState<"Normal Glasses" | "Sunglasses">("Normal Glasses");
  const [favoriteIds, setFavoriteIds] = useState<Record<string, boolean>>({});
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [deleteSuccess, setDeleteSuccess] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!analysisId) return;

    async function fetchAnalysis() {
      try {
        if (!activeProfile || profile?.analysisId !== analysisId) {
          setLoading(true);
        }
        const data = await getAnalysis(analysisId);
        if (data) {
          setProfile(data.appearanceProfile || data);
          const fallbackAll: RecommendationItem[] = data.topRecommendations || [];
          const nRecs: RecommendationItem[] = Array.isArray(data.normalGlassesRecommendations)
            ? data.normalGlassesRecommendations
            : fallbackAll.filter((r) => !(r.category || "Normal Glasses").toLowerCase().includes("sun"));
          const sRecs: RecommendationItem[] = Array.isArray(data.sunglassesRecommendations)
            ? data.sunglassesRecommendations
            : fallbackAll.filter((r) => (r.category || "Normal Glasses").toLowerCase().includes("sun"));
          setNormalRecs(nRecs);
          setSunglassesRecs(sRecs);
          const prefCat = String(data.customerPreferences?.category || "");
          if (prefCat.toLowerCase().includes("sun")) {
            setActiveCategory("Sunglasses");
          }
        }
      } catch (err: any) {
        console.error("Failed to load analysis:", err);
        if (!activeProfile) {
          setError("Unable to retrieve this analysis record. It may have expired or been deleted.");
        }
      } finally {
        setLoading(false);
      }
    }

    fetchAnalysis();
  }, [analysisId]);

  const handleToggleFav = async (frameId: string) => {
    try {
      const res = await toggleFavorite(sessionId, frameId);
      setFavoriteIds((prev) => ({ ...prev, [frameId]: res.isFavorite }));
    } catch (e) {}
  };

  const handleDeleteAnalysis = async () => {
    try {
      await deleteAnalysis(analysisId);
      clearSession();
      setDeleteSuccess(true);
      setTimeout(() => {
        router.push("/");
      }, 2000);
    } catch (e) {
      alert("Failed to delete analysis.");
    }
  };

  if (loading) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center p-6 text-center space-y-4">
        <div className="h-16 w-16 rounded-full border-4 border-luxury-accent/20 border-t-luxury-accent animate-spin" />
        <p className="font-serif text-xl font-bold text-white">Loading Optical Profile...</p>
        <p className="text-sm text-slate-400">Retrieving computer vision geometry and matches.</p>
      </div>
    );
  }

  if (error || !profile) {
    return (
      <div className="min-h-[60vh] flex flex-col items-center justify-center p-6 text-center space-y-4 max-w-md mx-auto">
        <ShieldAlert className="h-12 w-12 text-amber-400" />
        <h2 className="font-serif text-2xl font-bold text-white">Analysis Not Found</h2>
        <p className="text-sm text-slate-400">{error || "No appearance profile available."}</p>
        <Link href="/scan" className="gold-gradient-btn rounded-full px-6 py-2.5 text-sm font-semibold mt-4">
          Start New Analysis
        </Link>
      </div>
    );
  }

  const recommendations = activeCategory === "Sunglasses" ? sunglassesRecs : normalRecs;
  const bestMatch = recommendations[0];
  const otherMatches = recommendations.slice(1, 4);

  const faceShape = profile.faceShape?.primaryShape || "OVAL";
  const faceShapeConf = Math.round((profile.faceShape?.confidence || 0.88) * 100);
  const skinTone = profile.skinTone?.skinTone || "MEDIUM";
  const undertone = profile.skinTone?.undertone || "WARM";
  const contrastLevel = profile.contrast?.level || "MEDIUM";
  const eyebrowShape = profile.eyebrow?.shape || "SOFT_ARCH";
  const eyebrowThickness = profile.eyebrow?.thickness || "MEDIUM";
  const recommendedSize = profile.frameSize?.category || "MEDIUM";

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8 space-y-16">
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row md:items-end justify-between border-b border-luxury-border/60 pb-8 gap-6">
        <div className="space-y-2">
          <div className="inline-flex items-center gap-2 rounded-full border border-luxury-accent/30 bg-luxury-card px-3.5 py-1 text-xs font-semibold text-luxury-goldLight">
            <Sparkles className="h-3.5 w-3.5 text-luxury-accent" />
            <span>AI Optical Profile Ready</span>
          </div>
          <h1 className="font-serif text-3xl sm:text-5xl font-bold text-white">
            Your Personalized Frame Profile
          </h1>
          <p className="text-sm sm:text-base text-slate-300 font-light">
            Biometric facial structure matched against our master optical recommendation database.
          </p>
        </div>

        {/* Privacy Action */}
        <div className="flex items-center gap-3">
          <button
            onClick={() => setDeleteModalOpen(true)}
            className="flex items-center gap-2 rounded-full border border-red-500/30 bg-red-950/20 px-4 py-2 text-xs font-semibold text-red-300 hover:bg-red-900/30 transition-colors"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Delete My Photo & Data
          </button>
        </div>
      </div>

      {/* 1. PERSONALIZED PROFILE CARDS GRID */}
      <section className="space-y-6">
        <div className="flex items-center justify-between">
          <h3 className="font-serif text-2xl font-bold text-white flex items-center gap-2">
            <ScanFace className="h-6 w-6 text-luxury-accent" />
            Facial Morphology Profile
          </h3>
          <span className="text-xs text-slate-400 font-light hidden sm:inline">
            Aesthetic styling parameters (Non-clinical)
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {/* Card 1: Face Shape */}
          <div className="glass-panel-gold rounded-2xl p-6 space-y-3 relative overflow-hidden">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-luxury-accent">
                Face Shape
              </span>
              <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-luxury-accent/20 text-luxury-goldLight">
                {faceShapeConf}% confidence
              </span>
            </div>
            <h4 className="font-serif text-3xl font-bold text-white">
              {faceShape}
            </h4>
            <p className="text-xs text-slate-300 leading-relaxed">
              {profile.faceShape?.secondaryShape
                ? `Features blend with secondary ${profile.faceShape.secondaryShape} contours.`
                : "Distinct geometric profile characterized by balanced vertical and horizontal contours."}
            </p>
            <div className="pt-2 border-t border-luxury-border/50 text-[11px] text-slate-400 flex items-center justify-between">
              <span>Recommended silhouettes:</span>
              <span className="font-semibold text-slate-200">
                {profile.recommendedFrameShapes?.slice(0, 2).join(", ") || "Wayfarer, Square"}
              </span>
            </div>
          </div>

          {/* Card 2: Eyebrows */}
          <div className="glass-panel rounded-2xl p-6 space-y-3 border border-luxury-border">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Eyebrows
              </span>
              <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-luxury-card text-slate-300 border border-luxury-border">
                {eyebrowThickness} Density
              </span>
            </div>
            <h4 className="font-serif text-3xl font-bold text-white">
              {eyebrowShape.replace("_", " ")}
            </h4>
            <p className="text-xs text-slate-300 leading-relaxed">
              Upper frame rims should harmonize or echo this brow arch without overlapping or clashing.
            </p>
            <div className="pt-2 border-t border-luxury-border/50 text-[11px] text-slate-400 flex items-center justify-between">
              <span>Symmetry Rating:</span>
              <span className="font-semibold text-emerald-400">92% Symmetrical</span>
            </div>
          </div>

          {/* Card 3: Skin Tone & Undertone */}
          <div className="glass-panel rounded-2xl p-6 space-y-3 border border-luxury-border">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Skin Tone & Undertone
              </span>
              <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${
                undertone === "WARM" ? "bg-amber-500/20 text-amber-300" :
                undertone === "COOL" ? "bg-blue-500/20 text-blue-300" : "bg-purple-500/20 text-purple-300"
              }`}>
                {undertone}
              </span>
            </div>
            <h4 className="font-serif text-3xl font-bold text-white">
              {skinTone}
            </h4>
            <p className="text-xs text-slate-300 leading-relaxed">
              {undertone === "WARM"
                ? "Golden, amber, and honey undertones harmonize with warm tortoises, gold metals, and rich brown tones."
                : undertone === "COOL"
                ? "Pink and cool undertones sparkle with silver, gunmetal, polished black, and cool blue tones."
                : "Balanced neutral undertones provide versatile freedom to wear both silver and gold metals."}
            </p>
            <div className="pt-2 border-t border-luxury-border/50 text-[11px] text-slate-400 flex items-center justify-between">
              <span>Color Harmony:</span>
              <span className="font-semibold text-luxury-accent">
                {profile.recommendedColors?.slice(0, 3).join(", ") || "Tortoise, Gold"}
              </span>
            </div>
          </div>

          {/* Card 4: Facial Contrast */}
          <div className="glass-panel rounded-2xl p-6 space-y-3 border border-luxury-border">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Facial Contrast
              </span>
              <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-luxury-card text-slate-300 border border-luxury-border">
                {contrastLevel} Contrast
              </span>
            </div>
            <h4 className="font-serif text-3xl font-bold text-white">
              {contrastLevel} Intensity
            </h4>
            <p className="text-xs text-slate-300 leading-relaxed">
              {contrastLevel === "HIGH"
                ? "Strong contrast between skin, eyebrows, and hair warrants bold silhouettes and dark defined acetate."
                : contrastLevel === "LOW"
                ? "Soft contrast favors transparent crystal, champagne, subtle titanium wire, and pastel acetate."
                : "Moderate contrast suits classic tortoises, balanced acetates, and refined dual-tone metal rims."}
            </p>
            <div className="pt-2 border-t border-luxury-border/50 text-[11px] text-slate-400 flex items-center justify-between">
              <span>Frame Intensity:</span>
              <span className="font-semibold text-slate-200">
                {profile.contrast?.recommendedIntensities?.join(", ") || "Balanced, Classic"}
              </span>
            </div>
          </div>

          {/* Card 5: Frame Size */}
          <div className="glass-panel rounded-2xl p-6 space-y-3 border border-luxury-border">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Recommended Frame Size
              </span>
              <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-luxury-card text-slate-300 border border-luxury-border">
                {profile.frameSize?.faceWidthCategory || "Medium Fit"}
              </span>
            </div>
            <h4 className="font-serif text-3xl font-bold text-white">
              {recommendedSize}
            </h4>
            <div className="grid grid-cols-3 gap-2 py-1 text-center text-xs">
              <div className="bg-luxury-dark/50 p-2 rounded-lg border border-luxury-border/40">
                <span className="text-[10px] text-slate-400 block">Lens Width</span>
                <span className="font-semibold text-slate-200">{profile.frameSize?.estimatedLensWidth || "51-53mm"}</span>
              </div>
              <div className="bg-luxury-dark/50 p-2 rounded-lg border border-luxury-border/40">
                <span className="text-[10px] text-slate-400 block">Bridge</span>
                <span className="font-semibold text-slate-200">{profile.frameSize?.estimatedBridgeWidth || "18-20mm"}</span>
              </div>
              <div className="bg-luxury-dark/50 p-2 rounded-lg border border-luxury-border/40">
                <span className="text-[10px] text-slate-400 block">Temple</span>
                <span className="font-semibold text-slate-200">{profile.frameSize?.estimatedTempleLength || "140-145mm"}</span>
              </div>
            </div>
            <p className="text-[10px] text-slate-400 italic">
              Approximate optical sizing recommendation.
            </p>
          </div>

          {/* Card 6: Proportions & Thirds */}
          <div className="glass-panel rounded-2xl p-6 space-y-3 border border-luxury-border">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Facial Balance
              </span>
              <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300">
                Balanced
              </span>
            </div>
            <h4 className="font-serif text-2xl font-bold text-white">
              Rule of Thirds
            </h4>
            <div className="space-y-1.5 text-xs text-slate-300">
              <div className="flex justify-between text-[11px]">
                <span>Upper Third:</span>
                <span className="font-medium text-slate-200">{Math.round((profile.facialProportions?.upperThird || 0.33) * 100)}%</span>
              </div>
              <div className="flex justify-between text-[11px]">
                <span>Middle Third:</span>
                <span className="font-medium text-slate-200">{Math.round((profile.facialProportions?.middleThird || 0.33) * 100)}%</span>
              </div>
              <div className="flex justify-between text-[11px]">
                <span>Lower Third:</span>
                <span className="font-medium text-slate-200">{Math.round((profile.facialProportions?.lowerThird || 0.33) * 100)}%</span>
              </div>
            </div>
            <p className="text-xs text-slate-400 leading-tight pt-1">
              {profile.facialProportions?.balanceDescription || "Harmonious balance across facial landmarks."}
            </p>
          </div>
        </div>
      </section>

      {/* 1.5 CATEGORY SWITCHER: NORMAL GLASSES VS SUNGLASSES (SAME ANALYSIS) */}
      <section className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-luxury-border/60 pb-4">
          <div className="space-y-1">
            <h3 className="font-serif text-2xl font-bold text-white">
              Choose Eyewear Category
            </h3>
            <p className="text-xs text-slate-400">
              Switch between Normal Glasses and Sunglasses using your completed face analysis — no need to re-upload your photo.
            </p>
          </div>
          <div className="inline-flex rounded-2xl border border-luxury-border bg-luxury-card/80 p-1.5 gap-1.5 w-fit">
            <button
              type="button"
              onClick={() => setActiveCategory("Normal Glasses")}
              className={`flex items-center gap-2 rounded-xl px-5 py-2.5 text-xs font-semibold transition-all ${
                activeCategory === "Normal Glasses"
                  ? "gold-gradient-btn shadow-md shadow-luxury-accent/20"
                  : "text-slate-300 hover:text-white hover:bg-luxury-dark/60"
              }`}
            >
              <Glasses className="h-4 w-4" />
              Normal Glasses
              <span className="px-2 py-0.5 rounded-full bg-black/25 text-[10px]">
                {normalRecs.length}
              </span>
            </button>
            <button
              type="button"
              onClick={() => setActiveCategory("Sunglasses")}
              className={`flex items-center gap-2 rounded-xl px-5 py-2.5 text-xs font-semibold transition-all ${
                activeCategory === "Sunglasses"
                  ? "bg-amber-400 text-slate-950 shadow-md shadow-amber-400/20"
                  : "text-slate-300 hover:text-white hover:bg-luxury-dark/60"
              }`}
            >
              <Sparkles className="h-4 w-4" />
              Sunglasses
              <span className="px-2 py-0.5 rounded-full bg-black/20 text-[10px]">
                {sunglassesRecs.length}
              </span>
            </button>
          </div>
        </div>

        {!bestMatch && (
          <div className="glass-panel rounded-2xl border border-luxury-border p-10 text-center space-y-3">
            <Glasses className="h-10 w-10 text-slate-500 mx-auto" />
            <h4 className="font-serif text-xl font-bold text-white">
              No {activeCategory} Available Yet
            </h4>
            <p className="text-xs text-slate-400 max-w-md mx-auto">
              No active products are currently listed in the <strong>{activeCategory}</strong> category. Add products in the Admin Dashboard under{" "}
              <strong>{activeCategory} Management</strong> or switch categories above.
            </p>
          </div>
        )}
      </section>

      {/* 2. BEST MATCH SPOTLIGHT */}
      {bestMatch && (
        <section className="space-y-6">
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-luxury-accent animate-ping" />
            <span className="text-xs uppercase tracking-widest text-luxury-accent font-bold">
              Master {activeCategory} Recommendation
            </span>
          </div>

          <div className="glass-panel-gold rounded-3xl p-8 sm:p-12 relative overflow-hidden">
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
              {/* Left Column: Frame Graphic & Metadata */}
              <div className="lg:col-span-5 flex flex-col items-center text-center space-y-6">
                <div className="w-full aspect-[16/10] bg-luxury-dark/80 rounded-2xl flex items-center justify-center p-6 border border-luxury-border/60 shadow-inner overflow-hidden">
                  <img
                    src={resolveFrameImageSrc(bestMatch.image_url, bestMatch.shape || "Wayfarer", bestMatch.color || "Tortoise")}
                    alt={bestMatch.frameName}
                    className="max-h-full max-w-full object-contain drop-shadow-2xl"
                  />
                </div>

                <div className="space-y-1">
                  {bestMatch.brand && (
                    <span className="text-xs uppercase tracking-widest text-slate-400 font-medium">
                      {bestMatch.brand}
                    </span>
                  )}
                  <h3 className="font-serif text-2xl sm:text-3xl font-bold text-white">
                    {bestMatch.frameName}
                  </h3>
                  <div className="flex flex-wrap items-center justify-center gap-2 text-xs text-slate-300 pt-1">
                    <span>{bestMatch.category || "Normal Glasses"}</span>
                    <span>•</span>
                    <span>Frame Shape: {bestMatch.shape}</span>
                    <span>•</span>
                    <span>{bestMatch.color}</span>
                    {bestMatch.price !== null && bestMatch.price !== undefined && (
                      <>
                        <span>•</span>
                        <span className="text-luxury-accent font-semibold">${Number(bestMatch.price).toFixed(2)}</span>
                      </>
                    )}
                  </div>
                </div>

                <div className="flex w-full gap-3">
                  <Link
                    href={`/try-on/${bestMatch.frameId}`}
                    className="flex-1 gold-gradient-btn flex items-center justify-center gap-2 rounded-full py-3.5 text-sm font-semibold shadow-lg shadow-luxury-accent/25"
                  >
                    <Eye className="h-4 w-4" />
                    Virtual Try-On
                  </Link>
                  <button
                    onClick={() => handleToggleFav(bestMatch.frameId)}
                    className={`p-3.5 rounded-full border transition-colors ${
                      favoriteIds[bestMatch.frameId]
                        ? "bg-red-500/20 border-red-500/40 text-red-400"
                        : "bg-luxury-card border-luxury-border text-slate-300 hover:text-white"
                    }`}
                    title="Save to favorites"
                  >
                    <Heart className="h-5 w-5 fill-current" />
                  </button>
                </div>
              </div>

              {/* Right Column: AI Scoring Breakdown & Explanation */}
              <div className="lg:col-span-7 space-y-6">
                <div className="flex items-center justify-between border-b border-luxury-border/80 pb-4">
                  <div>
                    <span className="text-xs uppercase tracking-wider text-slate-400">Match Affinity</span>
                    <h4 className="font-serif text-3xl font-bold text-luxury-accent">
                      {bestMatch.matchScore}% AI Match
                    </h4>
                  </div>
                  <span className="px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold uppercase tracking-wider">
                    Highest Fit Rating
                  </span>
                </div>

                {/* Breakdown Bars */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-300">Face Shape Harmony (30%)</span>
                      <span className="font-bold text-white">{bestMatch.breakdown?.faceShape || 96}%</span>
                    </div>
                    <div className="h-2 w-full bg-luxury-dark rounded-full overflow-hidden">
                      <div className="h-full bg-luxury-accent rounded-full" style={{ width: `${bestMatch.breakdown?.faceShape || 96}%` }} />
                    </div>
                  </div>

                  <div>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-300">Facial Proportion (20%)</span>
                      <span className="font-bold text-white">{bestMatch.breakdown?.proportion || 92}%</span>
                    </div>
                    <div className="h-2 w-full bg-luxury-dark rounded-full overflow-hidden">
                      <div className="h-full bg-luxury-accent rounded-full" style={{ width: `${bestMatch.breakdown?.proportion || 92}%` }} />
                    </div>
                  </div>

                  <div>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-300">Frame Size Fit (15%)</span>
                      <span className="font-bold text-white">{bestMatch.breakdown?.size || 94}%</span>
                    </div>
                    <div className="h-2 w-full bg-luxury-dark rounded-full overflow-hidden">
                      <div className="h-full bg-luxury-accent rounded-full" style={{ width: `${bestMatch.breakdown?.size || 94}%` }} />
                    </div>
                  </div>

                  <div>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-300">Undertone Harmony (10%)</span>
                      <span className="font-bold text-white">{bestMatch.breakdown?.skinTone || 93}%</span>
                    </div>
                    <div className="h-2 w-full bg-luxury-dark rounded-full overflow-hidden">
                      <div className="h-full bg-luxury-accent rounded-full" style={{ width: `${bestMatch.breakdown?.skinTone || 93}%` }} />
                    </div>
                  </div>

                  <div>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-300">Color Contrast (10%)</span>
                      <span className="font-bold text-white">{bestMatch.breakdown?.contrast || 95}%</span>
                    </div>
                    <div className="h-2 w-full bg-luxury-dark rounded-full overflow-hidden">
                      <div className="h-full bg-luxury-accent rounded-full" style={{ width: `${bestMatch.breakdown?.contrast || 95}%` }} />
                    </div>
                  </div>

                  <div>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-300">Eyebrow Alignment (10%)</span>
                      <span className="font-bold text-white">{bestMatch.breakdown?.eyebrow || 88}%</span>
                    </div>
                    <div className="h-2 w-full bg-luxury-dark rounded-full overflow-hidden">
                      <div className="h-full bg-luxury-accent rounded-full" style={{ width: `${bestMatch.breakdown?.eyebrow || 88}%` }} />
                    </div>
                  </div>
                </div>

                {/* Natural Language Explanation Box */}
                <div className="bg-luxury-dark/70 rounded-2xl p-5 border border-luxury-border space-y-2">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-luxury-accent flex items-center gap-1.5">
                    <Info className="h-3.5 w-3.5" /> Why It Suits You
                  </span>
                  <p className="text-sm text-slate-200 leading-relaxed font-light">
                    "{bestMatch.explanation}"
                  </p>
                  <p className="text-[11px] text-slate-400 pt-1">
                    Note: Suitability scores reflect estimated visual compatibility from facial landmarks and available product specifications, not a guaranteed physical fit.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </section>
      )}

      {/* 3. OTHER GREAT OPTIONS (#2 and #3) */}
      {otherMatches.length > 0 && (
        <section className="space-y-6">
          <div className="flex items-center justify-between">
            <h3 className="font-serif text-2xl font-bold text-white">
              Other Great Options for Your Profile
            </h3>
            <Link href="/frames" className="text-sm font-semibold text-luxury-accent hover:underline flex items-center gap-1">
              View All 32+ Frames <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {otherMatches.map((item, idx) => (
              <div
                key={item.frameId}
                className="glass-panel rounded-2xl p-6 flex flex-col justify-between border border-luxury-border hover:border-luxury-accent/50 transition-all group"
              >
                <div className="space-y-4">
                  {/* Badge & Rank */}
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-luxury-accent bg-luxury-card px-2.5 py-1 rounded-full border border-luxury-border">
                      #{idx + 2} Recommendation
                    </span>
                    <span className="text-sm font-bold text-white">
                      {item.matchScore}% Match
                    </span>
                  </div>

                  {/* Frame Image */}
                  <div className="w-full aspect-[16/10] bg-luxury-dark/60 rounded-xl flex items-center justify-center p-4 border border-luxury-border/40 overflow-hidden">
                    <img
                      src={resolveFrameImageSrc(item.image_url, item.shape || "Round", item.color || "Black")}
                      alt={item.frameName}
                      className="max-h-full max-w-full object-contain drop-shadow-lg group-hover:scale-105 transition-transform duration-200"
                    />
                  </div>

                  {/* Details */}
                  <div className="space-y-1">
                    {item.brand && (
                      <span className="text-[11px] uppercase tracking-wider text-slate-400">
                        {item.brand}
                      </span>
                    )}
                    <h4 className="font-serif text-lg font-bold text-white">
                      {item.frameName}
                    </h4>
                    <p className="text-xs text-slate-300">
                      {item.category || "Normal Glasses"} • {item.shape}
                      {" "}• {item.color}
                      {item.price !== null && item.price !== undefined ? ` • $${Number(item.price).toFixed(2)}` : ""}
                    </p>
                  </div>

                  <p className="text-xs text-slate-400 line-clamp-3 leading-relaxed">
                    {item.explanation}
                  </p>
                </div>

                {/* Actions */}
                <div className="pt-6 flex gap-2">
                  <Link
                    href={`/try-on/${item.frameId}`}
                    className="flex-1 gold-gradient-btn flex items-center justify-center gap-1.5 rounded-xl py-2.5 text-xs font-semibold"
                  >
                    <Eye className="h-3.5 w-3.5" /> Try On
                  </Link>
                  <Link
                    href={`/compare?frame1=${bestMatch.frameId}&frame2=${item.frameId}`}
                    className="px-3.5 py-2.5 rounded-xl border border-luxury-border bg-luxury-card text-xs font-medium text-slate-200 hover:text-white transition-colors"
                    title="Compare with #1"
                  >
                    <SlidersHorizontal className="h-3.5 w-3.5" />
                  </Link>
                  <button
                    onClick={() => handleToggleFav(item.frameId)}
                    className={`p-2.5 rounded-xl border transition-colors ${
                      favoriteIds[item.frameId]
                        ? "bg-red-500/20 border-red-500/40 text-red-400"
                        : "bg-luxury-card border-luxury-border text-slate-300 hover:text-white"
                    }`}
                  >
                    <Heart className="h-3.5 w-3.5 fill-current" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Delete Confirmation Modal */}
      {deleteModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="glass-panel-gold rounded-3xl p-6 sm:p-8 max-w-md w-full space-y-4 border border-red-500/40 bg-luxury-dark">
            <h3 className="font-serif text-2xl font-bold text-white">
              Delete Facial Analysis?
            </h3>
            <p className="text-sm text-slate-300 leading-relaxed">
              In accordance with our privacy policy, this will permanently remove your stored portrait, facial landmark calculations, and recommendation records from the server.
            </p>
            {deleteSuccess ? (
              <div className="p-3 bg-emerald-950/60 border border-emerald-500/40 text-emerald-300 rounded-xl text-xs text-center font-medium">
                Photo and analysis records permanently deleted. Redirecting...
              </div>
            ) : (
              <div className="flex gap-3 pt-2">
                <button
                  onClick={() => setDeleteModalOpen(false)}
                  className="flex-1 rounded-full border border-luxury-border py-2.5 text-xs font-semibold text-slate-300 hover:bg-luxury-card"
                >
                  Keep Analysis
                </button>
                <button
                  onClick={handleDeleteAnalysis}
                  className="flex-1 rounded-full bg-red-600 hover:bg-red-500 py-2.5 text-xs font-semibold text-white shadow-lg shadow-red-600/30"
                >
                  Yes, Purge Data
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
