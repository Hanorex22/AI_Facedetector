"use client";

import React from "react";
import { FaceAnalysisCard } from "./FaceAnalysisCard";

interface EyebrowCardProps {
  shape: string;
  thickness: string;
  confidence?: number;
}

export function EyebrowCard({ shape, thickness, confidence }: EyebrowCardProps) {
  return (
    <FaceAnalysisCard
      title="Eyebrow Structure"
      value={shape}
      confidence={confidence}
      subtitle={`Density profile: ${thickness}. Eyebrow contours frame top frame line.`}
    />
  );
}
