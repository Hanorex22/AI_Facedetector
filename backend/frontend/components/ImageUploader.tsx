"use client";

import React, { useState, useRef } from "react";
import { UploadCloud, Image as ImageIcon, X, ArrowRight } from "lucide-react";

interface ImageUploaderProps {
  onFileSelect: (file: File) => void;
  onContinue?: () => void;
}

export function ImageUploader({ onFileSelect, onContinue }: ImageUploaderProps) {
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFile = (file: File) => {
    if (file.type.startsWith("image/")) {
      setSelectedFile(file);
      setPreviewUrl(URL.createObjectURL(file));
      onFileSelect(file);
    }
  };

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  };

  const handleClear = () => {
    setSelectedFile(null);
    setPreviewUrl(null);
  };

  return (
    <div className="w-full max-w-xl mx-auto">
      {previewUrl ? (
        <div className="relative bg-slate-900 rounded-2xl p-4 flex flex-col items-center shadow-xl border border-slate-800">
          <img src={previewUrl} alt="Upload preview" className="w-full h-80 object-cover rounded-xl" />
          <div className="flex gap-4 mt-6 w-full justify-between px-2">
            <button
              onClick={handleClear}
              className="px-5 py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-300 font-medium rounded-xl flex items-center gap-2"
            >
              <X className="w-4 h-4" /> Remove Photo
            </button>
            {onContinue && (
              <button
                onClick={onContinue}
                className="px-7 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-bold rounded-xl flex items-center gap-2 shadow-lg"
              >
                Continue Analysis <ArrowRight className="w-4 h-4" />
              </button>
            )}
          </div>
        </div>
      ) : (
        <div
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`border-2 border-dashed rounded-2xl p-10 text-center cursor-pointer transition-all ${
            dragActive ? "border-amber-400 bg-amber-400/10" : "border-slate-700 bg-slate-900/60 hover:border-slate-500"
          }`}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
          />
          <div className="w-16 h-16 bg-slate-800 text-amber-400 rounded-full flex items-center justify-center mx-auto mb-4">
            <UploadCloud className="w-8 h-8" />
          </div>
          <h3 className="text-lg font-semibold text-white mb-1">Upload a high-resolution face portrait</h3>
          <p className="text-sm text-slate-400 mb-4">Drag and drop your image file here, or click to browse</p>
          <span className="text-xs text-slate-500 uppercase tracking-wider font-semibold bg-slate-800 px-3 py-1.5 rounded-lg">
            Supports JPG, PNG, WEBP (Max 15MB)
          </span>
        </div>
      )}
    </div>
  );
}
