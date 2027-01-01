"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Shield,
  BarChart3,
  Glasses,
  Sliders,
  Plus,
  Trash2,
  Edit2,
  CheckCircle2,
  AlertCircle,
  TrendingUp,
  Save,
  RefreshCw,
  LogOut,
  Upload,
  Sparkles,
  ExternalLink,
  Check,
  X
} from "lucide-react";
import {
  getAdminAnalytics,
  getFrames,
  getCategories,
  adminCreateFrame,
  adminUpdateFrame,
  adminDeleteFrame,
  adminUploadLensImage,
  adminAnalyzeLensImages,
  adminVerifyLens,
  adminLogout,
  getAdminRules,
  updateAdminRules
} from "@/lib/api";
import { Frame } from "@/types";
import { resolveFrameImageSrc } from "@/lib/frameSvg";
import SearchableShapeSelect from "@/components/SearchableShapeSelect";

const PREDEFINED_SHAPE_OPTIONS = [
  "Round",
  "Oval",
  "Rectangle",
  "Square",
  "Geometric",
  "Cat-Eye",
  "Aviator",
  "Browline / Clubmaster",
  "Wayfarer",
  "Hexagonal",
  "Octagonal",
  "Butterfly",
  "Rimless",
  "Semi-Rimless",
  "D-Frame",
  "Navigator",
  "Panto",
  "Oversized",
  "Other / Unknown",
];

const ALLOWED_IMAGE_TYPES = ["image/png", "image/jpeg", "image/jpg", "image/webp"];
const MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024; // 10 MB

