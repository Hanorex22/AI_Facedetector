"use client";

import React, { useState } from "react";
import { Heart } from "lucide-react";

interface FavoriteButtonProps {
  frameId: string;
  initialFavorited?: boolean;
  onToggle?: (isFav: boolean) => void;
}

export function FavoriteButton({ frameId, initialFavorited = false, onToggle }: FavoriteButtonProps) {
  const [isFav, setIsFav] = useState(initialFavorited);

  const handleClick = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    const next = !isFav;
    setIsFav(next);
    if (onToggle) onToggle(next);
  };

  return (
    <button
      onClick={handleClick}
      className={`p-2.5 rounded-full transition-colors border shadow-sm ${
        isFav
          ? "bg-rose-500 text-white border-rose-500"
          : "bg-slate-900/80 text-slate-400 hover:text-white border-slate-800"
      }`}
    >
      <Heart className="w-4 h-4" fill={isFav ? "currentColor" : "none"} />
    </button>
  );
}
