"use client";

import React from "react";
import { FaceAnalysisCard } from "./FaceAnalysisCard";

interface FaceShapeCardProps {
  primaryShape: string;
  confidence: number;
  secondaryShape?: string;
  scores?: Record<string, number>;
}

export function FaceShapeCard({ primaryShape, confidence, secondaryShape, scores }: FaceShapeCardProps) {
  return (
    <FaceAnalysisCard
      title="Face Shape"
      value={primaryShape}
      confidence={confidence}
      subtitle={secondaryShape ? `Secondary tendencies towards ${secondaryShape}` : "Balanced facial structure profile"}
    >
      {scores && (
        <div className="space-y-2">
          {Object.entries(scores)
            .sort(([, a], [, b]) => b - a)
            .slice(0, 3)
            .map(([shape, score]) => (
              <div key={shape} className="flex justify-between items-center text-xs">
                <span className="capitalize text-slate-300">{shape}</span>
                <div className="w-24 bg-slate-800 h-2 rounded-full overflow-hidden ml-2">
                  <div className="bg-amber-400 h-full rounded-full" style={{ width: `${Math.round(score * 100)}%` }} />
                </div>
              </div>
            ))}
        </div>
      )}
    </FaceAnalysisCard>
  );
}
