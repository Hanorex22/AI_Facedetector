"use client";

import React from "react";
import { FaceAnalysisCard } from "./FaceAnalysisCard";

interface SkinToneCardProps {
  skinTone: string;
  undertone: string;
  confidence?: number;
}

export function SkinToneCard({ skinTone, undertone, confidence }: SkinToneCardProps) {
  return (
    <FaceAnalysisCard
      title="Skin Complexion & Undertone"
      value={`${skinTone} (${undertone})`}
      confidence={confidence}
      subtitle={`Aesthetic recommendation guide: ${undertone === "WARM" ? "Gold, Havana Tortoise, Bronze" : undertone === "COOL" ? "Silver, Gunmetal, Jet Black" : "Versatile Metals & Translucents"}.`}
    />
  );
}
