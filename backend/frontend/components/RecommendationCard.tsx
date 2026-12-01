"use client";

import React from "react";
import Link from "next/link";
import { Sparkles, Camera, Layers, CheckCircle } from "lucide-react";

export interface RecommendationCardProps {
  frameId: string;
  frameName: string;
  brand: string;
  matchScore: number;
  explanation: string;
  imageUrl: string;
  reasons?: string[];
}

export function RecommendationCard({
  frameId,
  frameName,
  brand,
  matchScore,
  explanation,
  imageUrl,
  reasons
}: RecommendationCardProps) {
  return (
    <div className="bg-slate-900 border border-amber-400/40 rounded-3xl p-8 shadow-2xl text-white relative overflow-hidden">
      <div className="absolute top-0 right-0 bg-amber-400 text-slate-950 font-black px-6 py-2 rounded-bl-2xl text-sm flex items-center gap-1.5 shadow-md">
        <Sparkles className="w-4 h-4" /> {matchScore}% AI MATCH
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
        <div className="lg:col-span-5 bg-slate-950/80 p-8 rounded-2xl flex items-center justify-center min-h-[260px] border border-slate-800">
          <img src={imageUrl} alt={frameName} className="max-h-56 object-contain" />
        </div>

        <div className="lg:col-span-7 flex flex-col justify-between">
          <div>
            <span className="text-xs uppercase tracking-widest text-amber-400 font-bold">{brand}</span>
            <h2 className="text-3xl font-black mb-3">{frameName}</h2>
            <p className="text-slate-300 leading-relaxed text-sm mb-6 bg-slate-800/40 p-4 rounded-xl border border-slate-800">
              "{explanation}"
            </p>
            {reasons && reasons.length > 0 && (
              <div className="space-y-2 mb-8">
                <h4 className="text-xs uppercase tracking-widest text-slate-400 font-bold">Why it suits you:</h4>
                {reasons.map((r, i) => (
                  <div key={i} className="flex items-center gap-2 text-xs text-slate-300">
                    <CheckCircle className="w-3.5 h-3.5 text-emerald-400 flex-shrink-0" />
                    <span>{r}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="flex flex-wrap gap-4">
            <Link
              href={`/try-on/${frameId}`}
              className="px-8 py-3.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-bold rounded-xl flex items-center gap-2 shadow-lg"
            >
              <Camera className="w-5 h-5" /> Try On Virtually
            </Link>
            <Link
              href={`/compare?frameIds=${frameId}`}
              className="px-6 py-3.5 bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold rounded-xl flex items-center gap-2 border border-slate-700"
            >
              <Layers className="w-4 h-4" /> Compare
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
