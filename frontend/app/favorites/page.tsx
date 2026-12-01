"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Heart, Glasses, Eye, SlidersHorizontal, Trash2, ArrowRight } from "lucide-react";
import { getFavorites, toggleFavorite } from "@/lib/api";
import { useSession } from "@/hooks/useSession";
import { getFrameSvgDataUri, getColorHex } from "@/lib/frameSvg";

export default function FavoritesPage() {
  const { sessionId } = useSession();
  const [favorites, setFavorites] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadFavs() {
      if (!sessionId) return;
      try {
        setLoading(true);
        const data = await getFavorites(sessionId);
        setFavorites(data);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    }
    loadFavs();
  }, [sessionId]);

  const handleRemove = async (frameId: string) => {
    try {
      await toggleFavorite(sessionId, frameId);
      setFavorites((prev) => prev.filter((f) => f.frameId !== frameId));
    } catch (e) {}
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8 space-y-8">
      <div className="border-b border-luxury-border/60 pb-6 space-y-2">
        <div className="inline-flex items-center gap-2 rounded-full border border-luxury-accent/30 bg-luxury-card px-3 py-1 text-xs font-semibold text-luxury-goldLight">
          <Heart className="h-3.5 w-3.5 text-luxury-accent fill-current" />
          <span>Personal Wishlist</span>
        </div>
        <h1 className="font-serif text-3xl sm:text-5xl font-bold text-white">
          Saved Favorites
        </h1>
        <p className="text-sm text-slate-300 font-light">
          Frames you've curated during your session for virtual try-on and comparison.
        </p>
      </div>

      {loading ? (
        <div className="min-h-[40vh] flex flex-col items-center justify-center p-8 space-y-3">
          <div className="h-10 w-10 rounded-full border-4 border-luxury-accent/20 border-t-luxury-accent animate-spin" />
          <p className="text-xs text-slate-400">Loading saved favorites...</p>
        </div>
      ) : favorites.length === 0 ? (
        <div className="min-h-[40vh] flex flex-col items-center justify-center p-8 text-center space-y-4 max-w-md mx-auto">
          <Heart className="h-14 w-14 text-slate-600" />
          <h3 className="font-serif text-2xl font-bold text-white">Your Wishlist is Empty</h3>
          <p className="text-xs text-slate-400 leading-relaxed">
            As you explore recommendations and the frame catalog, click the heart icon on any frame to save it here.
          </p>
          <Link href="/frames" className="gold-gradient-btn rounded-full px-6 py-2.5 text-xs font-semibold">
            Browse Frames
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
          {favorites.map((item) => (
            <div
              key={item.frameId}
              className="glass-panel rounded-2xl p-5 flex flex-col justify-between border border-luxury-border hover:border-luxury-accent/60 transition-all group"
            >
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] uppercase font-bold tracking-wider text-slate-400">
                    {item.brand}
                  </span>
                  <button
                    onClick={() => handleRemove(item.frameId)}
                    className="p-1.5 rounded-lg text-slate-400 hover:text-red-400 hover:bg-luxury-card transition-colors"
                    title="Remove from favorites"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>

                <div className="w-full aspect-[16/10] bg-luxury-dark/60 rounded-xl flex items-center justify-center p-6 border border-luxury-border/40">
                  <img
                    src={getFrameSvgDataUri(item.shape || "Round", getColorHex(item.color || "Black"))}
                    alt={item.name}
                    className="w-full max-w-[190px] h-auto drop-shadow-md group-hover:scale-105 transition-transform duration-200"
                  />
                </div>

                <div>
                  <h3 className="font-serif text-base font-bold text-white leading-tight">
                    {item.name}
                  </h3>
                  <p className="text-xs text-slate-300">
                    {item.shape} • {item.color} • <span className="text-luxury-accent font-semibold">${item.price}</span>
                  </p>
                </div>
              </div>

              <div className="pt-5 flex items-center gap-2">
                <Link
                  href={`/try-on/${item.frameId}`}
                  className="flex-1 gold-gradient-btn flex items-center justify-center gap-1.5 rounded-xl py-2.5 text-xs font-semibold"
                >
                  <Eye className="h-3.5 w-3.5" /> Try On
                </Link>
                <Link
                  href={`/compare?frame1=${item.frameId}`}
                  className="p-2.5 rounded-xl border border-luxury-border bg-luxury-card text-slate-300 hover:text-white"
                  title="Compare"
                >
                  <SlidersHorizontal className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
