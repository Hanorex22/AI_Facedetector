"use client";

import React, { useState } from "react";
import { FrameData } from "./FrameCard";

interface FrameFormProps {
  initialData?: Partial<FrameData>;
  onSubmit: (formData: any) => void;
  onCancel?: () => void;
}

export function FrameForm({ initialData, onSubmit, onCancel }: FrameFormProps) {
  const [name, setName] = useState(initialData?.name || "");
  const [brand, setBrand] = useState(initialData?.brand || "Ray-Ban");
  const [shape, setShape] = useState(initialData?.shape || "Wayfarer");
  const [color, setColor] = useState(initialData?.color || "Black");
  const [size, setSize] = useState(initialData?.size || "Medium");
  const [price, setPrice] = useState(initialData?.price?.toString() || "195.00");
  const [imageUrl, setImageUrl] = useState(initialData?.image_url || "/frames/wayfarer_tortoise.png");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit({
      id: initialData?.id || `FRAME_${Date.now()}`,
      name,
      brand,
      shape,
      color,
      color_family: color,
      size,
      material: "Acetate",
      style: "Classic",
      price: parseFloat(price),
      image_url: imageUrl,
      stock_status: "IN_STOCK"
    });
  };

  return (
    <form onSubmit={handleSubmit} className="bg-slate-900 border border-slate-800 rounded-2xl p-6 text-white space-y-4 max-w-xl mx-auto">
      <h3 className="font-bold text-lg border-b border-slate-800 pb-3">{initialData ? "Edit Spectacle Frame" : "Add New Spectacle Frame"}</h3>

      <div className="grid grid-cols-2 gap-4 text-xs">
        <div className="col-span-2">
          <label className="text-slate-400 font-semibold block mb-1">Frame Name</label>
          <input
            type="text"
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-white"
          />
        </div>

        <div>
          <label className="text-slate-400 font-semibold block mb-1">Brand</label>
          <input
            type="text"
            required
            value={brand}
            onChange={(e) => setBrand(e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-white"
          />
        </div>

        <div>
          <label className="text-slate-400 font-semibold block mb-1">Shape</label>
          <select
            value={shape}
            onChange={(e) => setShape(e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-white"
          >
            {["Wayfarer", "Square", "Round", "Rectangle", "Aviator", "Browline", "Cat Eye", "Oval", "Geometric", "Rimless", "Semi-rimless"].map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>

        <div>
          <label className="text-slate-400 font-semibold block mb-1">Color</label>
          <input
            type="text"
            required
            value={color}
            onChange={(e) => setColor(e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-white"
          />
        </div>

        <div>
          <label className="text-slate-400 font-semibold block mb-1">Size</label>
          <select
            value={size}
            onChange={(e) => setSize(e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-white"
          >
            <option value="Small">Small</option>
            <option value="Medium">Medium</option>
            <option value="Large">Large</option>
          </select>
        </div>

        <div>
          <label className="text-slate-400 font-semibold block mb-1">Price ($)</label>
          <input
            type="number"
            step="0.01"
            required
            value={price}
            onChange={(e) => setPrice(e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-white"
          />
        </div>

        <div className="col-span-2">
          <label className="text-slate-400 font-semibold block mb-1">Image Asset Path / URL</label>
          <input
            type="text"
            required
            value={imageUrl}
            onChange={(e) => setImageUrl(e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-white"
          />
        </div>
      </div>

      <div className="flex justify-end gap-3 pt-4 border-t border-slate-800">
        {onCancel && (
          <button type="button" onClick={onCancel} className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 font-semibold rounded-xl text-xs">
            Cancel
          </button>
        )}
        <button type="submit" className="px-6 py-2 bg-amber-400 hover:bg-amber-300 text-slate-950 font-bold rounded-xl text-xs shadow-md">
          Save Frame Entry
        </button>
      </div>
    </form>
  );
}
