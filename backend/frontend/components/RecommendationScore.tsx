"use client";

import React from "react";

interface RecommendationScoreProps {
  score: number;
  breakdown?: Record<string, number>;
}

export function RecommendationScore({ score, breakdown }: RecommendationScoreProps) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 text-white shadow-xl">
      <div className="flex items-center justify-between mb-4">
        <div>
          <span className="text-xs uppercase tracking-widest text-slate-400 font-bold">Overall AI Match</span>
          <h2 className="text-4xl font-black text-amber-400">{score}%</h2>
        </div>
        <div className="w-16 h-16 rounded-full border-4 border-amber-400 flex items-center justify-center font-black text-lg bg-amber-400/10">
          {score}%
        </div>
      </div>
      {breakdown && (
        <div className="space-y-2 mt-4 pt-4 border-t border-slate-800 text-xs">
          {Object.entries(breakdown).map(([key, val]) => (
            <div key={key} className="flex justify-between items-center">
              <span className="capitalize text-slate-400">{key.replace(/([A-Z])/g, " $1")}</span>
              <span className="font-bold text-slate-200">{val}%</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
