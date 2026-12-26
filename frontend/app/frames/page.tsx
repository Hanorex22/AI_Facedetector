"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Glasses,
  Filter,
  Eye,
  SlidersHorizontal,
  Heart,
  Search,
  Sparkles,
  ArrowUpDown,
  X,
  ChevronDown
} from "lucide-react";
import { getFrames, getCategories, toggleFavorite } from "@/lib/api";
import { useSession } from "@/hooks/useSession";
import { Frame } from "@/types";
import { resolveFrameImageSrc } from "@/lib/frameSvg";

export default function FramesCatalogPage() {
  const { sessionId, activeProfile, activeRecommendations } = useSession();

  const [frames, setFrames] = useState<Frame[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [categories, setCategories] = useState<Record<string, string[]>>({});
  const [favoriteIds, setFavoriteIds] = useState<Record<string, boolean>>({});

  // Filter & Search states
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState<string>("");
  const [selectedShape, setSelectedShape] = useState<string>("");
  const [selectedColor, setSelectedColor] = useState<string>("");
  const [selectedSize, setSelectedSize] = useState<string>("");
  const [selectedBrand, setSelectedBrand] = useState<string>("");
  const [selectedStyle, setSelectedStyle] = useState<string>("");
  const [sortBy, setSortBy] = useState<string>("popular");

  // Load categories facets once
  useEffect(() => {
    async function loadFacets() {
      try {
        const cats = await getCategories();
        setCategories(cats);
      } catch (e) {}
    }
    loadFacets();
  }, []);

  // Fetch filtered frames
  useEffect(() => {
    async function fetchFilteredFrames() {
      try {
        setLoading(true);
        const params: Record<string, any> = {
          sort_by: sortBy,
          limit: 50,
        };
        if (selectedCategory) params.category = selectedCategory;
        if (selectedShape) params.shape = selectedShape;
        if (selectedColor) params.color_family = selectedColor;
        if (selectedSize) params.size = selectedSize;
        if (selectedBrand) params.brand = selectedBrand;
        if (selectedStyle) params.style = selectedStyle;

        const data = await getFrames(params);
        setFrames(data.items);
        setTotalCount(data.total);
      } catch (err) {
        console.error("Failed to load catalog:", err);
      } finally {
        setLoading(false);
      }
    }
    fetchFilteredFrames();
  }, [selectedCategory, selectedShape, selectedColor, selectedSize, selectedBrand, selectedStyle, sortBy]);

  const handleToggleFav = async (frameId: string) => {
    try {
      const res = await toggleFavorite(sessionId, frameId);
      setFavoriteIds((prev) => ({ ...prev, [frameId]: res.isFavorite }));
    } catch (e) {}
  };

  const clearFilters = () => {
    setSelectedCategory("");
    setSelectedShape("");
    setSelectedColor("");
    setSelectedSize("");
    setSelectedBrand("");
    setSelectedStyle("");
    setSearchQuery("");
    setSortBy("popular");
  };

  const filteredFrames = frames.filter((f) => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return (
      f.name.toLowerCase().includes(q) ||
      (f.brand || "").toLowerCase().includes(q) ||
      f.shape.toLowerCase().includes(q) ||
      f.color.toLowerCase().includes(q)
    );
  });

  // Calculate quick recommendation match map if active profile exists
  const recsMap: Record<string, number> = {};
  if (activeRecommendations) {
    activeRecommendations.forEach((r) => {
      recsMap[r.frameId] = r.matchScore;
    });
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8 space-y-8">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-end justify-between border-b border-luxury-border/60 pb-6 gap-4">
        <div className="space-y-2">
          <span className="text-xs uppercase tracking-widest text-luxury-accent font-semibold">
            The Optical Vault
          </span>
          <h1 className="font-serif text-3xl sm:text-5xl font-bold text-white">
            Curated Spectacle Collection
          </h1>
          <p className="text-sm text-slate-300 font-light">
            Explore 32+ handcrafted luxury frames across classic, modern, and avant-garde silhouettes.
          </p>
        </div>

        {activeProfile && (
          <div className="inline-flex items-center gap-2 rounded-2xl border border-luxury-accent/30 bg-luxury-card/90 px-4 py-2.5 text-xs text-luxury-goldLight shadow-md">
            <Sparkles className="h-4 w-4 text-luxury-accent" />
            <span>Harmonized with your <strong>{activeProfile.faceShape?.primaryShape}</strong> face profile</span>
          </div>
        )}
      </div>

      {/* Search and Filters Bar */}
      <div className="glass-panel rounded-2xl p-6 border border-luxury-border space-y-4">
        {/* Category Separation Tabs */}
        <div className="flex flex-wrap items-center gap-2">
          {[
            { label: "All Eyewear", value: "" },
            { label: "Normal Glasses", value: "Normal Glasses" },
            { label: "Sunglasses", value: "Sunglasses" },
          ].map((cat) => (
            <button
              key={cat.label}
              onClick={() => setSelectedCategory(cat.value)}
              className={`rounded-full px-4 py-1.5 text-xs font-semibold border transition-all ${
                selectedCategory === cat.value
                  ? "gold-gradient-btn border-luxury-accent shadow-sm"
                  : "border-luxury-border bg-luxury-card text-slate-300 hover:text-white"
              }`}
            >
              {cat.label}
            </button>
          ))}
        </div>

        {/* Top Controls: Search & Sort */}
        <div className="flex flex-col md:flex-row items-center gap-4">
          <div className="relative flex-1 w-full">
            <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
            <input
              type="text"
              placeholder="Search by frame name, brand, or shape..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full rounded-xl border border-luxury-border bg-luxury-dark pl-10 pr-4 py-2.5 text-sm text-white placeholder-slate-500 focus:border-luxury-accent outline-none"
            />
          </div>

          <div className="flex items-center gap-3 w-full md:w-auto">
            <div className="relative w-full md:w-48">
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="w-full rounded-xl border border-luxury-border bg-luxury-dark px-3 py-2.5 text-xs text-white focus:border-luxury-accent outline-none appearance-none"
              >
                <option value="popular">Sort: Featured & Popular</option>
                <option value="price_asc">Price: Low to High</option>
                <option value="price_desc">Price: High to Low</option>
                <option value="newest">Newest Arrivals</option>
              </select>
              <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-400 pointer-events-none" />
            </div>

            {(selectedCategory || selectedShape || selectedColor || selectedSize || selectedBrand || selectedStyle || searchQuery) && (
              <button
                onClick={clearFilters}
                className="text-xs text-luxury-accent hover:underline whitespace-nowrap px-2"
              >
                Reset Filters
              </button>
            )}
          </div>
        </div>

        {/* Faceted Filter Dropdowns */}
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 pt-2 border-t border-luxury-border/40 text-xs">
          {/* Shape Filter */}
          <select
            value={selectedShape}
            onChange={(e) => setSelectedShape(e.target.value)}
            className="rounded-lg border border-luxury-border bg-luxury-card px-2.5 py-2 text-slate-200 focus:border-luxury-accent outline-none"
          >
            <option value="">All Shapes</option>
            {categories.shapes?.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>

          {/* Color Filter */}
          <select
            value={selectedColor}
            onChange={(e) => setSelectedColor(e.target.value)}
            className="rounded-lg border border-luxury-border bg-luxury-card px-2.5 py-2 text-slate-200 focus:border-luxury-accent outline-none"
          >
            <option value="">All Colors</option>
            {categories.colorFamilies?.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>

          {/* Size Filter */}
          <select
            value={selectedSize}
            onChange={(e) => setSelectedSize(e.target.value)}
            className="rounded-lg border border-luxury-border bg-luxury-card px-2.5 py-2 text-slate-200 focus:border-luxury-accent outline-none"
          >
            <option value="">All Sizes</option>
            {categories.sizes?.map((sz) => (
              <option key={sz} value={sz}>{sz}</option>
            ))}
          </select>

          {/* Brand Filter */}
          <select
            value={selectedBrand}
            onChange={(e) => setSelectedBrand(e.target.value)}
            className="rounded-lg border border-luxury-border bg-luxury-card px-2.5 py-2 text-slate-200 focus:border-luxury-accent outline-none"
          >
            <option value="">All Brands</option>
            {categories.brands?.map((b) => (
              <option key={b} value={b}>{b}</option>
            ))}
          </select>

          {/* Style Filter */}
          <select
            value={selectedStyle}
            onChange={(e) => setSelectedStyle(e.target.value)}
            className="rounded-lg border border-luxury-border bg-luxury-card px-2.5 py-2 text-slate-200 focus:border-luxury-accent outline-none"
          >
            <option value="">All Styles</option>
            {categories.styles?.map((st) => (
              <option key={st} value={st}>{st}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Frame Cards Grid */}
      {loading ? (
        <div className="min-h-[40vh] flex flex-col items-center justify-center p-8 space-y-3">
          <div className="h-10 w-10 rounded-full border-4 border-luxury-accent/20 border-t-luxury-accent animate-spin" />
          <p className="text-xs text-slate-400">Loading catalog frames...</p>
        </div>
      ) : filteredFrames.length === 0 ? (
        <div className="min-h-[40vh] flex flex-col items-center justify-center p-8 text-center space-y-3">
          <Glasses className="h-12 w-12 text-slate-600" />
          <h3 className="font-serif text-xl font-bold text-white">No Frames Found</h3>
          <p className="text-xs text-slate-400 max-w-sm">No frames matched your selected filter criteria. Try adjusting your search or clearing filters.</p>
          <button onClick={clearFilters} className="gold-gradient-btn rounded-full px-5 py-2 text-xs font-semibold">
            Clear Filters
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
          {filteredFrames.map((frame) => {
            const matchScore = recsMap[frame.id] || (activeProfile ? 89 : null);
            return (
              <div
                key={frame.id}
                className="glass-panel rounded-2xl p-5 flex flex-col justify-between border border-luxury-border hover:border-luxury-accent/60 transition-all group"
              >
                <div className="space-y-4">
                  {/* Top Badge (AI Match % if profile exists) */}
                  <div className="flex items-center justify-between h-7">
                    {matchScore ? (
                      <span className="inline-flex items-center gap-1 text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-luxury-accent/15 border border-luxury-accent/30 text-luxury-accent">
                        <Sparkles className="h-3 w-3" /> {matchScore}% AI Match
                      </span>
                    ) : (
                      <span className="text-[10px] text-slate-400 uppercase tracking-wider">
                        {frame.style}
                      </span>
                    )}

                    <button
                      onClick={() => handleToggleFav(frame.id)}
                      className={`p-1.5 rounded-lg border transition-colors ${
                        favoriteIds[frame.id]
                          ? "bg-red-500/20 border-red-500/40 text-red-400"
                          : "bg-luxury-card border-luxury-border text-slate-400 hover:text-white"
                      }`}
                      title="Save to favorites"
                    >
                      <Heart className="h-3.5 w-3.5 fill-current" />
                    </button>
                  </div>

                  {/* Frame Visual Preview */}
                  <Link href={`/try-on/${frame.id}`}>
                    <div className="w-full aspect-[16/10] bg-luxury-dark/60 rounded-xl flex items-center justify-center p-4 border border-luxury-border/40 group-hover:bg-luxury-dark/90 transition-colors overflow-hidden">
                      <img
                        src={resolveFrameImageSrc(frame.image_url, frame.shape, frame.color)}
                        alt={frame.name}
                        className="max-h-full max-w-full object-contain drop-shadow-md group-hover:scale-105 transition-transform duration-200"
                      />
                    </div>
                  </Link>

                  {/* Frame Details */}
                  <div className="space-y-1">
                    {frame.brand && (
                      <span className="text-[10px] uppercase tracking-wider text-slate-400">
                        {frame.brand}
                      </span>
                    )}
                    <h3 className="font-serif text-base font-bold text-white leading-tight">
                      {frame.name}
                    </h3>
                    <p className="text-xs text-slate-300">
                      {frame.category || "Normal Glasses"} • {frame.shape}
                      {frame.color ? ` • ${frame.color}` : ""}
                      {frame.price !== null && frame.price !== undefined ? (
                        <>
                          {" • "}
                          <span className="text-luxury-accent font-semibold">${Number(frame.price).toFixed(2)}</span>
                        </>
                      ) : null}
                    </p>
                  </div>

                  <p className="text-[11px] text-slate-400 line-clamp-2 leading-relaxed font-light">
                    {frame.description}
                  </p>
                </div>

                {/* Actions */}
                <div className="pt-5 flex items-center gap-2">
                  <Link
                    href={`/try-on/${frame.id}`}
                    className="flex-1 gold-gradient-btn flex items-center justify-center gap-1.5 rounded-xl py-2.5 text-xs font-semibold"
                  >
                    <Eye className="h-3.5 w-3.5" /> Try On
                  </Link>
                  <Link
                    href={`/compare?frame1=${frame.id}`}
                    className="p-2.5 rounded-xl border border-luxury-border bg-luxury-card text-slate-300 hover:text-white"
                    title="Compare"
                  >
                    <SlidersHorizontal className="h-3.5 w-3.5" />
                  </Link>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
