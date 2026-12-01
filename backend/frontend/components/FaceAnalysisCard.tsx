"use client";

import React from "react";

interface FaceAnalysisCardProps {
  title: string;
  value: string;
  confidence?: number;
  subtitle?: string;
  badgeColor?: string;
  children?: React.ReactNode;
}

export function FaceAnalysisCard({
  title,
  value,
  confidence,
  subtitle,
  badgeColor = "bg-amber-400 text-slate-950",
  children
}: FaceAnalysisCardProps) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl flex flex-col justify-between">
      <div>
        <div className="flex justify-between items-start mb-2">
          <span className="text-xs uppercase tracking-widest text-slate-400 font-semibold">{title}</span>
          {confidence !== undefined && (
            <span className={`text-xs px-2.5 py-1 font-bold rounded-full ${badgeColor}`}>
              {Math.round(confidence * 100)}% Confidence
            </span>
          )}
        </div>
        <h3 className="text-2xl font-bold text-white mb-1">{value}</h3>
        {subtitle && <p className="text-sm text-slate-400 leading-relaxed mb-4">{subtitle}</p>}
      </div>
      {children && <div className="mt-4 pt-4 border-t border-slate-800">{children}</div>}
    </div>
  );
}
