"use client";

import React from "react";
import { Filter, RotateCcw } from "lucide-react";

interface FrameFilterProps {
  categories: {
    shapes?: string[];
    colors?: string[];
    sizes?: string[];
    brands?: string[];
    styles?: string[];
  };
  selectedShape?: string;
  selectedColor?: string;
  selectedSize?: string;
  selectedBrand?: string;
  selectedStyle?: string;
  onFilterChange: (key: string, value: string) => void;
  onReset: () => void;
}

export function FrameFilter({
  categories,
  selectedShape,
  selectedColor,
  selectedSize,
  selectedBrand,
  selectedStyle,
  onFilterChange,
  onReset
}: FrameFilterProps) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 text-white shadow-xl space-y-6">
      <div className="flex items-center justify-between border-b border-slate-800 pb-4">
        <h3 className="font-bold text-sm flex items-center gap-2">
          <Filter className="w-4 h-4 text-amber-400" /> Filter Frames
        </h3>
        <button onClick={onReset} className="text-xs text-amber-400 hover:underline flex items-center gap-1">
          <RotateCcw className="w-3 h-3" /> Reset
        </button>
      </div>

      {categories.shapes && (
        <div>
          <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider block mb-2">Shape</label>
          <select
            value={selectedShape || ""}
            onChange={(e) => onFilterChange("shape", e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-amber-400"
          >
            <option value="">All Shapes</option>
            {categories.shapes.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>
      )}

      {categories.colors && (
        <div>
          <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider block mb-2">Color Family</label>
          <select
            value={selectedColor || ""}
            onChange={(e) => onFilterChange("color_family", e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-amber-400"
          >
            <option value="">All Colors</option>
            {categories.colors.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>
      )}

      {categories.sizes && (
        <div>
          <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider block mb-2">Frame Size</label>
          <select
            value={selectedSize || ""}
            onChange={(e) => onFilterChange("size", e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-amber-400"
          >
            <option value="">All Sizes</option>
            {categories.sizes.map((sz) => (
              <option key={sz} value={sz}>{sz}</option>
            ))}
          </select>
        </div>
      )}
    </div>
  );
}
