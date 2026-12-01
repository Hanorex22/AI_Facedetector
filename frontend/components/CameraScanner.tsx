"use client";

import React, { useRef, useState, useEffect } from "react";
import { Camera, RefreshCw, CheckCircle2 } from "lucide-react";

interface CameraScannerProps {
  onCapture: (base64Image: string) => void;
  onCancel?: () => void;
}


export function CameraScanner({ onCapture, onCancel }: CameraScannerProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [capturedImage, setCapturedImage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    startCamera();
    return () => stopCamera();
  }, []);

  const startCamera = async () => {
    try {
      setError(null);
      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: "user" }
      });
      setStream(mediaStream);
      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
      }
    } catch (err: any) {
      setError("Camera permission denied or camera unavailable. Please check your browser settings.");
    }
  };

  const stopCamera = () => {
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
      setStream(null);
    }
  };

  const handleCapture = () => {
    if (videoRef.current && canvasRef.current) {
      const video = videoRef.current;
      const canvas = canvasRef.current;
      canvas.width = video.videoWidth || 640;
      canvas.height = video.videoHeight || 480;
      const ctx = canvas.getContext("2d");
      if (ctx) {
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        const dataUrl = canvas.toDataURL("image/jpeg", 0.92);
        setCapturedImage(dataUrl);
      }
    }
  };

  const handleRetake = () => {
    setCapturedImage(null);
  };

  const handleConfirm = () => {
    if (capturedImage) {
      onCapture(capturedImage);
    }
  };

  return (
    <div className="relative flex flex-col items-center justify-center p-4 bg-slate-900 rounded-2xl text-white overflow-hidden shadow-2xl max-w-2xl mx-auto">
      {error ? (
        <div className="p-8 text-center text-rose-400">
          <p className="mb-4 font-semibold">{error}</p>
          <button onClick={startCamera} className="px-6 py-2.5 bg-amber-500 text-slate-950 font-bold rounded-xl">
            Retry Camera Access
          </button>
        </div>
      ) : capturedImage ? (
        <div className="relative w-full flex flex-col items-center">
          <img src={capturedImage} alt="Captured face" className="w-full rounded-xl object-cover max-h-[450px]" />
          <div className="flex gap-4 mt-6">
            <button onClick={handleRetake} className="px-6 py-2.5 bg-slate-800 hover:bg-slate-700 text-white rounded-xl font-medium flex items-center gap-2">
              <RefreshCw className="w-4 h-4" /> Retake Photo
            </button>
            <button onClick={handleConfirm} className="px-8 py-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 rounded-xl font-bold flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4" /> Confirm & Continue
            </button>
          </div>
        </div>
      ) : (
        <div className="relative w-full flex flex-col items-center">
          <video ref={videoRef} autoPlay playsInline muted className="w-full rounded-xl object-cover max-h-[450px]" />
          <canvas ref={canvasRef} className="hidden" />

          {/* Oval Face Overlay Guide */}
          <div className="absolute inset-0 pointer-events-none flex items-center justify-center">
            <div className="w-64 h-80 border-2 border-dashed border-amber-400/80 rounded-[50%] shadow-[0_0_50px_rgba(251,191,36,0.3)] flex flex-col items-center justify-between py-6">
              <span className="text-xs uppercase tracking-widest text-amber-300 font-medium bg-slate-950/70 px-3 py-1 rounded-full">
                Align Face Here
              </span>
            </div>
          </div>

          <div className="flex gap-4 mt-6">
            {onCancel && (
              <button onClick={onCancel} className="px-6 py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl font-medium">
                Cancel
              </button>
            )}
            <button onClick={handleCapture} className="px-8 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-bold rounded-xl flex items-center gap-2 shadow-lg">
              <Camera className="w-5 h-5" /> Take Snapshot
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
