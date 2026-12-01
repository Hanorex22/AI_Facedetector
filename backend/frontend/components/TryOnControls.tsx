"use client";

import React from "react";
import { ZoomIn, ZoomOut, Move, RotateCw, Save, RefreshCw } from "lucide-react";

interface TryOnControlsProps {
  scale: number;
  offsetX: number;
  offsetY: number;
  rotationDeg: number;
  onChange: (adjustments: { scale: number; offsetX: number; offsetY: number; rotationDeg: number }) => void;
  onReset: () => void;
  onSave?: () => void;
}

export function TryOnControls({
  scale,
  offsetX,
  offsetY,
  rotationDeg,
  onChange,
  onReset,
  onSave
}: TryOnControlsProps) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 text-white shadow-xl space-y-4">
      <div className="flex justify-between items-center border-b border-slate-800 pb-3">
        <h4 className="font-bold text-sm uppercase tracking-wider text-amber-400">Frame Fit Calibration</h4>
        <button onClick={onReset} className="text-xs text-slate-400 hover:text-white flex items-center gap-1">
          <RefreshCw className="w-3 h-3" /> Reset
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        <div>
          <label className="text-slate-400 font-semibold mb-1 block">Size Scale ({Math.round(scale * 100)}%)</label>
          <input
            type="range"
            min="0.7"
            max="1.4"
            step="0.02"
            value={scale}
            onChange={(e) => onChange({ scale: parseFloat(e.target.value), offsetX, offsetY, rotationDeg })}
            className="w-full accent-amber-400"
          />
        </div>

        <div>
          <label className="text-slate-400 font-semibold mb-1 block">Vertical Position ({offsetY}px)</label>
          <input
            type="range"
            min="-60"
            max="60"
            step="1"
            value={offsetY}
            onChange={(e) => onChange({ scale, offsetX, offsetY: parseInt(e.target.value), rotationDeg })}
            className="w-full accent-amber-400"
          />
        </div>

        <div>
          <label className="text-slate-400 font-semibold mb-1 block">Horizontal Position ({offsetX}px)</label>
          <input
            type="range"
            min="-60"
            max="60"
            step="1"
            value={offsetX}
            onChange={(e) => onChange({ scale, offsetX: parseInt(e.target.value), offsetY, rotationDeg })}
            className="w-full accent-amber-400"
          />
        </div>
      </div>

      {onSave && (
        <button
          onClick={onSave}
          className="w-full py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-bold rounded-xl text-xs flex items-center justify-center gap-2 shadow-md mt-2"
        >
          <Save className="w-4 h-4" /> Save Calibrated Snapshot
        </button>
      )}
    </div>
  );
}