export default function AdminPage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<"overview" | "frames" | "weights">("overview");
  const [productCategoryTab, setProductCategoryTab] = useState<"Normal Glasses" | "Sunglasses">("Normal Glasses");
  const [analytics, setAnalytics] = useState<any>(null);
  const [frames, setFrames] = useState<Frame[]>([]);
  const [shapeOptions, setShapeOptions] = useState<string[]>(PREDEFINED_SHAPE_OPTIONS);
  const [weights, setWeights] = useState<Record<string, number>>({});
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [saveMessage, setSaveMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Add / Edit Lens Modal state
  const [isLensModalOpen, setIsLensModalOpen] = useState(false);
  const [editingLensId, setEditingLensId] = useState<string | null>(null);
  const [lensFormError, setLensFormError] = useState<string | null>(null);
  const [submittingLens, setSubmittingLens] = useState(false);

  const [lensForm, setLensForm] = useState({
    name: "",
    brand: "",
    shape: "",
    category: "Normal Glasses",
    color: "Classic",
    color_family: "Classic",
    size: "Medium",
    material: "Acetate",
    style: "Classic",
    price: "",
    stock_status: "IN_STOCK",
    description: "",
    image_url: "",
    additional_image_1: "",
    additional_image_2: "",
  });

  // Image file & preview states
  const [primaryFile, setPrimaryFile] = useState<File | null>(null);
  const [primaryPreview, setPrimaryPreview] = useState<string>("");
  const [addFile1, setAddFile1] = useState<File | null>(null);
  const [addPreview1, setAddPreview1] = useState<string>("");
  const [addFile2, setAddFile2] = useState<File | null>(null);
  const [addPreview2, setAddPreview2] = useState<string>("");

  // Automatic AI detection on upload state
  const [analyzingUpload, setAnalyzingUpload] = useState(false);
  const [autoAnalysis, setAutoAnalysis] = useState<any | null>(null);
  const [autoAnalysisError, setAutoAnalysisError] = useState<string | null>(null);
  const [shapeManuallyEdited, setShapeManuallyEdited] = useState(false);
  const [manualEdits, setManualEdits] = useState<{ color: boolean; name: boolean; description: boolean }>({
    color: false,
    name: false,
    description: false,
  });

  // AI verification & external research state (triggered after Save Changes)
  const [verifyingLens, setVerifyingLens] = useState(false);
  const [verificationResult, setVerificationResult] = useState<any | null>(null);
  const [acceptedSuggestions, setAcceptedSuggestions] = useState<Record<string, boolean>>({});
  const [confirmedFrameShape, setConfirmedFrameShape] = useState<string>("");

  // Delete confirmation dialog state
  const [deleteTarget, setDeleteTarget] = useState<{ id: string; name: string } | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadData = async (isManualRefresh = false) => {
    try {
      if (isManualRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }
      const [analyticsData, framesData, rulesData, catsData] = await Promise.all([
        getAdminAnalytics(),
        getFrames({ limit: 100 }),
        getAdminRules(),
        getCategories().catch(() => ({ shapes: [] as string[] })),
      ]);
      setAnalytics(analyticsData);
      setFrames(framesData.items);
      setWeights(rulesData.weights || {});
      // Merge predefined shapes + saved custom shapes (case-insensitive deduplication)
      const seen = new Set<string>();
      const merged: string[] = [];
      for (const s of [...PREDEFINED_SHAPE_OPTIONS, ...((catsData as any)?.shapes || [])]) {
        const clean = String(s || "").replace(/\s+/g, " ").trim();
        if (!clean) continue;
        let key = clean.toLowerCase();
        if (key === "browline") key = "browline / clubmaster";
        if (key === "cat eye") key = "cat-eye";
        if (!seen.has(key)) {
          seen.add(key);
          merged.push(clean);
        }
      }
      setShapeOptions(merged);
      if (isManualRefresh) {
        setSaveMessage("Data refreshed successfully.");
        setTimeout(() => setSaveMessage(null), 3000);
      }
    } catch (e) {
      console.error("Admin data load error:", e);
      if (isManualRefresh) {
        setSaveMessage("Refresh failed. Please try again.");
        setTimeout(() => setSaveMessage(null), 4000);
      }
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const openAddLensModal = (targetCategory: "Normal Glasses" | "Sunglasses" = productCategoryTab) => {
    setEditingLensId(null);
    setLensFormError(null);
    setLensForm({
      name: "",
      brand: "",
      shape: "",
      category: targetCategory,
      color: "",
      color_family: "",
      size: "Medium",
      material: "Acetate",
      style: "Classic",
      price: "",
      stock_status: "IN_STOCK",
      description: "",
      image_url: "",
      additional_image_1: "",
      additional_image_2: "",
    });
    setPrimaryFile(null);
    setPrimaryPreview("");
    setAddFile1(null);
    setAddPreview1("");
    setAddFile2(null);
    setAddPreview2("");
    setVerifyingLens(false);
    setVerificationResult(null);
    setAutoAnalysis(null);
    setAutoAnalysisError(null);
    setAnalyzingUpload(false);
    setShapeManuallyEdited(false);
    setManualEdits({ color: false, name: false, description: false });
    setAcceptedSuggestions({});
    setConfirmedFrameShape("");
    setIsLensModalOpen(true);
  };

  const openEditLensModal = (frame: Frame) => {
    setEditingLensId(frame.id);
    setLensFormError(null);
    setLensForm({
      name: frame.name || "",
      brand: frame.brand || "",
      shape: frame.shape || "",
      category: frame.category || "Normal Glasses",
      color: frame.color || "",
      color_family: frame.color_family || "",
      size: frame.size || "Medium",
      material: frame.material || "Acetate",
      style: frame.style || "Classic",
      price: frame.price !== null && frame.price !== undefined ? String(frame.price) : "",
      stock_status: frame.stock_status || "IN_STOCK",
      description: frame.description || "",
      image_url: frame.image_url || "",
      additional_image_1: frame.additional_image_1 || "",
      additional_image_2: frame.additional_image_2 || "",
    });
    setPrimaryFile(null);
    setPrimaryPreview(resolveFrameImageSrc(frame.image_url, frame.shape, frame.color));
    setAddFile1(null);
    setAddPreview1(frame.additional_image_1 ? resolveFrameImageSrc(frame.additional_image_1, frame.shape, frame.color) : "");
    setAddFile2(null);
    setAddPreview2(frame.additional_image_2 ? resolveFrameImageSrc(frame.additional_image_2, frame.shape, frame.color) : "");
    setVerifyingLens(false);
    setVerificationResult(null);
    setAutoAnalysis(null);
    setAutoAnalysisError(null);
    setAnalyzingUpload(false);
    setShapeManuallyEdited(Boolean(frame.shape));
    setManualEdits({
      color: Boolean(frame.color),
      name: Boolean(frame.name),
      description: Boolean(frame.description),
    });
    setAcceptedSuggestions({});
    setConfirmedFrameShape(frame.shape || "");
    setIsLensModalOpen(true);
  };

  const runAutoFrameAnalysis = async (
    pFile: File | null,
    a1File: File | null,
    a2File: File | null,
    allowShapeAutoFill: boolean
  ) => {
    const files = [pFile, a1File, a2File].filter(Boolean) as File[];
    if (files.length === 0) return;

    setAnalyzingUpload(true);
    setAutoAnalysisError(null);
    try {
      const res = await adminAnalyzeLensImages(
        files,
        undefined,
        lensForm.brand.trim() || undefined,
        lensForm.category || "Normal Glasses"
      );
      setAutoAnalysis(res);

      const detectedShape = res?.detectedFrameShape || "";
      setLensForm((prev) => {
        const next = { ...prev };
        if (allowShapeAutoFill && detectedShape) {
          next.shape = detectedShape;
        }
        if ((!manualEdits.color || !prev.color.trim()) && res?.color && res.color !== "Unknown") {
          next.color = res.color;
          next.color_family = res.colorFamily || res.color;
        }
        if ((!manualEdits.name || !prev.name.trim()) && res?.suggestedName) {
          next.name = res.suggestedName;
        }
        if ((!manualEdits.description || !prev.description.trim()) && res?.suggestedDescription) {
          next.description = res.suggestedDescription;
        }
        if (res?.material && res.material !== "Unknown") {
          next.material = res.material;
        }
        if (res?.style) {
          next.style = res.style;
        }
        return next;
      });
    } catch (err: any) {
      setAutoAnalysis(null);
      setAutoAnalysisError(err?.message || "Automatic AI frame analysis failed. Please select Frame Shape manually.");
    } finally {
      setAnalyzingUpload(false);
    }
  };

  const handleImageSelect = (
    slot: "primary" | "add1" | "add2",
    file: File | null
  ) => {
    setLensFormError(null);
    if (!file) return;
    if (!ALLOWED_IMAGE_TYPES.includes(file.type.toLowerCase())) {
      setLensFormError("Unsupported image format. Please select PNG, JPG, JPEG, or WEBP.");
      return;
    }
    if (file.size > MAX_IMAGE_SIZE_BYTES) {
      setLensFormError("Image file is too large. Maximum allowed size is 10 MB.");
      return;
    }
    const previewUrl = URL.createObjectURL(file);
    let nextPrimary = primaryFile;
    let nextAdd1 = addFile1;
    let nextAdd2 = addFile2;

    if (slot === "primary") {
      nextPrimary = file;
      setPrimaryFile(file);
      setPrimaryPreview(previewUrl);
    } else if (slot === "add1") {
      nextAdd1 = file;
      setAddFile1(file);
      setAddPreview1(previewUrl);
    } else {
      nextAdd2 = file;
      setAddFile2(file);
      setAddPreview2(previewUrl);
    }

    // Immediately trigger AI detection when Primary Image is uploaded (or when additional views are added with a primary image)
    if (nextPrimary) {
      const allowAutoShape = slot === "primary" ? (!shapeManuallyEdited || !lensForm.shape.trim()) : !shapeManuallyEdited;
      void runAutoFrameAnalysis(nextPrimary, nextAdd1, nextAdd2, allowAutoShape);
    }
  };

  // Step 1: On Save Changes click -> run AI Image Analysis + External Research + Verification
  const handleSaveLens = async (e: React.FormEvent) => {
    e.preventDefault();
    setLensFormError(null);

    if (!lensForm.shape.trim()) {
      setLensFormError("Frame Shape is compulsory.");
      return;
    }
    if (!primaryFile && !lensForm.image_url) {
      setLensFormError("Primary Lens Image is compulsory.");
      return;
    }

    const parsedPrice = lensForm.price.trim() !== "" ? parseFloat(lensForm.price) : null;
    if (parsedPrice !== null && (Number.isNaN(parsedPrice) || parsedPrice < 0)) {
      setLensFormError("Amount / Price must be a valid non-negative number.");
      return;
    }

    try {
      setVerifyingLens(true);
      const filesToVerify = [primaryFile, addFile1, addFile2].filter(Boolean) as File[];
      const res = await adminVerifyLens({
        files: filesToVerify,
        existingImageUrl: lensForm.image_url || undefined,
        frameId: editingLensId,
        shape: lensForm.shape.trim(),
        brand: lensForm.brand.trim(),
        name: lensForm.name.trim(),
        color: lensForm.color.trim(),
        size: lensForm.size,
        material: lensForm.material,
        style: lensForm.style,
        price: lensForm.price.trim(),
        description: lensForm.description.trim(),
      });

      // Default: accept auto-fill suggestions for blank fields (name/description/blank color),
      // while leaving mismatch overrides for explicit Admin review/approval.
      const initialAccepted: Record<string, boolean> = {};
      (res.suggestions || []).forEach((s: any) => {
        const isBlankFill = s.enteredValue === "Blank" || s.enteredValue === "";
        initialAccepted[s.field] = isBlankFill;
      });
      setAcceptedSuggestions(initialAccepted);
      setConfirmedFrameShape(lensForm.shape.trim());
      setVerificationResult(res);
    } catch (err: any) {
      setLensFormError(err.message || "AI verification failed. Please check the image and try again.");
    } finally {
      setVerifyingLens(false);
    }
  };

  const applyAcceptedSuggestionsToForm = (res: any, acceptedMap: Record<string, boolean>) => {
    const next = { ...lensForm };
    (res?.suggestions || []).forEach((s: any) => {
      if (acceptedMap[s.field] && s.suggestedValue) {
        if (s.field === "shape") next.shape = s.suggestedValue;
        if (s.field === "color") {
          next.color = s.suggestedValue;
          next.color_family = res.aiDetected?.colorFamily || s.suggestedValue;
        }
        if (s.field === "material") next.material = s.suggestedValue;
        if (s.field === "name") next.name = s.suggestedValue;
        if (s.field === "description") next.description = s.suggestedValue;
      }
    });
    return next;
  };

  const handleAcceptAllSuggestions = () => {
    if (!verificationResult) return;
    const allTrue: Record<string, boolean> = {};
    let nextShape = confirmedFrameShape || lensForm.shape.trim();
    (verificationResult.suggestions || []).forEach((s: any) => {
      allTrue[s.field] = true;
      if (s.field === "shape" && s.suggestedValue) {
        nextShape = s.suggestedValue;
      }
    });
    setAcceptedSuggestions(allTrue);
    setConfirmedFrameShape(nextShape);
  };

  const handleEditFromVerification = () => {
    if (verificationResult) {
      const updated = applyAcceptedSuggestionsToForm(verificationResult, acceptedSuggestions);
      if (confirmedFrameShape) updated.shape = confirmedFrameShape;
      setLensForm(updated);
    }
    setVerificationResult(null);
  };

  // Step 2: Final Admin Approval -> Save Verified Product to Database
  const handleSaveVerifiedProduct = async () => {
    if (!verificationResult) return;
    setLensFormError(null);

    try {
      setSubmittingLens(true);
      let primaryUrl = lensForm.image_url;
      let addUrl1 = lensForm.additional_image_1 || null;
      let addUrl2 = lensForm.additional_image_2 || null;

      const finalForm = applyAcceptedSuggestionsToForm(verificationResult, acceptedSuggestions);
      const targetCategory = finalForm.category || productCategoryTab || "Normal Glasses";
      if (primaryFile) {
        const up = await adminUploadLensImage(primaryFile, targetCategory);
        primaryUrl = up.url;
      }
      if (addFile1) {
        const up1 = await adminUploadLensImage(addFile1, targetCategory);
        addUrl1 = up1.url;
      }
      if (addFile2) {
        const up2 = await adminUploadLensImage(addFile2, targetCategory);
        addUrl2 = up2.url;
      }

      const parsedPrice = finalForm.price.trim() !== "" ? parseFloat(finalForm.price) : null;
      const aiDet = verificationResult.aiDetected || {};
      const extRes = verificationResult.externalResearch || {};
      const originalAiPred = verificationResult.originalAiPrediction || aiDet.frameShape || "Other / Unknown";
      const adminConfirmedShape = (confirmedFrameShape || finalForm.shape || "").trim();

      const resolvedColor =
        finalForm.color.trim() ||
        (aiDet.color && aiDet.color !== "Unknown" ? aiDet.color : "Unknown");
      const resolvedColorFamily =
        finalForm.color_family.trim() ||
        (resolvedColor !== "Unknown" ? aiDet.colorFamily || resolvedColor : "Classic");

      const wasCorrected =
        originalAiPred.toLowerCase() !== adminConfirmedShape.toLowerCase() &&
        originalAiPred !== "Other / Unknown";

      const unresolvedMismatch = (verificationResult.comparisons || []).some(
        (c: any) => c.status === "Mismatch" && !acceptedSuggestions[c.field] && c.field !== "shape"
      );
      const finalVerificationStatus = wasCorrected
        ? "Corrected by Admin"
        : unresolvedMismatch
        ? "Mismatch (Admin Override)"
        : verificationResult.verificationStatus === "Mismatch"
        ? "Verified"
        : verificationResult.verificationStatus;

      const compatibilityPayload: Record<string, any> = {
        verificationStatus: finalVerificationStatus,
        visualStatus: verificationResult.visualStatus,
        researchStatus: verificationResult.researchStatus,
        originalAiPrediction: originalAiPred,
        adminConfirmedShape,
        uncertainFields: verificationResult.uncertainFields || [],
        researchSources: (extRes.sources || []).map((s: any) => ({
          title: s.title,
          url: s.url,
          domain: s.domain,
          isOfficialOrCatalog: s.isOfficialOrCatalog,
        })),
        rimType: aiDet.rimType,
        designCategory: aiDet.designCategory,
        visualProportions: aiDet.visualProportions,
        viewsAnalyzed: aiDet.viewsAnalyzed,
        aiAnalysis: aiDet,
      };
      if (extRes.extractedFacts?.dimensions) {
        compatibilityPayload.dimensions = extRes.extractedFacts.dimensions;
      }

      const payload = {
        name: finalForm.name.trim() || aiDet.suggestedName || undefined,
        brand: finalForm.brand.trim(),
        shape: adminConfirmedShape,
        category: finalForm.category || "Normal Glasses",
        color: resolvedColor,
        color_family: resolvedColorFamily,
        size: finalForm.size,
        material: finalForm.material,
        style: aiDet.style || finalForm.style,
        price: parsedPrice,
        stock_status: finalForm.stock_status,
        description: finalForm.description.trim() || aiDet.suggestedDescription || undefined,
        image_url: primaryUrl,
        additional_image_1: addUrl1,
        additional_image_2: addUrl2,
        compatibility: compatibilityPayload,
      };

      if (editingLensId) {
        await adminUpdateFrame(editingLensId, payload);
        setSaveMessage("Verified lens updated and synchronized with catalog & AI recommendations.");
      } else {
        await adminCreateFrame(payload);
        setSaveMessage("Verified lens saved and synchronized with Home page & AI recommendations.");
      }

      setVerificationResult(null);
      setIsLensModalOpen(false);
      await loadData();
      setTimeout(() => setSaveMessage(null), 4000);
    } catch (err: any) {
      setLensFormError(err.message || "Failed to save verified lens.");
    } finally {
      setSubmittingLens(false);
    }
  };

  const confirmDeleteLens = async () => {
    if (!deleteTarget) return;
    try {
      setDeleting(true);
      await adminDeleteFrame(deleteTarget.id);
      setFrames((prev) => prev.filter((f) => f.id !== deleteTarget.id));
      setSaveMessage(`Lens '${deleteTarget.name}' deleted from database.`);
      setDeleteTarget(null);
      setTimeout(() => setSaveMessage(null), 4000);
    } catch (e: any) {
      setErrorMessage("Delete failed: " + (e.message || "Unknown error"));
      setTimeout(() => setErrorMessage(null), 4000);
    } finally {
      setDeleting(false);
    }
  };

  const handleLogout = async () => {
    await adminLogout();
    router.replace("/");
  };

  const handleSaveWeights = async () => {
    try {
      await updateAdminRules(weights);
      setSaveMessage("Recommendation algorithm weights updated successfully.");
      setTimeout(() => setSaveMessage(null), 3000);
    } catch (e: any) {
      setErrorMessage("Update failed: " + e.message);
      setTimeout(() => setErrorMessage(null), 4000);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8 space-y-8">
      {/* Admin Header */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between border-b border-luxury-border/60 pb-6 gap-4">
        <div className="space-y-2">
          <div className="inline-flex items-center gap-2 rounded-full border border-luxury-accent/30 bg-luxury-card px-3 py-1 text-xs font-semibold text-luxury-goldLight">
            <Shield className="h-3.5 w-3.5 text-luxury-accent" />
            <span>Optical Staff & Admin Control Center</span>
          </div>
          <h1 className="font-serif text-3xl sm:text-5xl font-bold text-white">
            Platform Administration
          </h1>
          <p className="text-sm text-slate-300 font-light">
            Manage spectacle inventory, calibrate AI scoring weights, and inspect consultation metrics.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => loadData(true)}
            disabled={refreshing}
            className="flex items-center gap-2 rounded-full border border-luxury-border bg-luxury-card px-4 py-2 text-xs font-semibold text-slate-300 hover:text-white disabled:opacity-60 disabled:cursor-not-allowed transition-opacity"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`} />
            {refreshing ? "Refreshing…" : "Refresh Data"}
          </button>

          <button
            onClick={handleLogout}
            className="flex items-center gap-2 rounded-full border border-red-500/40 bg-red-950/30 px-4 py-2 text-xs font-semibold text-red-200 hover:bg-red-950/60 hover:text-white transition-colors"
          >
            <LogOut className="h-3.5 w-3.5" />
            Logout
          </button>
        </div>
      </div>

      {errorMessage && (
        <div className="rounded-xl border border-red-500/40 bg-red-950/40 p-4 text-xs font-semibold flex items-center gap-2 text-red-200">
          <AlertCircle className="h-4 w-4 text-red-400" />
          {errorMessage}
        </div>
      )}

      {saveMessage && (
        <div className={`rounded-xl border p-4 text-xs font-semibold flex items-center gap-2 ${
          saveMessage.toLowerCase().includes("failed")
            ? "border-red-500/40 bg-red-950/40 text-red-200"
            : "border-emerald-500/40 bg-emerald-950/40 text-emerald-200"
        }`}>
          {saveMessage.toLowerCase().includes("failed")
            ? <AlertCircle className="h-4 w-4 text-red-400" />
            : <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          }
          {saveMessage}
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex border-b border-luxury-border gap-6 text-sm font-medium">
        <button
          onClick={() => setActiveTab("overview")}
          className={`pb-3 flex items-center gap-2 transition-colors border-b-2 ${
            activeTab === "overview"
              ? "border-luxury-accent text-luxury-accent font-semibold"
              : "border-transparent text-slate-400 hover:text-white"
          }`}
        >
          <BarChart3 className="h-4 w-4" /> Overview & Metrics
        </button>
        <button
          onClick={() => setActiveTab("frames")}
          className={`pb-3 flex items-center gap-2 transition-colors border-b-2 ${
            activeTab === "frames"
              ? "border-luxury-accent text-luxury-accent font-semibold"
              : "border-transparent text-slate-400 hover:text-white"
          }`}
        >
          <Glasses className="h-4 w-4" /> Frame Inventory ({frames.length})
        </button>
        <button
          onClick={() => setActiveTab("weights")}
          className={`pb-3 flex items-center gap-2 transition-colors border-b-2 ${
            activeTab === "weights"
              ? "border-luxury-accent text-luxury-accent font-semibold"
              : "border-transparent text-slate-400 hover:text-white"
          }`}
        >
          <Sliders className="h-4 w-4" /> Recommendation Weights
        </button>
      </div>

      {/* 1. OVERVIEW & METRICS TAB */}
      {activeTab === "overview" && (
        <div className="space-y-8">
          {/* Key Stat Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="glass-panel rounded-2xl p-6 border border-luxury-border space-y-2">
              <span className="text-xs uppercase font-bold tracking-wider text-slate-400">
                Total Face Scans
              </span>
              <div className="text-3xl font-bold text-white">
                {analytics?.totalAnalyses || 0}
              </div>
              <p className="text-[11px] text-emerald-400 flex items-center gap-1">
                <TrendingUp className="h-3.5 w-3.5" /> 100% Privacy Adherent
              </p>
            </div>

            <div className="glass-panel rounded-2xl p-6 border border-luxury-border space-y-2">
              <span className="text-xs uppercase font-bold tracking-wider text-slate-400">
                Avg Photo Quality
              </span>
              <div className="text-3xl font-bold text-luxury-accent">
                {analytics?.averageQualityScore || 92}%
              </div>
              <p className="text-[11px] text-slate-400">
                Resolution, blur, and lighting
              </p>
            </div>

            <div className="glass-panel rounded-2xl p-6 border border-luxury-border space-y-2">
              <span className="text-xs uppercase font-bold tracking-wider text-slate-400">
                Frames in Catalog
              </span>
              <div className="text-3xl font-bold text-white">
                {analytics?.totalFramesInCatalog || frames.length}
              </div>
              <p className="text-[11px] text-slate-400">
                12 optical silhouette categories
              </p>
            </div>

            <div className="glass-panel rounded-2xl p-6 border border-luxury-border space-y-2">
              <span className="text-xs uppercase font-bold tracking-wider text-slate-400">
                System Status
              </span>
              <div className="text-3xl font-bold text-emerald-400">
                Online
              </div>
              <p className="text-[11px] text-slate-400">
                FastAPI + CV Pipeline Ready
              </p>
            </div>
          </div>

          {/* Popular Face Shapes Breakdown */}
          <div className="glass-panel rounded-2xl p-6 border border-luxury-border space-y-4">
            <h3 className="font-serif text-xl font-bold text-white">
              Most Frequently Recommended Face Shapes
            </h3>
            <div className="space-y-3">
              {(analytics?.popularShapes || [
                { shape: "OVAL", count: 18 },
                { shape: "ROUND", count: 12 },
                { shape: "SQUARE", count: 8 },
                { shape: "HEART", count: 6 },
              ]).map((item: any) => (
                <div key={item.shape} className="space-y-1">
                  <div className="flex justify-between text-xs text-slate-300">
                    <span className="font-semibold">{item.shape}</span>
                    <span>{item.count} analyses</span>
                  </div>
                  <div className="h-2 w-full bg-luxury-dark rounded-full overflow-hidden">
                    <div
                      className="h-full bg-luxury-accent rounded-full"
                      style={{ width: `${Math.min(100, item.count * 8)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* 2. FRAME / LENS MANAGEMENT TAB */}
      {activeTab === "frames" && (() => {
        const normalFramesList = frames.filter(
          (f) => !(f.category || "Normal Glasses").toLowerCase().includes("sun")
        );
        const sunglassesFramesList = frames.filter(
          (f) => (f.category || "Normal Glasses").toLowerCase().includes("sun")
        );
        const visibleFrames =
          productCategoryTab === "Sunglasses" ? sunglassesFramesList : normalFramesList;
        const isSunTab = productCategoryTab === "Sunglasses";

        return (
          <div className="space-y-6">
            {/* Independent Category Management Switcher */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="inline-flex rounded-2xl border border-luxury-border bg-luxury-card/80 p-1 gap-1 w-fit">
                <button
                  type="button"
                  onClick={() => setProductCategoryTab("Normal Glasses")}
                  className={`flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition-all ${
                    !isSunTab
                      ? "bg-luxury-accent text-luxury-dark shadow-md"
                      : "text-slate-300 hover:text-white hover:bg-luxury-dark/60"
                  }`}
                >
                  <Glasses className="h-3.5 w-3.5" />
                  Normal Glasses Management ({normalFramesList.length})
                </button>
                <button
                  type="button"
                  onClick={() => setProductCategoryTab("Sunglasses")}
                  className={`flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition-all ${
                    isSunTab
                      ? "bg-amber-400 text-slate-950 shadow-md"
                      : "text-slate-300 hover:text-white hover:bg-luxury-dark/60"
                  }`}
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  Sunglasses Management ({sunglassesFramesList.length})
                </button>
              </div>

              <button
                onClick={() => openAddLensModal(productCategoryTab)}
                className="gold-gradient-btn flex items-center gap-2 rounded-full px-5 py-2.5 text-xs font-semibold shadow-md shadow-luxury-accent/20 w-fit"
              >
                <Plus className="h-4 w-4" /> {isSunTab ? "Add Sunglasses" : "Add Normal Glasses"}
              </button>
            </div>

            <div className="glass-panel rounded-2xl border border-luxury-border overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs text-slate-300">
                  <thead className="bg-luxury-card/80 text-[11px] uppercase tracking-wider text-slate-400 border-b border-luxury-border">
                    <tr>
                      <th className="px-4 py-4">Image</th>
                      <th className="px-4 py-4">Name</th>
                      <th className="px-4 py-4">Category</th>
                      <th className="px-4 py-4">Frame Shape</th>
                      <th className="px-4 py-4">Brand</th>
                      <th className="px-4 py-4">Amount</th>
                      <th className="px-4 py-4">Stock</th>
                      <th className="px-4 py-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-luxury-border/40">
                    {visibleFrames.length === 0 ? (
                      <tr>
                        <td colSpan={8} className="px-4 py-10 text-center text-slate-400">
                          No {isSunTab ? "sunglasses" : "normal glasses"} found in this category yet. Click{" "}
                          <strong className="text-white">
                            {isSunTab ? "Add Sunglasses" : "Add Normal Glasses"}
                          </strong>{" "}
                          to add one.
                        </td>
                      </tr>
                    ) : (
                      visibleFrames.map((f) => (
                        <tr key={f.id} className="hover:bg-luxury-card/50 transition-colors">
                          <td className="px-4 py-3">
                            <div className="h-10 w-16 rounded-lg bg-luxury-dark border border-luxury-border/50 flex items-center justify-center overflow-hidden p-1">
                              <img
                                src={resolveFrameImageSrc(f.image_url, f.shape, f.color)}
                                alt={f.name}
                                className="max-h-full max-w-full object-contain"
                              />
                            </div>
                          </td>
                          <td className="px-4 py-4">
                            <span className="font-semibold text-white block">{f.name}</span>
                            {f.compatibility?.verificationStatus && (
                              <span className="text-[10px] text-luxury-accent">
                                {f.compatibility.verificationStatus}
                              </span>
                            )}
                          </td>
                          <td className="px-4 py-4">
                            <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${
                              (f.category || "").toLowerCase().includes("sun")
                                ? "bg-amber-500/15 text-amber-300 border-amber-500/30"
                                : "bg-luxury-card text-slate-300 border-luxury-border"
                            }`}>
                              {f.category || "Normal Glasses"}
                            </span>
                          </td>
                          <td className="px-4 py-4">{f.shape}</td>
                          <td className="px-4 py-4">{f.brand || <span className="text-slate-500">—</span>}</td>
                          <td className="px-4 py-4 text-luxury-accent font-bold">
                            {f.price !== null && f.price !== undefined ? `$${Number(f.price).toFixed(2)}` : <span className="text-slate-500 font-normal">—</span>}
                          </td>
                          <td className="px-4 py-4">
                            <span className="px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 font-semibold text-[10px]">
                              {f.stock_status}
                            </span>
                          </td>
                          <td className="px-4 py-4 text-right whitespace-nowrap">
                            <button
                              onClick={() => openEditLensModal(f)}
                              className="p-1.5 rounded-lg text-slate-400 hover:text-luxury-accent hover:bg-luxury-card transition-colors mr-1"
                              title={`Edit ${isSunTab ? "sunglasses" : "lens"}`}
                            >
                              <Edit2 className="h-4 w-4" />
                            </button>
                            <button
                              onClick={() => setDeleteTarget({ id: f.id, name: f.name })}
                              className="p-1.5 rounded-lg text-slate-400 hover:text-red-400 hover:bg-luxury-card transition-colors"
                              title={`Delete ${isSunTab ? "sunglasses" : "lens"}`}
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        );
      })()}

      {/* 3. RECOMMENDATION WEIGHTS TAB */}
      {activeTab === "weights" && (
        <div className="glass-panel rounded-2xl p-8 border border-luxury-border space-y-6 max-w-3xl">
          <div className="space-y-1">
            <h3 className="font-serif text-2xl font-bold text-white">
              Recommendation Algorithm Weights
            </h3>
            <p className="text-xs text-slate-400">
              Calibrate the relative importance of aesthetic factors in the recommendation engine (must sum to 100%).
            </p>
          </div>

          <div className="space-y-5">
            {Object.entries(weights).map(([key, val]) => (
              <div key={key} className="space-y-1.5">
                <div className="flex justify-between text-xs">
                  <span className="capitalize text-slate-300 font-medium">
                    {key.replace(/([A-Z])/g, " $1")} Compatibility
                  </span>
                  <span className="text-luxury-accent font-bold">
                    {Math.round(val * 100)}%
                  </span>
                </div>
                <input
                  type="range"
                  min="0.0"
                  max="0.5"
                  step="0.05"
                  value={val}
                  onChange={(e) =>
                    setWeights({ ...weights, [key]: parseFloat(e.target.value) })
                  }
                  className="w-full accent-luxury-accent h-2 bg-luxury-dark rounded-lg cursor-pointer"
                />
              </div>
            ))}
          </div>

          <button
            onClick={handleSaveWeights}
            className="gold-gradient-btn flex items-center gap-2 rounded-full px-6 py-3 text-xs font-semibold shadow-lg shadow-luxury-accent/20"
          >
            <Save className="h-4 w-4" /> Save Calibrated Weights
          </button>
        </div>
      )}

      {/* Add / Edit Lens Modal & AI Verification Screen */}
      {isLensModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="glass-panel rounded-3xl p-6 sm:p-8 max-w-2xl w-full space-y-4 border border-luxury-border bg-luxury-dark max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-luxury-border pb-3">
              <h3 className="font-serif text-xl font-bold text-white flex items-center gap-2">
                {verificationResult ? (
                  <>
                    <Sparkles className="h-5 w-5 text-luxury-accent" />
                    AI Verification Result
                  </>
                ) : editingLensId ? (
                  lensForm.category === "Sunglasses" ? "Edit Sunglasses" : "Edit Normal Glasses"
                ) : (
                  lensForm.category === "Sunglasses" ? "Add Sunglasses" : "Add Normal Glasses"
                )}
              </h3>
              <button
                onClick={() => {
                  setVerificationResult(null);
                  setIsLensModalOpen(false);
                }}
                className="text-slate-400 hover:text-white p-1"
                aria-label="Close modal"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {lensFormError && (
              <div className="rounded-xl border border-red-500/40 bg-red-950/40 p-3 text-xs font-medium text-red-200 flex items-center gap-2">
                <AlertCircle className="h-4 w-4 text-red-400 shrink-0" />
                <span>{lensFormError}</span>
              </div>
            )}

            {verificationResult ? (
              /* STEP 2: AI VERIFICATION RESULT SCREEN BEFORE DATABASE APPROVAL */
              <div className="space-y-4 text-xs">
                {/* Status Banner */}
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-luxury-border bg-luxury-card/70 p-3.5">
                  <div className="flex items-center gap-2">
                    <span className="text-slate-400 font-medium">Verification Status:</span>
                    <span
                      className={`px-2.5 py-1 rounded-full text-[11px] font-bold ${
                        verificationResult.verificationStatus === "Verified"
                          ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                          : verificationResult.verificationStatus === "Mismatch"
                          ? "bg-red-500/20 text-red-300 border border-red-500/40"
                          : "bg-amber-500/20 text-amber-300 border border-amber-500/40"
                      }`}
                    >
                      {verificationResult.verificationStatus}
                    </span>
                  </div>
                  <div className="flex items-center gap-2 text-[11px]">
                    <span className="text-slate-400">External Research:</span>
                    <span className="font-semibold text-slate-200">
                      {verificationResult.researchStatus}
                    </span>
                  </div>
                </div>

                {/* Uploaded Image + Entered vs AI-Detected Summary */}
                <div className="grid grid-cols-1 sm:grid-cols-12 gap-3">
                  <div className="sm:col-span-4 rounded-2xl border border-luxury-border bg-luxury-card/60 p-3 flex flex-col items-center justify-center space-y-2">
                    <span className="text-[10px] uppercase tracking-wider text-slate-400 font-semibold">
                      Uploaded Product Image
                    </span>
                    <div className="h-28 w-full rounded-xl bg-luxury-dark border border-luxury-border/50 flex items-center justify-center overflow-hidden p-2">
                      {primaryPreview ? (
                        <img
                          src={primaryPreview}
                          alt="Uploaded lens product"
                          className="max-h-full max-w-full object-contain"
                        />
                      ) : (
                        <span className="text-[10px] text-slate-500">No preview</span>
                      )}
                    </div>
                    <span className="text-[10px] text-slate-400">
                      {verificationResult.aiDetected?.viewsAnalyzed || 1}{" "}
                      {(verificationResult.aiDetected?.viewsAnalyzed || 1) === 1 ? "view" : "views"} analyzed
                      {verificationResult.aiDetected?.isClaritySufficient === false && " • Low clarity"}
                    </span>
                  </div>

                  <div className="sm:col-span-4 rounded-2xl border border-luxury-border bg-luxury-card/60 p-3 space-y-1.5">
                    <span className="text-[10px] uppercase tracking-wider text-slate-400 font-semibold block">
                      Admin-Entered Details
                    </span>
                    <p><span className="text-slate-400">Frame Shape:</span> <strong className="text-white">{verificationResult.adminEntered?.shape || "—"}</strong></p>
                    <p><span className="text-slate-400">Brand:</span> <span className="text-white">{verificationResult.adminEntered?.brand || "—"}</span></p>
                    <p><span className="text-slate-400">Name:</span> <span className="text-white">{verificationResult.adminEntered?.name || "Auto-generate"}</span></p>
                    <p><span className="text-slate-400">Color:</span> <span className="text-white">{verificationResult.adminEntered?.color || "Auto-detect"}</span></p>
                    <p><span className="text-slate-400">Size:</span> <span className="text-white">{verificationResult.adminEntered?.size || "Medium"}</span></p>
                    <p>
                      <span className="text-slate-400">Amount:</span>{" "}
                      <span className="text-white">
                        {verificationResult.adminEntered?.price !== null && verificationResult.adminEntered?.price !== undefined
                          ? `$${verificationResult.adminEntered.price}`
                          : "—"}
                      </span>
                    </p>
                  </div>

                  <div className="sm:col-span-4 rounded-2xl border border-luxury-accent/30 bg-luxury-accent/5 p-3 space-y-1.5">
                    <span className="text-[10px] uppercase tracking-wider text-luxury-accent font-semibold block">
                      AI Visual Detection Summary
                    </span>
                    <p>
                      <span className="text-slate-400">Detected Frame Shape:</span>{" "}
                      <strong className="text-white">{verificationResult.aiDetected?.frameShape || "Other / Unknown"}</strong>
                      {verificationResult.aiDetected?.isClaritySufficient &&
                        typeof verificationResult.aiDetected?.frameShapeConfidence === "number" && (
                          <span className="text-[10px] text-luxury-accent ml-1">
                            ({Math.round(verificationResult.aiDetected.frameShapeConfidence * 100)}%)
                          </span>
                        )}
                    </p>
                    <p><span className="text-slate-400">Detected Colour:</span> <strong className="text-white">{verificationResult.aiDetected?.color || "Unknown"}</strong></p>
                    <p><span className="text-slate-400">Material / Rim:</span> <span className="text-white">{verificationResult.aiDetected?.material || "Unknown"} • {verificationResult.aiDetected?.rimType || "Unknown"}</span></p>
                    <p><span className="text-slate-400">Style:</span> <span className="text-white">{verificationResult.aiDetected?.style || "Classic"}</span></p>
                    {verificationResult.aiDetected?.visualProportions?.frameAspectRatio && (
                      <p className="text-[10px] text-slate-400 pt-0.5">
                        Visual proportions: ratio {verificationResult.aiDetected.visualProportions.frameAspectRatio}:1
                        {verificationResult.aiDetected.visualProportions.circularity
                          ? `, circ ${verificationResult.aiDetected.visualProportions.circularity}`
                          : ""}
                      </p>
                    )}
                  </div>
                </div>

                {/* Admin Frame Shape Confirmation / Correction Panel */}
                <div className="rounded-2xl border border-luxury-border bg-luxury-card/60 p-3.5 space-y-2.5">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div>
                      <span className="text-[11px] font-bold uppercase tracking-wider text-slate-200 block">
                        Confirm or Correct Frame Shape
                      </span>
                      <span className="text-[10px] text-slate-400">
                        AI Prediction: <strong className="text-white">{verificationResult.originalAiPrediction || verificationResult.aiDetected?.frameShape}</strong>
                        {" • "}Final selection is saved as the approved Frame Shape.
                      </span>
                    </div>
                    <SearchableShapeSelect
                      value={confirmedFrameShape}
                      onChange={setConfirmedFrameShape}
                      options={shapeOptions}
                      aiSuggested={verificationResult.originalAiPrediction || verificationResult.aiDetected?.frameShape}
                      ariaLabel="Confirmed Frame Shape"
                      placeholder="Search or enter confirmed shape..."
                      className="min-w-[220px]"
                    />
                  </div>
                  {(verificationResult.aiDetected?.alternativeShapes || []).length > 0 && (
                    <div className="flex flex-wrap items-center gap-1.5 pt-1">
                      <span className="text-[10px] text-slate-400 mr-1">Alternative shapes:</span>
                      {verificationResult.aiDetected.alternativeShapes.map((alt: string) => (
                        <button
                          key={alt}
                          type="button"
                          onClick={() => setConfirmedFrameShape(alt)}
                          className={`px-2.5 py-0.5 rounded-full text-[10px] font-semibold border transition-colors ${
                            confirmedFrameShape === alt
                              ? "bg-luxury-accent/20 border-luxury-accent text-luxury-accent"
                              : "bg-luxury-dark border-luxury-border text-slate-300 hover:text-white"
                          }`}
                        >
                          {alt}
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                {/* Detail Comparison & Mismatches */}
                <div className="rounded-2xl border border-luxury-border bg-luxury-card/50 p-3.5 space-y-2">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-slate-200 block">
                    Comparison & Verification Checks
                  </span>
                  <div className="space-y-2">
                    {(verificationResult.comparisons || []).map((cmp: any) => (
                      <div
                        key={cmp.field}
                        className={`rounded-xl border p-2.5 space-y-1 ${
                          cmp.status === "Mismatch"
                            ? "border-red-500/40 bg-red-950/25"
                            : cmp.status === "Needs Review"
                            ? "border-amber-500/40 bg-amber-950/20"
                            : "border-emerald-500/30 bg-emerald-950/15"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-white">{cmp.label}</span>
                          <span
                            className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                              cmp.status === "Mismatch"
                                ? "bg-red-500/20 text-red-300"
                                : cmp.status === "Needs Review"
                                ? "bg-amber-500/20 text-amber-300"
                                : "bg-emerald-500/20 text-emerald-300"
                            }`}
                          >
                            {cmp.status}
                          </span>
                        </div>
                        <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-slate-300">
                          <span>Entered: <strong>{cmp.enteredValue}</strong></span>
                          <span>AI Detected: <strong>{cmp.aiDetectedValue}</strong></span>
                          {cmp.researchValue && <span>Research: <strong>{cmp.researchValue}</strong></span>}
                        </div>
                        <p className="text-[11px] text-slate-400">{cmp.reason}</p>
                      </div>
                    ))}
                  </div>
                </div>

                {/* AI Suggestions with individual Accept / Reject */}
                {(verificationResult.suggestions || []).length > 0 && (
                  <div className="rounded-2xl border border-luxury-accent/40 bg-luxury-accent/5 p-3.5 space-y-2.5">
                    <div className="flex items-center justify-between">
                      <span className="text-[11px] font-bold uppercase tracking-wider text-luxury-accent">
                        AI Suggestions ({verificationResult.suggestions.length})
                      </span>
                      <button
                        type="button"
                        onClick={handleAcceptAllSuggestions}
                        className="text-[11px] font-semibold text-luxury-accent hover:underline"
                      >
                        Accept Suggestions
                      </button>
                    </div>
                    <div className="space-y-2">
                      {verificationResult.suggestions.map((sug: any) => {
                        const isAccepted = Boolean(acceptedSuggestions[sug.field]);
                        return (
                          <div
                            key={sug.field}
                            className="rounded-xl border border-luxury-border bg-luxury-dark/70 p-2.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                          >
                            <div className="space-y-0.5">
                              <p className="text-[11px] text-white font-semibold">
                                {sug.label}:{" "}
                                <span className="text-slate-400 line-through mr-1">{sug.enteredValue}</span>
                                → <span className="text-luxury-accent">{sug.suggestedValue}</span>
                              </p>
                              <p className="text-[10px] text-slate-400">{sug.reason}</p>
                            </div>
                            <div className="flex items-center gap-1.5 shrink-0">
                              <button
                                type="button"
                                onClick={() => {
                                  setAcceptedSuggestions((prev) => ({ ...prev, [sug.field]: true }));
                                  if (sug.field === "shape" && sug.suggestedValue) {
                                    setConfirmedFrameShape(sug.suggestedValue);
                                  }
                                }}
                                className={`px-2.5 py-1 rounded-lg text-[10px] font-semibold border transition-colors ${
                                  isAccepted
                                    ? "bg-emerald-500/20 border-emerald-500/50 text-emerald-300"
                                    : "bg-luxury-card border-luxury-border text-slate-300 hover:text-white"
                                }`}
                              >
                                <Check className="h-3 w-3 inline mr-1" />
                                Accept
                              </button>
                              <button
                                type="button"
                                onClick={() => {
                                  setAcceptedSuggestions((prev) => ({ ...prev, [sug.field]: false }));
                                  if (sug.field === "shape") {
                                    setConfirmedFrameShape(lensForm.shape.trim());
                                  }
                                }}
                                className={`px-2.5 py-1 rounded-lg text-[10px] font-semibold border transition-colors ${
                                  !isAccepted
                                    ? "bg-slate-700/60 border-slate-500 text-white"
                                    : "bg-luxury-card border-luxury-border text-slate-400 hover:text-white"
                                }`}
                              >
                                Reject
                              </button>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}

                {/* External Product Research Results */}
                <div className="rounded-2xl border border-luxury-border bg-luxury-card/50 p-3.5 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-bold uppercase tracking-wider text-slate-200">
                      External Product Research
                    </span>
                    <span className="text-[10px] text-slate-400">
                      {verificationResult.externalResearch?.researchStatus || "Research Unavailable"}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-300">
                    {verificationResult.externalResearch?.message}
                  </p>
                  {verificationResult.externalResearch?.extractedFacts?.dimensions && (
                    <p className="text-[11px] text-emerald-300">
                      Verified Dimensions Found:{" "}
                      {verificationResult.externalResearch.extractedFacts.dimensions.lensWidthMm}-
                      {verificationResult.externalResearch.extractedFacts.dimensions.bridgeWidthMm}-
                      {verificationResult.externalResearch.extractedFacts.dimensions.templeLengthMm} mm
                    </p>
                  )}
                  {(verificationResult.externalResearch?.sources || []).length > 0 && (
                    <div className="space-y-1.5 pt-1">
                      {verificationResult.externalResearch.sources.map((src: any, i: number) => (
                        <a
                          key={i}
                          href={src.url}
                          target="_blank"
                          rel="noreferrer"
                          className="block rounded-lg border border-luxury-border/70 bg-luxury-dark/70 p-2 hover:border-luxury-accent/50 transition-colors"
                        >
                          <div className="flex items-center justify-between gap-2 text-[11px] text-luxury-accent font-semibold">
                            <span className="truncate">{src.title}</span>
                            <ExternalLink className="h-3 w-3 shrink-0" />
                          </div>
                          <span className="text-[10px] text-slate-400 block">
                            {src.domain} {src.isOfficialOrCatalog ? "• Official / Optical Catalog" : ""}
                          </span>
                        </a>
                      ))}
                    </div>
                  )}
                </div>

                {/* Final Approval Actions */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-2">
                  <button
                    type="button"
                    onClick={handleAcceptAllSuggestions}
                    disabled={(verificationResult.suggestions || []).length === 0}
                    className="rounded-full border border-luxury-accent/40 bg-luxury-accent/10 py-2.5 px-3 font-semibold text-luxury-accent hover:bg-luxury-accent/20 disabled:opacity-40"
                  >
                    Accept Suggestions
                  </button>
                  <button
                    type="button"
                    onClick={handleEditFromVerification}
                    className="rounded-full border border-luxury-border py-2.5 px-3 font-semibold text-slate-200 hover:bg-luxury-card"
                  >
                    Edit Details
                  </button>
                  <button
                    type="button"
                    onClick={handleSaveVerifiedProduct}
                    disabled={submittingLens}
                    className="gold-gradient-btn rounded-full py-2.5 px-3 font-semibold disabled:opacity-60"
                  >
                    {submittingLens ? "Saving..." : "Save Verified Product"}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setVerificationResult(null);
                      setIsLensModalOpen(false);
                    }}
                    className="rounded-full border border-luxury-border py-2.5 px-3 font-semibold text-slate-400 hover:bg-luxury-card"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            ) : (
              /* STEP 1: ADD / EDIT LENS FORM (NO LENS SHAPE DROPDOWN) */
              <form onSubmit={handleSaveLens} noValidate className="space-y-4 text-xs">
                {/* Compulsory Frame Shape & Eyewear Category */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div className="space-y-1">
                    <label className="text-slate-300 font-medium">
                      Frame Shape <span className="text-red-400">*</span>
                    </label>
                    <SearchableShapeSelect
                      value={lensForm.shape}
                      onChange={(val) => {
                        setShapeManuallyEdited(true);
                        setLensForm({ ...lensForm, shape: val });
                      }}
                      options={shapeOptions}
                      aiSuggested={autoAnalysis?.detectedFrameShape || null}
                      ariaLabel="Frame Shape"
                      placeholder="Search or type custom frame shape..."
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="text-slate-300 font-medium">
                      Product Category <span className="text-red-400">*</span>
                    </label>
                    <select
                      value={lensForm.category}
                      onChange={(e) => setLensForm({ ...lensForm, category: e.target.value })}
                      className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none focus:border-luxury-accent"
                    >
                      <option value="Normal Glasses">Normal Glasses</option>
                      <option value="Sunglasses">Sunglasses</option>
                    </select>
                  </div>
                </div>

                {/* Image Upload Section: 1 Compulsory + 2 Optional */}
                <div className="space-y-2">
                  <label className="text-slate-300 font-medium block">
                    Lens Images (PNG, JPG, JPEG, WEBP — max 10 MB)
                  </label>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                    {/* Primary Image (Compulsory) */}
                    <div className="rounded-2xl border border-luxury-border bg-luxury-card/60 p-3 space-y-2">
                      <span className="text-[11px] font-semibold text-slate-200 block">
                        Primary Image <span className="text-red-400">*</span>
                      </span>
                      <div className="h-24 rounded-xl bg-luxury-dark border border-luxury-border/50 flex items-center justify-center overflow-hidden p-1">
                        {primaryPreview ? (
                          <img src={primaryPreview} alt="Primary preview" className="max-h-full max-w-full object-contain" />
                        ) : (
                          <span className="text-[10px] text-slate-500">No image selected</span>
                        )}
                      </div>
                      <label className="flex items-center justify-center gap-1.5 rounded-lg border border-luxury-accent/40 bg-luxury-accent/10 px-2.5 py-1.5 text-[11px] font-semibold text-luxury-accent cursor-pointer hover:bg-luxury-accent/20">
                        <Upload className="h-3.5 w-3.5" />
                        {primaryPreview ? "Replace" : "Upload"}
                        <input
                          type="file"
                          accept=".png,.jpg,.jpeg,.webp,image/png,image/jpeg,image/webp"
                          className="hidden"
                          onChange={(e) => handleImageSelect("primary", e.target.files?.[0] || null)}
                        />
                      </label>
                    </div>

                    {/* Additional Image 1 (Optional) */}
                    <div className="rounded-2xl border border-luxury-border bg-luxury-card/60 p-3 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-[11px] font-semibold text-slate-300">Additional Image 1</span>
                        {addPreview1 && (
                          <button
                            type="button"
                            onClick={() => {
                              setAddFile1(null);
                              setAddPreview1("");
                              setLensForm({ ...lensForm, additional_image_1: "" });
                            }}
                            className="text-[10px] text-red-400 hover:underline"
                          >
                            Remove
                          </button>
                        )}
                      </div>
                      <div className="h-24 rounded-xl bg-luxury-dark border border-luxury-border/50 flex items-center justify-center overflow-hidden p-1">
                        {addPreview1 ? (
                          <img src={addPreview1} alt="Additional 1 preview" className="max-h-full max-w-full object-contain" />
                        ) : (
                          <span className="text-[10px] text-slate-500">Optional</span>
                        )}
                      </div>
                      <label className="flex items-center justify-center gap-1.5 rounded-lg border border-luxury-border bg-luxury-dark px-2.5 py-1.5 text-[11px] font-medium text-slate-300 cursor-pointer hover:text-white">
                        <Upload className="h-3.5 w-3.5" />
                        {addPreview1 ? "Replace" : "Upload"}
                        <input
                          type="file"
                          accept=".png,.jpg,.jpeg,.webp,image/png,image/jpeg,image/webp"
                          className="hidden"
                          onChange={(e) => handleImageSelect("add1", e.target.files?.[0] || null)}
                        />
                      </label>
                    </div>

                    {/* Additional Image 2 (Optional) */}
                    <div className="rounded-2xl border border-luxury-border bg-luxury-card/60 p-3 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-[11px] font-semibold text-slate-300">Additional Image 2</span>
                        {addPreview2 && (
                          <button
                            type="button"
                            onClick={() => {
                              setAddFile2(null);
                              setAddPreview2("");
                              setLensForm({ ...lensForm, additional_image_2: "" });
                            }}
                            className="text-[10px] text-red-400 hover:underline"
                          >
                            Remove
                          </button>
                        )}
                      </div>
                      <div className="h-24 rounded-xl bg-luxury-dark border border-luxury-border/50 flex items-center justify-center overflow-hidden p-1">
                        {addPreview2 ? (
                          <img src={addPreview2} alt="Additional 2 preview" className="max-h-full max-w-full object-contain" />
                        ) : (
                          <span className="text-[10px] text-slate-500">Optional</span>
                        )}
                      </div>
                      <label className="flex items-center justify-center gap-1.5 rounded-lg border border-luxury-border bg-luxury-dark px-2.5 py-1.5 text-[11px] font-medium text-slate-300 cursor-pointer hover:text-white">
                        <Upload className="h-3.5 w-3.5" />
                        {addPreview2 ? "Replace" : "Upload"}
                        <input
                          type="file"
                          accept=".png,.jpg,.jpeg,.webp,image/png,image/jpeg,image/webp"
                          className="hidden"
                          onChange={(e) => handleImageSelect("add2", e.target.files?.[0] || null)}
                        />
                      </label>
                    </div>
                  </div>
                </div>

                {/* Automatic AI Visual Detection Summary (triggered immediately on image upload) */}
                {analyzingUpload && (
                  <div className="rounded-2xl border border-luxury-accent/40 bg-luxury-accent/10 p-3.5 flex items-center justify-between gap-3 text-xs text-luxury-goldLight">
                    <div className="flex items-center gap-3">
                      <div className="h-4 w-4 rounded-full border-2 border-luxury-accent/30 border-t-luxury-accent animate-spin shrink-0" />
                      <span>Analyzing uploaded spectacle image with AI to detect shape, colour, rim, and material...</span>
                    </div>
                    <span className="px-2 py-0.5 rounded-full bg-amber-500/20 border border-amber-500/40 text-amber-300 text-[10px] font-bold shrink-0">
                      Analyzing Image
                    </span>
                  </div>
                )}

                {autoAnalysisError && !analyzingUpload && (
                  <div className="rounded-2xl border border-red-500/40 bg-red-950/30 p-3 flex items-center justify-between gap-2 text-xs text-red-200">
                    <div className="flex items-start gap-2">
                      <AlertCircle className="h-4 w-4 text-red-400 shrink-0 mt-0.5" />
                      <span>{autoAnalysisError}</span>
                    </div>
                    <span className="px-2 py-0.5 rounded-full bg-red-500/20 border border-red-500/40 text-red-300 text-[10px] font-bold shrink-0">
                      Analysis Failed
                    </span>
                  </div>
                )}

                {autoAnalysis && !analyzingUpload && (
                  <div className="rounded-2xl border border-luxury-accent/30 bg-luxury-card/70 p-3.5 space-y-2.5 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-[11px] font-bold uppercase tracking-wider text-luxury-accent flex items-center gap-1.5">
                        <Sparkles className="h-3.5 w-3.5" /> AI Visual Detection Summary
                      </span>
                      {autoAnalysis.needsReview ? (
                        <span className="px-2 py-0.5 rounded-full bg-amber-500/20 border border-amber-500/40 text-amber-300 text-[10px] font-bold">
                          Low Confidence
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-full bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 text-[10px] font-bold">
                          Analysis Completed
                        </span>
                      )}
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5 text-[11px]">
                      <div>
                        <span className="text-slate-400 block">Detected Frame Shape</span>
                        <span className="font-semibold text-white">
                          {autoAnalysis.detectedFrameShape}
                          {autoAnalysis.isClaritySufficient && autoAnalysis.frameShapeConfidence
                            ? ` (${Math.round(autoAnalysis.frameShapeConfidence * 100)}%)`
                            : ""}
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-400 block">Detected Colour</span>
                        <span className="font-semibold text-white">
                          {autoAnalysis.color || "Unknown"}
                          {autoAnalysis.secondaryColor ? ` / ${autoAnalysis.secondaryColor}` : ""}
                          {autoAnalysis.isClaritySufficient && autoAnalysis.colorConfidence
                            ? ` (${Math.round(autoAnalysis.colorConfidence * 100)}%)`
                            : ""}
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-400 block">Frame Construction</span>
                        <span className="font-semibold text-white">{autoAnalysis.rimType || "Unknown"}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 block">Material (visual estimate)</span>
                        <span className="font-semibold text-white">
                          {autoAnalysis.material || "Unknown"}
                          {autoAnalysis.isClaritySufficient && autoAnalysis.materialConfidence
                            ? ` (${Math.round(autoAnalysis.materialConfidence * 100)}%)`
                            : ""}
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-400 block">Style</span>
                        <span className="font-semibold text-white">{autoAnalysis.style || "Classic"}</span>
                      </div>
                      {autoAnalysis.lensTint ? (
                        <div>
                          <span className="text-slate-400 block">Lens Tint (Sunglasses)</span>
                          <span className="font-semibold text-amber-300">{autoAnalysis.lensTint}</span>
                        </div>
                      ) : (
                        <div>
                          <span className="text-slate-400 block">Suggested Product Name</span>
                          <span className="font-semibold text-white truncate block">{autoAnalysis.suggestedName || "—"}</span>
                        </div>
                      )}
                    </div>

                    {lensForm.shape &&
                      autoAnalysis.detectedFrameShape &&
                      autoAnalysis.detectedFrameShape !== "Other / Unknown" &&
                      lensForm.shape.toLowerCase() !== autoAnalysis.detectedFrameShape.toLowerCase() && (
                        <div className="rounded-xl border border-amber-500/35 bg-amber-950/25 p-2.5 flex flex-wrap items-center justify-between gap-2 text-[11px]">
                          <span className="text-amber-200">
                            Selected: <strong>{lensForm.shape}</strong> • AI Prediction:{" "}
                            <strong>{autoAnalysis.detectedFrameShape}</strong>
                          </span>
                          <button
                            type="button"
                            onClick={() => {
                              setShapeManuallyEdited(false);
                              setLensForm((prev) => ({ ...prev, shape: autoAnalysis.detectedFrameShape }));
                            }}
                            className="px-2.5 py-1 rounded-full bg-luxury-accent/20 border border-luxury-accent/40 text-luxury-accent font-semibold hover:bg-luxury-accent/30"
                          >
                            Use AI Shape
                          </button>
                        </div>
                      )}

                    {(autoAnalysis.alternativeShapes || []).length > 0 && (
                      <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
                        <span className="text-[10px] text-slate-400">2nd / 3rd Predictions:</span>
                        {autoAnalysis.alternativeShapes.slice(0, 2).map((alt: string, idx: number) => {
                          const altScore = autoAnalysis.shapeScores?.[alt];
                          const pctLabel = typeof altScore === "number" && autoAnalysis.isClaritySufficient
                            ? ` (${Math.round(altScore * 100)}%)`
                            : "";
                          return (
                            <button
                              key={alt}
                              type="button"
                              onClick={() => {
                                setShapeManuallyEdited(true);
                                setLensForm((prev) => ({ ...prev, shape: alt }));
                              }}
                              className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border transition-colors ${
                                lensForm.shape.toLowerCase() === alt.toLowerCase()
                                  ? "bg-luxury-accent/20 border-luxury-accent text-luxury-accent"
                                  : "bg-luxury-dark border-luxury-border text-slate-300 hover:text-white"
                              }`}
                            >
                              {idx === 0 ? "2nd" : "3rd"}: {alt}{pctLabel}
                            </button>
                          );
                        })}
                      </div>
                    )}
                  </div>
                )}

                {/* Optional Fields */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div className="space-y-1">
                    <label className="text-slate-300 font-medium">Brand Name (Optional)</label>
                    <input
                      type="text"
                      value={lensForm.brand}
                      onChange={(e) => setLensForm({ ...lensForm, brand: e.target.value })}
                      placeholder="e.g. Ray-Ban, Essilor"
                      className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none focus:border-luxury-accent"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="text-slate-300 font-medium">Amount / Price ($) (Optional)</label>
                    <input
                      type="number"
                      step="0.01"
                      min="0"
                      value={lensForm.price}
                      onChange={(e) => setLensForm({ ...lensForm, price: e.target.value })}
                      placeholder="Leave empty if not specified"
                      className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none focus:border-luxury-accent"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div className="space-y-1">
                    <label className="text-slate-300 font-medium">Lens / Frame Name (Optional)</label>
                    <input
                      type="text"
                      value={lensForm.name}
                      onChange={(e) => {
                        setManualEdits((prev) => ({ ...prev, name: e.target.value.trim().length > 0 }));
                        setLensForm({ ...lensForm, name: e.target.value });
                      }}
                      placeholder="AI-suggested if blank"
                      className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none focus:border-luxury-accent"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="text-slate-300 font-medium">Color (AI-Verified)</label>
                    <input
                      type="text"
                      value={lensForm.color}
                      onChange={(e) => {
                        setManualEdits((prev) => ({ ...prev, color: e.target.value.trim().length > 0 }));
                        setLensForm({ ...lensForm, color: e.target.value, color_family: e.target.value });
                      }}
                      placeholder="Leave blank or enter color"
                      className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="text-slate-300 font-medium">Size</label>
                    <select
                      value={lensForm.size}
                      onChange={(e) => setLensForm({ ...lensForm, size: e.target.value })}
                      className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none"
                    >
                      <option value="Small">Small</option>
                      <option value="Medium">Medium</option>
                      <option value="Large">Large</option>
                    </select>
                  </div>
                </div>

                <div className="space-y-1">
                  <label className="text-slate-300 font-medium">Description (Optional)</label>
                  <textarea
                    rows={2}
                    value={lensForm.description}
                    onChange={(e) => {
                      setManualEdits((prev) => ({ ...prev, description: e.target.value.trim().length > 0 }));
                      setLensForm({ ...lensForm, description: e.target.value });
                    }}
                    placeholder="AI-suggested after Save Changes if left blank"
                    className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none"
                  />
                </div>

                <div className="flex gap-3 pt-3">
                  <button
                    type="button"
                    onClick={() => setIsLensModalOpen(false)}
                    className="flex-1 rounded-full border border-luxury-border py-2.5 font-semibold text-slate-400 hover:bg-luxury-card"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={verifyingLens}
                    className="flex-1 gold-gradient-btn rounded-full py-2.5 font-semibold disabled:opacity-60"
                  >
                    {verifyingLens ? "Analyzing & Researching..." : "Save Changes"}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}

      {/* Delete Confirmation Dialog */}
      {deleteTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="glass-panel rounded-3xl p-6 max-w-md w-full space-y-4 border border-luxury-border bg-luxury-dark">
            <h3 className="font-serif text-xl font-bold text-white">Confirm Lens Deletion</h3>
            <p className="text-xs text-slate-300 leading-relaxed">
              Are you sure you want to delete <strong className="text-white">{deleteTarget.name}</strong>? This will remove it from the catalog, customer Home page, and AI recommendations.
            </p>
            <div className="flex gap-3 pt-2">
              <button
                type="button"
                disabled={deleting}
                onClick={() => setDeleteTarget(null)}
                className="flex-1 rounded-full border border-luxury-border py-2.5 text-xs font-semibold text-slate-300 hover:bg-luxury-card"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={deleting}
                onClick={confirmDeleteLens}
                className="flex-1 rounded-full bg-red-600 hover:bg-red-500 py-2.5 text-xs font-semibold text-white disabled:opacity-60"
              >
                {deleting ? "Deleting..." : "Delete Lens"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
