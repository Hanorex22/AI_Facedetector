"use client";

import { useState, useEffect } from "react";
import { CustomerAppearanceProfile, RecommendationItem } from "@/types";

export function useSession() {
  const [sessionId, setSessionId] = useState<string>("");
  const [activeAnalysisId, setActiveAnalysisId] = useState<string | null>(null);
  const [activeProfile, setActiveProfile] = useState<CustomerAppearanceProfile | null>(null);
  const [activeRecommendations, setActiveRecommendations] = useState<RecommendationItem[]>([]);
  const [lastPhotoUrl, setLastPhotoUrl] = useState<string | null>(null);
  const [isLoaded, setIsLoaded] = useState(false);

  useEffect(() => {
    // 1. Session ID
    let sid = localStorage.getItem("spectacle_session_id");
    if (!sid) {
      sid = "user_" + Math.random().toString(36).substring(2, 10);
      localStorage.setItem("spectacle_session_id", sid);
    }
    setSessionId(sid);

    // 2. Cached active analysis
    const savedAnalysisId = localStorage.getItem("spectacle_active_analysis_id");
    if (savedAnalysisId) setActiveAnalysisId(savedAnalysisId);

    const savedProfile = localStorage.getItem("spectacle_active_profile");
    if (savedProfile) {
      try {
        setActiveProfile(JSON.parse(savedProfile));
      } catch (e) {}
    }

    const savedRecs = localStorage.getItem("spectacle_active_recs");
    if (savedRecs) {
      try {
        setActiveRecommendations(JSON.parse(savedRecs));
      } catch (e) {}
    }

    const savedPhoto = localStorage.getItem("spectacle_last_photo");
    if (savedPhoto) setLastPhotoUrl(savedPhoto);

    setIsLoaded(true);
  }, []);

  const saveAnalysisSession = (
    analysisId: string,
    profile: CustomerAppearanceProfile,
    recommendations: RecommendationItem[],
    photoUrl?: string
  ) => {
    setActiveAnalysisId(analysisId);
    setActiveProfile(profile);
    setActiveRecommendations(recommendations);
    localStorage.setItem("spectacle_active_analysis_id", analysisId);
    localStorage.setItem("spectacle_active_profile", JSON.stringify(profile));
    localStorage.setItem("spectacle_active_recs", JSON.stringify(recommendations));
    if (photoUrl) {
      setLastPhotoUrl(photoUrl);
      localStorage.setItem("spectacle_last_photo", photoUrl);
    }
  };

  const clearSession = () => {
    setActiveAnalysisId(null);
    setActiveProfile(null);
    setActiveRecommendations([]);
    setLastPhotoUrl(null);
    localStorage.removeItem("spectacle_active_analysis_id");
    localStorage.removeItem("spectacle_active_profile");
    localStorage.removeItem("spectacle_active_recs");
    localStorage.removeItem("spectacle_last_photo");
  };

  return {
    sessionId,
    activeAnalysisId,
    activeProfile,
    activeRecommendations,
    lastPhotoUrl,
    isLoaded,
    saveAnalysisSession,
    clearSession,
  };
}
