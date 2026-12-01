"use client";

import React from "react";
import { CheckCircle2, Sun, Eye, UserCheck } from "lucide-react";

export function FaceGuide() {
  const instructions = [
    { icon: UserCheck, title: "Look Directly Ahead", desc: "Keep your face level and face the camera straight on." },
    { icon: Eye, title: "Uncover Eyes & Brows", desc: "Remove sunglasses, hats, or heavy hair blocking your eyes." },
    { icon: Sun, title: "Ensure Good Lighting", desc: "Use bright, even front lighting without heavy shadows." }
  ];

  return (
    <div className="bg-slate-900/80 backdrop-blur border border-slate-800 rounded-2xl p-6 max-w-xl mx-auto text-white shadow-xl">
      <h4 className="text-xs uppercase tracking-widest text-amber-400 font-bold mb-4">Face Scan Guidelines</h4>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {instructions.map((item, idx) => {
          const IconComponent = item.icon;
          return (
            <div key={idx} className="bg-slate-800/60 p-4 rounded-xl border border-slate-800/80 flex flex-col items-center text-center">
              <IconComponent className="w-6 h-6 text-amber-400 mb-2" />
              <h5 className="font-semibold text-sm mb-1">{item.title}</h5>
              <p className="text-xs text-slate-400 leading-relaxed">{item.desc}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
