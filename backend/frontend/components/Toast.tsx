"use client";

import React from "react";
import { CheckCircle2, AlertCircle, Info, X } from "lucide-react";

interface ToastProps {
  message: string;
  type?: "success" | "error" | "info";
  onClose?: () => void;
}

export function Toast({ message, type = "success", onClose }: ToastProps) {
  const isSuccess = type === "success";
  const isError = type === "error";

  return (
    <div className={`fixed bottom-6 right-6 z-50 flex items-center gap-3 px-5 py-3.5 rounded-2xl shadow-2xl border text-xs font-semibold ${
      isSuccess
        ? "bg-slate-900 border-emerald-500/40 text-emerald-300"
        : isError
        ? "bg-slate-900 border-rose-500/40 text-rose-300"
        : "bg-slate-900 border-amber-500/40 text-amber-300"
    }`}>
      {isSuccess && <CheckCircle2 className="w-4 h-4 text-emerald-400" />}
      {isError && <AlertCircle className="w-4 h-4 text-rose-400" />}
      {!isSuccess && !isError && <Info className="w-4 h-4 text-amber-400" />}
      <span>{message}</span>
      {onClose && (
        <button onClick={onClose} className="ml-2 text-slate-500 hover:text-white">
          <X className="w-3.5 h-3.5" />
        </button>
      )}
    </div>
  );
}
