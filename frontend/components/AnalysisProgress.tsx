"use client";

import React from "react";
import { Check, Loader2 } from "lucide-react";

export interface Stage {
  id: string;
  label: string;
  status: "pending" | "current" | "completed";
}

interface AnalysisProgressProps {
  stages: Stage[];
}

export function AnalysisProgress({ stages }: AnalysisProgressProps) {
  return (
    <div className="w-full max-w-md mx-auto bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-2xl text-white">
      <h3 className="text-lg font-bold mb-4 text-center">AI Facial Analysis Pipeline</h3>
      <div className="space-y-3">
        {stages.map((stage) => (
          <div key={stage.id} className="flex items-center justify-between p-3 rounded-xl bg-slate-800/50 border border-slate-800">
            <span className="text-sm font-medium">{stage.label}</span>
            {stage.status === "completed" && (
              <div className="w-6 h-6 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center">
                <Check className="w-4 h-4" />
              </div>
            )}
            {stage.status === "current" && (
              <div className="w-6 h-6 rounded-full bg-amber-500/20 text-amber-400 flex items-center justify-center">
                <Loader2 className="w-4 h-4 animate-spin" />
              </div>
            )}
            {stage.status === "pending" && (
              <div className="w-6 h-6 rounded-full bg-slate-800 text-slate-600 flex items-center justify-center text-xs">
                •
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
