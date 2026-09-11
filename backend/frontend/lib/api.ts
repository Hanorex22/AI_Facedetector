import { Frame, AnalysisResponseData, RecommendationItem } from "@/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1";

export async function analyzeFace(
  file: File | null,
  base64Image: string | null,
  sessionId: string,
  preferences?: Record<string, any>
): Promise<AnalysisResponseData> {
  const formData = new FormData();
  formData.append("session_id", sessionId);
  if (file) {
    formData.append("file", file);
  } else if (base64Image) {
    formData.append("image_base64", base64Image);
  }
  if (preferences) {
    formData.append("preferences", JSON.stringify(preferences));
  }

  const res = await fetch(`${API_BASE}/analysis`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const errData = await res.json().catch(() => ({ detail: "Analysis failed" }));
    throw new Error(errData.detail || "Unable to process face photo.");
  }

  return res.json();
}

export async function getAnalysis(analysisId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/analysis/${analysisId}`);
  if (!res.ok) throw new Error("Analysis profile not found.");
  return res.json();
}

export async function deleteAnalysis(analysisId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/analysis/${analysisId}`, { method: "DELETE" });
  if (!res.ok) throw new Error("Could not delete analysis session.");
  return res.json();
}

export async function getFrames(params?: Record<string, string | number>): Promise<{ items: Frame[]; total: number }> {
  const query = new URLSearchParams();
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") {
        query.append(k, String(v));
      }
    });
  }

  const res = await fetch(`${API_BASE}/frames?${query.toString()}`);
  if (!res.ok) throw new Error("Failed to fetch frames.");
  return res.json();
}

export async function getFrame(id: string): Promise<Frame> {
  const res = await fetch(`${API_BASE}/frames/${id}`);
  if (!res.ok) throw new Error("Frame not found.");
  return res.json();
}

export async function getCategories(): Promise<Record<string, string[]>> {
  const res = await fetch(`${API_BASE}/categories`);
  if (!res.ok) throw new Error("Failed to load catalog categories.");
  return res.json();
}

export async function toggleFavorite(sessionId: string, frameId: string): Promise<{ isFavorite: boolean }> {
  const res = await fetch(`${API_BASE}/favorites`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ sessionId, frameId }),
  });
  if (!res.ok) throw new Error("Failed to toggle favorite.");
  return res.json();
}

export async function getFavorites(sessionId: string): Promise<any[]> {
  const res = await fetch(`${API_BASE}/favorites?session_id=${sessionId}`);
  if (!res.ok) return [];
  return res.json();
}

export async function compareFrames(sessionId: string, frameIds: string[], analysisId?: string): Promise<any> {
  const res = await fetch(`${API_BASE}/compare`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ sessionId, frameIds, analysisId }),
  });
  if (!res.ok) throw new Error("Failed to compare frames.");
  return res.json();
}

export async function saveTryOnSnapshot(
  sessionId: string,
  frameId: string,
  capturedImageData?: string,
  adjustments?: Record<string, number>
): Promise<any> {
  const res = await fetch(`${API_BASE}/try-on`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ sessionId, frameId, capturedImageData, adjustments }),
  });
  if (!res.ok) throw new Error("Failed to save try-on.");
  return res.json();
}

export async function getAdminAnalytics(): Promise<any> {
  const res = await fetch(`${API_BASE}/admin/analytics`);
  if (!res.ok) throw new Error("Failed to fetch analytics.");
  return res.json();
}

export async function getAdminRules(): Promise<any> {
  const res = await fetch(`${API_BASE}/admin/recommendation-rules`);
  if (!res.ok) throw new Error("Failed to fetch rules.");
  return res.json();
}

export async function updateAdminRules(weights: Record<string, number>): Promise<any> {
  const res = await fetch(`${API_BASE}/admin/recommendation-rules`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(weights),
  });
  if (!res.ok) throw new Error("Failed to update rules.");
  return res.json();
}

export async function adminCreateFrame(data: any): Promise<any> {
  const res = await fetch(`${API_BASE}/admin/frames`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to create frame.");
  return res.json();
}

export async function adminDeleteFrame(id: string): Promise<any> {
  const res = await fetch(`${API_BASE}/admin/frames/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error("Failed to delete frame.");
  return res.json();
}
