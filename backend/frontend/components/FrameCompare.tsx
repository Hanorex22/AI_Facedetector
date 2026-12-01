"use client";

import React from "react";
import { Sparkles, Trophy } from "lucide-react";
import { FrameData } from "./FrameCard";

interface FrameCompareProps {
  frames: FrameData[];
  bestMatchId?: string;
}

export function FrameCompare({ frames, bestMatchId }: FrameCompareProps) {
  if (frames.length === 0) {
    return (
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-12 text-center text-slate-400">
        No frames selected for comparison. Please select up to 3 frames from catalog or recommendations.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-2xl">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {frames.map((frame) => {
          const isBest = bestMatchId === frame.id || (frames.length > 0 && frame.id === frames[0].id);
          return (
            <div
              key={frame.id}
              className={`bg-slate-950 border rounded-2xl p-6 flex flex-col justify-between relative ${
                isBest ? "border-amber-400 shadow-[0_0_30px_rgba(251,191,36,0.15)]" : "border-slate-800"
              }`}
            >
              {isBest && (
                <div className="absolute -top-3 left-1/2 -translate-x-1/2 bg-amber-400 text-slate-950 text-xs font-black px-4 py-1 rounded-full uppercase tracking-wider flex items-center gap-1 shadow-md">
                  <Trophy className="w-3.5 h-3.5" /> Best Overall Match
                </div>
              )}
              <div>
                <div className="h-44 bg-slate-900/60 rounded-xl p-4 flex items-center justify-center mb-4 border border-slate-800">
                  <img src={frame.image_url} alt={frame.name} className="max-h-full object-contain" />
                </div>
                <span className="text-xs uppercase tracking-widest text-amber-400 font-bold">{frame.brand}</span>
                <h3 className="text-lg font-bold text-white mb-2">{frame.name}</h3>

                {frame.matchScore !== undefined && (
                  <div className="mb-4 bg-slate-900 p-3 rounded-xl border border-slate-800 flex justify-between items-center">
                    <span className="text-xs text-slate-400 font-semibold">AI Match Score</span>
                    <span className="text-lg font-black text-amber-400">{frame.matchScore}%</span>
                  </div>
                )}

                <div className="space-y-2 text-xs divide-y divide-slate-800/60">
                  <div className="pt-2 flex justify-between"><span className="text-slate-400">Shape</span><span className="font-semibold text-white">{frame.shape}</span></div>
                  <div className="pt-2 flex justify-between"><span className="text-slate-400">Color</span><span className="font-semibold text-white">{frame.color}</span></div>
                  <div className="pt-2 flex justify-between"><span className="text-slate-400">Size</span><span className="font-semibold text-white">{frame.size}</span></div>
                  <div className="pt-2 flex justify-between"><span className="text-slate-400">Price</span><span className="font-bold text-white">${frame.price.toFixed(2)}</span></div>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
