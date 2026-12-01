"use client";

import React from "react";
import { FaceAnalysisCard } from "./FaceAnalysisCard";

interface ContrastCardProps {
  contrast: string;
  confidence?: number;
}

export function ContrastCard({ contrast, confidence }: ContrastCardProps) {
  return (
    <FaceAnalysisCard
      title="Facial Feature Contrast"
      value={`${contrast} CONTRAST`}
      confidence={confidence}
      subtitle={
        contrast === "HIGH"
          ? "Bold dark tortoise, deep black & strong metallic finishes"
          : contrast === "MEDIUM"
          ? "Balanced tortoise, gunmetal & classic warm tones"
          : "Soft champagne, crystal clear & ultra-thin wire profiles"
      }
    />
  );
}
