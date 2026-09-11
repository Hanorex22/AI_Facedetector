"use client";

import { useEffect, useState, Suspense } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  SlidersHorizontal,
  Crown,
  Eye,
  Trash2,
  Plus,
  ArrowRight,
  CheckCircle2,
  XCircle,
  Glasses
} from "lucide-react";
import { getFrames, compareFrames } from "@/lib/api";
import { useSession } from "@/hooks/useSession";
import { Frame } from "@/types";
import { getFrameSvgDataUri, getColorHex } from "@/lib/frameSvg";

function CompareContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const { sessionId, activeAnalysisId } = useSession();

  const [availableFrames, setAvailableFrames] = useState<Frame[]>([]);
  const [comparedFrames, setComparedFrames] = useState<any[]>([]);
  const [bestMatchId, setBestMatchId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [addModalOpen, setAddModalOpen] = useState(false);

  useEffect(() => {
    async function init() {
      try {
        setLoading(true);
        const catalog = await getFrames({ limit: 50 });
        setAvailableFrames(catalog.items);

        // Frame IDs from query params or default top 2
        const f1 = searchParams.get("frame1");
        const f2 = searchParams.get("frame2");
        const f3 = searchParams.get("frame3");

        let idsToCompare: string[] = [];
        if (f1) idsToCompare.push(f1);
        if (f2) idsToCompare.push(f2);
        if (f3) idsToCompare.push(f3);

        if (idsToCompare.length === 0 && catalog.items.length >= 2) {
          idsToCompare = [catalog.items[0].id, catalog.items[1].id];
        }

        if (idsToCompare.length > 0) {
          const res = await compareFrames(sessionId, idsToCompare, activeAnalysisId || undefined);
          setComparedFrames(res.frames || []);
          setBestMatchId(res.bestOverallMatchId);
        }
      } catch (err) {
        console.error("Failed to load comparison:", err);
      } finally {
        setLoading(false);
      }
    }
    init();
  }, [searchParams, sessionId, activeAnalysisId]);

  const removeFrame = async (frameId: string) => {
    const updated = comparedFrames.filter((f) => f.id !== frameId);
    setComparedFrames(updated);
    if (updated.length > 0) {
      const res = await compareFrames(
        sessionId,
        updated.map((f) => f.id),
        activeAnalysisId || undefined
      );
      setBestMatchId(res.bestOverallMatchId);
    } else {
      setBestMatchId(null);
    }
  };

  const addFrameToCompare = async (frameId: string) => {
    if (comparedFrames.some((f) => f.id === frameId)) {
      setAddModalOpen(false);
      return;
    }
    if (comparedFrames.length >= 3) {
      alert("You can compare a maximum of 3 frames at a time.");
      setAddModalOpen(false);
      return;
    }

    const newIds = [...comparedFrames.map((f) => f.id), frameId];
    setLoading(true);
    setAddModalOpen(false);
    try {
      const res = await compareFrames(sessionId, newIds, activeAnalysisId || undefined);
      setComparedFrames(res.frames || []);
      setBestMatchId(res.bestOverallMatchId);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8 space-y-10">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between border-b border-luxury-border/60 pb-6 gap-4">
        <div className="space-y-2">
          <div className="inline-flex items-center gap-2 rounded-full border border-luxury-accent/30 bg-luxury-card px-3 py-1 text-xs font-semibold text-luxury-goldLight">
            <SlidersHorizontal className="h-3.5 w-3.5 text-luxury-accent" />
            <span>Multi-Frame Optical Matrix</span>
          </div>
          <h1 className="font-serif text-3xl sm:text-5xl font-bold text-white">
            Compare Spectacle Frames
          </h1>
          <p className="text-sm text-slate-300 font-light">
            Side-by-side evaluation of up to 3 candidate frames against your facial profile.
          </p>
        </div>

        {comparedFrames.length < 3 && (
          <button
            onClick={() => setAddModalOpen(true)}
            className="gold-gradient-btn flex items-center gap-2 rounded-full px-5 py-2.5 text-xs font-semibold shadow-lg shadow-luxury-accent/20"
          >
            <Plus className="h-4 w-4" />
            Add Frame to Compare
          </button>
        )}
      </div>

      {loading ? (
        <div className="min-h-[50vh] flex flex-col items-center justify-center p-6 space-y-4">
          <div className="h-12 w-12 rounded-full border-4 border-luxury-accent/20 border-t-luxury-accent animate-spin" />
          <p className="text-sm text-slate-300 font-serif">Calculating attribute comparison matrix...</p>
        </div>
      ) : comparedFrames.length === 0 ? (
        <div className="min-h-[50vh] flex flex-col items-center justify-center p-8 text-center space-y-4 max-w-md mx-auto">
          <Glasses className="h-12 w-12 text-luxury-accent" />
          <h3 className="font-serif text-2xl font-bold text-white">No Frames Selected</h3>
          <p className="text-sm text-slate-400">Select frames from our catalog to compare their aesthetic fit.</p>
          <button
            onClick={() => setAddModalOpen(true)}
            className="gold-gradient-btn rounded-full px-6 py-2.5 text-xs font-semibold"
          >
            Select Frames
          </button>
        </div>
      ) : (
        /* COMPARISON MATRIX GRID */
        <div className="overflow-x-auto pb-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 min-w-[700px]">
            {comparedFrames.map((frame) => {
              const isBest = frame.id === bestMatchId;
              return (
                <div
                  key={frame.id}
                  className={`rounded-3xl p-6 flex flex-col justify-between transition-all ${
                    isBest
                      ? "glass-panel-gold border-2 border-luxury-accent/80 shadow-xl shadow-luxury-accent/15"
                      : "glass-panel border border-luxury-border"
                  }`}
                >
                  <div className="space-y-6">
                    {/* Header: Best Badge & Remove Button */}
                    <div className="flex items-center justify-between h-8">
                      {isBest ? (
                        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-luxury-accent text-luxury-dark text-xs font-bold tracking-wider uppercase shadow-md shadow-luxury-accent/30">
                          <Crown className="h-3.5 w-3.5" /> Best Overall Match
                        </span>
                      ) : (
                        <span className="text-xs text-slate-400 font-medium uppercase tracking-wider">
                          Candidate
                        </span>
                      )}

                      <button
                        onClick={() => removeFrame(frame.id)}
                        className="p-1.5 rounded-full text-slate-400 hover:text-red-400 hover:bg-luxury-card transition-colors"
                        title="Remove frame"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>

                    {/* Frame Visual */}
                    <div className="w-full aspect-[16/10] bg-luxury-dark/70 rounded-2xl flex items-center justify-center p-6 border border-luxury-border/60">
                      <img
                        src={getFrameSvgDataUri(frame.shape, getColorHex(frame.color))}
                        alt={frame.name}
                        className="w-full max-w-[220px] h-auto drop-shadow-xl"
                      />
                    </div>

                    {/* Title & Brand */}
                    <div className="space-y-1 text-center">
                      <span className="text-xs uppercase tracking-wider text-slate-400">{frame.brand}</span>
                      <h3 className="font-serif text-xl font-bold text-white">{frame.name}</h3>
                      <p className="text-sm font-bold text-luxury-accent">${frame.price}</p>
                    </div>

                    {/* AI Match Score */}
                    <div className="bg-luxury-dark/80 rounded-2xl p-4 border border-luxury-border/60 text-center space-y-1">
                      <span className="text-xs uppercase tracking-wider text-slate-400">AI Compatibility</span>
                      <div className="text-3xl font-bold text-white">{frame.matchScore}%</div>
                      <p className="text-[11px] text-slate-400 italic">
                        "{frame.explanation?.slice(0, 95)}..."
                      </p>
                    </div>

                    {/* Attribute Breakdown Table */}
                    <div className="space-y-2.5 text-xs">
                      <div className="flex justify-between py-1.5 border-b border-luxury-border/40">
                        <span className="text-slate-400">Silhouette Shape</span>
                        <span className="font-semibold text-white">{frame.shape}</span>
                      </div>
                      <div className="flex justify-between py-1.5 border-b border-luxury-border/40">
                        <span className="text-slate-400">Color Tone</span>
                        <span className="font-semibold text-white">{frame.color}</span>
                      </div>
                      <div className="flex justify-between py-1.5 border-b border-luxury-border/40">
                        <span className="text-slate-400">Optical Sizing</span>
                        <span className="font-semibold text-white">{frame.size}</span>
                      </div>
                      <div className="flex justify-between py-1.5 border-b border-luxury-border/40">
                        <span className="text-slate-400">Frame Material</span>
                        <span className="font-semibold text-white">{frame.material}</span>
                      </div>
                      <div className="flex justify-between py-1.5 border-b border-luxury-border/40">
                        <span className="text-slate-400">Styling Category</span>
                        <span className="font-semibold text-white">{frame.style}</span>
                      </div>
                      <div className="flex justify-between py-1.5 border-b border-luxury-border/40">
                        <span className="text-slate-400">Face Shape Score</span>
                        <span className="font-bold text-emerald-400">{frame.breakdown?.faceShape || 90}%</span>
                      </div>
                      <div className="flex justify-between py-1.5 border-b border-luxury-border/40">
                        <span className="text-slate-400">Undertone Harmony</span>
                        <span className="font-bold text-emerald-400">{frame.breakdown?.skinTone || 88}%</span>
                      </div>
                    </div>
                  </div>

                  {/* Action Link */}
                  <div className="pt-6">
                    <Link
                      href={`/try-on/${frame.id}`}
                      className="gold-gradient-btn flex w-full items-center justify-center gap-2 rounded-xl py-3 text-xs font-semibold"
                    >
                      <Eye className="h-4 w-4" /> Try On This Frame
                    </Link>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Add Frame Modal */}
      {addModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="glass-panel rounded-3xl p-6 sm:p-8 max-w-2xl w-full max-h-[80vh] flex flex-col space-y-4 border border-luxury-border bg-luxury-dark">
            <div className="flex items-center justify-between border-b border-luxury-border pb-4">
              <h3 className="font-serif text-xl font-bold text-white">Select Frame to Compare</h3>
              <button onClick={() => setAddModalOpen(false)} className="text-slate-400 hover:text-white">
                ✕
              </button>
            </div>

            <div className="overflow-y-auto space-y-3 pr-2 flex-1">
              {availableFrames.map((f) => (
                <div
                  key={f.id}
                  onClick={() => addFrameToCompare(f.id)}
                  className="p-3.5 rounded-xl border border-luxury-border bg-luxury-card hover:border-luxury-accent cursor-pointer flex items-center justify-between transition-colors"
                >
                  <div className="flex items-center gap-4">
                    <div className="w-14 h-9 bg-luxury-dark rounded-lg flex items-center justify-center p-1 border border-luxury-border/60">
                      <img src={getFrameSvgDataUri(f.shape, getColorHex(f.color))} alt={f.name} className="w-full h-auto" />
                    </div>
                    <div>
                      <h4 className="text-sm font-semibold text-white">{f.name}</h4>
                      <p className="text-xs text-slate-400">{f.brand} • {f.shape} • {f.color}</p>
                    </div>
                  </div>
                  <span className="text-xs font-bold text-luxury-accent">${f.price}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function ComparePage() {
  return (
    <Suspense fallback={<div className="min-h-[60vh] flex items-center justify-center text-slate-400 font-serif">Loading Frame Comparison...</div>}>
      <CompareContent />
    </Suspense>
  );
}

