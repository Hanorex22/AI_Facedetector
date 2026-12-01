"use client";

import React from "react";
import { Loader2 } from "lucide-react";

interface LoadingStateProps {
  message?: string;
}

export function LoadingState({ message = "Analyzing facial structure..." }: LoadingStateProps) {
  return (
    <div className="flex flex-col items-center justify-center p-12 text-center text-white">
      <Loader2 className="w-10 h-10 text-amber-400 animate-spin mb-4" />
      <p className="text-sm font-semibold text-slate-300">{message}</p>
    </div>
  );
}
