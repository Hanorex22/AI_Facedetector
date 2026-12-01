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

const ADMIN_TOKEN_KEY = "spectacle_admin_token";

export function getAdminToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(ADMIN_TOKEN_KEY);
}

export function setAdminToken(token: string): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(ADMIN_TOKEN_KEY, token);
}

export function clearAdminToken(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(ADMIN_TOKEN_KEY);
}

function getAdminAuthHeaders(extra?: Record<string, string>): Record<string, string> {
  const token = getAdminToken();
  const headers: Record<string, string> = { ...(extra || {}) };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
}

export async function adminLogin(username: string, password: string): Promise<any> {
  const res = await fetch(`${API_BASE}/auth/admin/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const data = await res.json().catch(() => ({ detail: "Login failed" }));
  if (!res.ok) {
    throw new Error(data.detail || "Invalid admin credentials.");
  }
  if (data.access_token) {
    setAdminToken(data.access_token);
  }
  return data;
}

export async function adminMe(): Promise<any> {
  const token = getAdminToken();
  if (!token) throw new Error("Not authenticated");
  const res = await fetch(`${API_BASE}/auth/admin/me`, {
    headers: getAdminAuthHeaders(),
  });
  if (!res.ok) {
    clearAdminToken();
    throw new Error("Admin session invalid or expired.");
  }
  return res.json();
}

export async function adminLogout(): Promise<void> {
  const token = getAdminToken();
  try {
    if (token) {
      await fetch(`${API_BASE}/auth/admin/logout`, {
        method: "POST",
        headers: getAdminAuthHeaders(),
      });
    }
  } finally {
    clearAdminToken();
  }
}

export async function getAdminAnalytics(): Promise<any> {
  const res = await fetch(`${API_BASE}/admin/analytics`, {
    headers: getAdminAuthHeaders(),
  });
  if (!res.ok) throw new Error("Failed to fetch analytics.");
  return res.json();
}

export async function getAdminRules(): Promise<any> {
  const res = await fetch(`${API_BASE}/admin/recommendation-rules`, {
    headers: getAdminAuthHeaders(),
  });
  if (!res.ok) throw new Error("Failed to fetch rules.");
  return res.json();
}

export async function updateAdminRules(weights: Record<string, number>): Promise<any> {
  const res = await fetch(`${API_BASE}/admin/recommendation-rules`, {
    method: "PUT",
    headers: getAdminAuthHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(weights),
  });
  if (!res.ok) throw new Error("Failed to update rules.");
  return res.json();
}

export async function adminUploadLensImage(file: File): Promise<{ url: string }> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_BASE}/admin/upload-image`, {
    method: "POST",
    headers: getAdminAuthHeaders(),
    body: formData,
  });
  const data = await res.json().catch(() => ({ detail: "Image upload failed" }));
  if (!res.ok) throw new Error(data.detail || "Failed to upload image.");
  return data;
}

export async function adminCreateFrame(data: any): Promise<any> {
  const res = await fetch(`${API_BASE}/admin/frames`, {
    method: "POST",
    headers: getAdminAuthHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(data),
  });
  const errData = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(errData.detail || "Failed to create frame.");
  return errData;
}

export async function adminUpdateFrame(id: string, data: any): Promise<any> {
  const res = await fetch(`${API_BASE}/admin/frames/${id}`, {
    method: "PUT",
    headers: getAdminAuthHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(data),
  });
  const errData = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(errData.detail || "Failed to update frame.");
  return errData;
}

export async function adminDeleteFrame(id: string): Promise<any> {
  const res = await fetch(`${API_BASE}/admin/frames/${id}`, {
    method: "DELETE",
    headers: getAdminAuthHeaders(),
  });
  const errData = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(errData.detail || "Failed to delete frame.");
  return errData;
}

/**
 * Returns the URL for the photorealistic transparent PNG frame asset.
 * Uses Next.js proxy rewrite when on dev server, and direct API_BASE on
 * mobile (Capacitor) or desktop (Electron) apps.
 */
export function getFrameAssetUrl(frameId: string): string {
  if (typeof window !== "undefined" && window.location.port === "3000") {
    return `/api/v1/frames/${frameId}/asset`;
  }
  return `${API_BASE}/frames/${frameId}/asset`;
}
