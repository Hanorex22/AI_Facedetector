"use client";

import React from "react";
import Link from "next/link";
import { Sparkles, ArrowRight, Heart } from "lucide-react";

export interface FrameData {
  id: string;
  name: string;
  brand: string;
  shape: string;
  color: string;
  size: string;
  price: number;
  image_url: string;
  tryon_asset_url?: string;
  matchScore?: number;
}

interface FrameCardProps {
  frame: FrameData;
  onTryOn?: (id: string) => void;
  onFavorite?: (id: string) => void;
  isFavorited?: boolean;
}

export function FrameCard({ frame, onTryOn, onFavorite, isFavorited }: FrameCardProps) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden hover:border-slate-700 transition-all shadow-xl group flex flex-col justify-between">
      <div>
        <div className="relative h-56 bg-slate-950/80 p-6 flex items-center justify-center overflow-hidden">
          {frame.matchScore !== undefined && (
            <div className="absolute top-4 left-4 bg-amber-400 text-slate-950 font-black px-3 py-1 rounded-full text-xs flex items-center gap-1 shadow-md z-10">
              <Sparkles className="w-3.5 h-3.5" /> {frame.matchScore}% MATCH
            </div>
          )}
          {onFavorite && (
            <button
              onClick={() => onFavorite(frame.id)}
              className={`absolute top-4 right-4 p-2 rounded-full transition-colors z-10 ${
                isFavorited ? "bg-rose-500 text-white" : "bg-slate-900/80 text-slate-400 hover:text-white"
              }`}
            >
              <Heart className="w-4 h-4" fill={isFavorited ? "currentColor" : "none"} />
            </button>
          )}
          <img
            src={frame.image_url}
            alt={frame.name}
            className="max-h-full max-w-full object-contain group-hover:scale-105 transition-transform duration-300"
          />
        </div>
        <div className="p-5">
          <span className="text-xs uppercase tracking-widest text-amber-400 font-bold">{frame.brand}</span>
          <h3 className="text-lg font-bold text-white mb-1 group-hover:text-amber-300 transition-colors">{frame.name}</h3>
          <div className="flex gap-2 text-xs text-slate-400 mb-3">
            <span>{frame.shape}</span> • <span>{frame.color}</span> • <span>{frame.size}</span>
          </div>
          <p className="text-xl font-bold text-white">${frame.price.toFixed(2)}</p>
        </div>
      </div>
      <div className="p-5 pt-0 grid grid-cols-2 gap-3">
        <Link
          href={`/try-on/${frame.id}`}
          className="w-full text-center px-4 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-bold rounded-xl text-xs flex items-center justify-center gap-1.5"
        >
          Try On
        </Link>
        <Link
          href={`/frames/${frame.id}`}
          className="w-full text-center px-4 py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold rounded-xl text-xs flex items-center justify-center gap-1"
        >
          Details <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>
    </div>
  );
}
