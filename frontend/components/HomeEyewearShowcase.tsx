"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Eye, ArrowRight, Glasses } from "lucide-react";
import { getFrames } from "@/lib/api";
import { Frame } from "@/types";
import { resolveFrameImageSrc } from "@/lib/frameSvg";

export default function HomeEyewearShowcase() {
  const [frames, setFrames] = useState<Frame[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    getFrames({ sort_by: "newest", limit: 12 })
      .then((res) => {
        if (mounted) setFrames(res.items || []);
      })
      .catch(() => {
        if (mounted) setFrames([]);
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, []);

  return (
    <section className="w-full py-20 px-4 sm:px-6 lg:px-8 border-b border-luxury-border/40 bg-luxury-dark/60">
      <div className="mx-auto max-w-7xl space-y-10">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div className="space-y-2">
            <p className="text-xs uppercase tracking-widest text-luxury-accent font-semibold">
              Live Eyewear & Lens Catalog
            </p>
            <h2 className="font-serif text-3xl sm:text-4xl font-bold text-white">
              Featured Eyewear Collection
            </h2>
            <p className="text-slate-400 text-sm max-w-2xl">
              Explore our latest frames and lenses, synchronized live with the optical catalog and ready for virtual try-on.
            </p>
          </div>

          <Link
            href="/frames"
            className="inline-flex items-center gap-2 text-sm font-semibold text-luxury-accent hover:underline"
          >
            View All Frames <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        {loading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {[1, 2, 3, 4].map((i) => (
              <div
                key={i}
                className="glass-panel rounded-2xl p-5 border border-luxury-border h-64 animate-pulse"
              />
            ))}
          </div>
        ) : frames.length === 0 ? (
          <div className="glass-panel rounded-2xl p-10 border border-luxury-border text-center space-y-2">
            <Glasses className="h-8 w-8 text-slate-500 mx-auto" />
            <p className="text-sm text-slate-400">No eyewear products available right now.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {frames.slice(0, 8).map((frame) => (
              <div
                key={frame.id}
                className="glass-panel rounded-2xl p-5 flex flex-col justify-between border border-luxury-border hover:border-luxury-accent/60 transition-all group"
              >
                <div className="space-y-4">
                  <Link href={`/try-on/${frame.id}`}>
                    <div className="w-full aspect-[16/10] bg-luxury-dark/60 rounded-xl flex items-center justify-center p-4 border border-luxury-border/40 group-hover:bg-luxury-dark/90 transition-colors overflow-hidden">
                      <img
                        src={resolveFrameImageSrc(frame.image_url, frame.shape, frame.color)}
                        alt={frame.name}
                        className="max-h-full max-w-full object-contain drop-shadow-md group-hover:scale-105 transition-transform duration-200"
                      />
                    </div>
                  </Link>

                  <div className="space-y-1">
                    {frame.brand && (
                      <span className="text-[10px] uppercase tracking-wider text-luxury-accent font-semibold block">
                        {frame.brand}
                      </span>
                    )}
                    <h3 className="font-serif text-base font-bold text-white leading-tight">
                      {frame.name}
                    </h3>
                    <div className="text-xs text-slate-300 space-y-0.5">
                      <p>
                        Frame: <span className="text-white">{frame.shape}</span>
                        {" • "}
                        Lens: <span className="text-white">{frame.lens_shape || frame.shape}</span>
                      </p>
                      {frame.price !== null && frame.price !== undefined && (
                        <p className="text-luxury-accent font-semibold pt-0.5">
                          ${Number(frame.price).toFixed(2)}
                        </p>
                      )}
                    </div>
                  </div>
                </div>

                <div className="pt-4">
                  <Link
                    href={`/try-on/${frame.id}`}
                    className="w-full gold-gradient-btn flex items-center justify-center gap-1.5 rounded-xl py-2.5 text-xs font-semibold"
                  >
                    <Eye className="h-3.5 w-3.5" /> Try On
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
