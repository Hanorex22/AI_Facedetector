"use client";

import React, { useRef, useEffect } from "react";

interface TryOnViewerProps {
  faceImageUrl: string;
  frameOverlayUrl: string;
  scale?: number;
  offsetX?: number;
  offsetY?: number;
  rotationDeg?: number;
}

export function TryOnViewer({
  faceImageUrl,
  frameOverlayUrl,
  scale = 1.0,
  offsetX = 0,
  offsetY = 0,
  rotationDeg = 0
}: TryOnViewerProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const faceImg = new Image();
    const frameImg = new Image();

    faceImg.crossOrigin = "anonymous";
    frameImg.crossOrigin = "anonymous";

    faceImg.src = faceImageUrl;
    faceImg.onload = () => {
      canvas.width = faceImg.width || 800;
      canvas.height = faceImg.height || 600;
      ctx.drawImage(faceImg, 0, 0, canvas.width, canvas.height);

      frameImg.src = frameOverlayUrl;
      frameImg.onload = () => {
        const aspect = frameImg.naturalHeight / Math.max(1, frameImg.naturalWidth);
        const fw = (canvas.width * 0.5) * scale;
        const fh = fw * (aspect > 0.08 && aspect < 1.2 ? aspect : 220 / 600);
        const cx = canvas.width / 2 + offsetX;
        const cy = canvas.height * 0.42 + offsetY;

        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate((rotationDeg * Math.PI) / 180);
        ctx.drawImage(frameImg, -fw / 2, -fh / 2, fw, fh);
        ctx.restore();
      };
    };
  }, [faceImageUrl, frameOverlayUrl, scale, offsetX, offsetY, rotationDeg]);

  return (
    <div className="relative bg-slate-950 rounded-3xl p-4 overflow-hidden border border-slate-800 shadow-2xl flex items-center justify-center min-h-[450px]">
      <canvas ref={canvasRef} className="max-w-full max-h-[500px] object-contain rounded-2xl shadow-inner" />
    </div>
  );
}
