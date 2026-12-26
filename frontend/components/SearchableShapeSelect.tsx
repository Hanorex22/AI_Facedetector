"use client";

import { useState, useRef, useEffect, useMemo } from "react";
import { ChevronDown, Plus, Search, Check, Sparkles } from "lucide-react";

interface SearchableShapeSelectProps {
  value: string;
  onChange: (shape: string) => void;
  options: string[];
  aiSuggested?: string | null;
  placeholder?: string;
  ariaLabel?: string;
  className?: string;
}

export default function SearchableShapeSelect({
  value,
  onChange,
  options,
  aiSuggested,
  placeholder = "Search or enter frame shape...",
  ariaLabel = "Frame Shape",
  className = "",
}: SearchableShapeSelectProps) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState(value || "");
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setQuery(value || "");
  }, [value]);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
        const trimmed = query.replace(/\s+/g, " ").trim();
        if (trimmed && trimmed !== value) {
          const existing = options.find((o) => o.toLowerCase() === trimmed.toLowerCase());
          onChange(existing || trimmed);
        } else if (!trimmed) {
          setQuery(value || "");
        }
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [query, value, options, onChange]);

  // Deduplicate options case-insensitively while preserving order
  const uniqueOptions = useMemo(() => {
    const seen = new Set<string>();
    const list: string[] = [];
    const source = aiSuggested && aiSuggested !== "Other / Unknown" ? [aiSuggested, ...options] : options;
    for (const raw of source) {
      const clean = (raw || "").replace(/\s+/g, " ").trim();
      if (!clean) continue;
      const key = clean.toLowerCase();
      if (!seen.has(key)) {
        seen.add(key);
        list.push(clean);
      }
    }
    return list;
  }, [options, aiSuggested]);

  const trimmedQuery = query.replace(/\s+/g, " ").trim();
  const filtered = useMemo(() => {
    if (!trimmedQuery) return uniqueOptions;
    const q = trimmedQuery.toLowerCase();
    return uniqueOptions.filter((opt) => opt.toLowerCase().includes(q));
  }, [uniqueOptions, trimmedQuery]);

  const exactMatchExists = useMemo(() => {
    if (!trimmedQuery) return true;
    const q = trimmedQuery.toLowerCase();
    return uniqueOptions.some((opt) => opt.toLowerCase() === q);
  }, [uniqueOptions, trimmedQuery]);

  const selectShape = (shape: string) => {
    const clean = shape.replace(/\s+/g, " ").trim();
    const canonical = uniqueOptions.find((o) => o.toLowerCase() === clean.toLowerCase()) || clean;
    onChange(canonical);
    setQuery(canonical);
    setOpen(false);
  };

  return (
    <div ref={containerRef} className={`relative ${className}`}>
      <div className="relative flex items-center">
        <Search className="absolute left-3 h-3.5 w-3.5 text-slate-400 pointer-events-none" />
        <input
          type="text"
          role="combobox"
          aria-expanded={open}
          aria-label={ariaLabel}
          value={query}
          onFocus={() => setOpen(true)}
          onChange={(e) => {
            setQuery(e.target.value);
            if (!open) setOpen(true);
            const cleaned = e.target.value.replace(/\s+/g, " ").trim();
            const exact = uniqueOptions.find((o) => o.toLowerCase() === cleaned.toLowerCase());
            onChange(exact || cleaned);
          }}
          onKeyDown={(e) => {
            if (e.key === "Enter" && trimmedQuery) {
              e.preventDefault();
              if (filtered.length > 0 && exactMatchExists) {
                const exact = filtered.find((o) => o.toLowerCase() === trimmedQuery.toLowerCase());
                selectShape(exact || filtered[0]);
              } else {
                selectShape(trimmedQuery);
              }
            } else if (e.key === "Escape") {
              setOpen(false);
            }
          }}
          placeholder={placeholder}
          className="w-full rounded-xl border border-luxury-border bg-luxury-card pl-8 pr-8 py-2 text-xs text-white placeholder-slate-500 outline-none focus:border-luxury-accent"
        />
        <button
          type="button"
          tabIndex={-1}
          onClick={() => setOpen((prev) => !prev)}
          aria-label="Toggle frame shapes"
          className="absolute right-2.5 text-slate-400 hover:text-white"
        >
          <ChevronDown className={`h-3.5 w-3.5 transition-transform ${open ? "rotate-180" : ""}`} />
        </button>
      </div>

      {open && (
        <div className="absolute z-50 mt-1 w-full max-h-56 overflow-y-auto rounded-xl border border-luxury-border bg-luxury-dark shadow-2xl py-1 text-xs">
          {aiSuggested && aiSuggested !== "Other / Unknown" && (
            <button
              type="button"
              onClick={() => selectShape(aiSuggested)}
              className="w-full px-3 py-2 text-left flex items-center justify-between gap-2 text-luxury-accent bg-luxury-accent/10 hover:bg-luxury-accent/20 border-b border-luxury-border/50"
            >
              <span className="flex items-center gap-1.5 font-semibold">
                <Sparkles className="h-3 w-3" /> Use AI detected: {aiSuggested}
              </span>
              {value.toLowerCase() === aiSuggested.toLowerCase() && <Check className="h-3.5 w-3.5" />}
            </button>
          )}

          {filtered.map((opt) => {
            const isSelected = value.toLowerCase() === opt.toLowerCase();
            return (
              <button
                key={opt}
                type="button"
                onClick={() => selectShape(opt)}
                className={`w-full px-3 py-2 text-left flex items-center justify-between transition-colors ${
                  isSelected
                    ? "bg-luxury-accent/15 text-luxury-accent font-semibold"
                    : "text-slate-200 hover:bg-luxury-card"
                }`}
              >
                <span>{opt}</span>
                {isSelected && <Check className="h-3.5 w-3.5" />}
              </button>
            );
          })}

          {trimmedQuery && !exactMatchExists && (
            <button
              type="button"
              onClick={() => selectShape(trimmedQuery)}
              className="w-full px-3 py-2 text-left flex items-center gap-1.5 text-emerald-300 bg-emerald-950/30 hover:bg-emerald-950/50 border-t border-luxury-border/50 font-semibold"
            >
              <Plus className="h-3.5 w-3.5" /> Add custom shape: &ldquo;{trimmedQuery}&rdquo;
            </button>
          )}

          {filtered.length === 0 && !trimmedQuery && (
            <div className="px-3 py-2 text-slate-500">Type to search or add a custom shape...</div>
          )}
        </div>
      )}
    </div>
  );
}
