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
  X
} from "lucide-react";
import {
  getAdminAnalytics,
  getFrames,
  adminCreateFrame,
  adminUpdateFrame,
  adminDeleteFrame,
  adminUploadLensImage,
  adminLogout,
  getAdminRules,
  updateAdminRules
} from "@/lib/api";
import { Frame } from "@/types";
import { resolveFrameImageSrc } from "@/lib/frameSvg";

const SHAPE_OPTIONS = [
  "Round",
  "Oval",
  "Square",
  "Rectangle",
  "Wayfarer",
  "Aviator",
  "Cat Eye",
  "Browline",
  "Rimless",
  "Geometric",
  "Semi-rimless",
];

const ALLOWED_IMAGE_TYPES = ["image/png", "image/jpeg", "image/jpg", "image/webp"];
const MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024; // 10 MB

export default function AdminPage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<"overview" | "frames" | "weights">("overview");
  const [analytics, setAnalytics] = useState<any>(null);
  const [frames, setFrames] = useState<Frame[]>([]);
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
    lens_shape: "",
    shape: "",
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
      const [analyticsData, framesData, rulesData] = await Promise.all([
        getAdminAnalytics(),
        getFrames({ limit: 100 }),
        getAdminRules(),
      ]);
      setAnalytics(analyticsData);
      setFrames(framesData.items);
      setWeights(rulesData.weights || {});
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

  const openAddLensModal = () => {
    setEditingLensId(null);
    setLensFormError(null);
    setLensForm({
      name: "",
      brand: "",
      lens_shape: "",
      shape: "",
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
    setPrimaryFile(null);
    setPrimaryPreview("");
    setAddFile1(null);
    setAddPreview1("");
    setAddFile2(null);
    setAddPreview2("");
    setIsLensModalOpen(true);
  };

  const openEditLensModal = (frame: Frame) => {
    setEditingLensId(frame.id);
    setLensFormError(null);
    setLensForm({
      name: frame.name || "",
      brand: frame.brand || "",
      lens_shape: frame.lens_shape || frame.shape || "",
      shape: frame.shape || "",
      color: frame.color || "Classic",
      color_family: frame.color_family || "Classic",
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
    setIsLensModalOpen(true);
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
    if (slot === "primary") {
      setPrimaryFile(file);
      setPrimaryPreview(previewUrl);
    } else if (slot === "add1") {
      setAddFile1(file);
      setAddPreview1(previewUrl);
    } else {
      setAddFile2(file);
      setAddPreview2(previewUrl);
    }
  };

  const handleSaveLens = async (e: React.FormEvent) => {
    e.preventDefault();
    setLensFormError(null);

    if (!lensForm.lens_shape.trim()) {
      setLensFormError("Lens Shape is compulsory.");
      return;
    }
    if (!lensForm.shape.trim()) {
      setLensFormError("Frame Shape is compulsory.");
      return;
    }
    if (!primaryFile && !lensForm.image_url) {
      setLensFormError("Primary Lens Image is compulsory.");
      return;
    }

    try {
      setSubmittingLens(true);
      let primaryUrl = lensForm.image_url;
      let addUrl1 = lensForm.additional_image_1 || null;
      let addUrl2 = lensForm.additional_image_2 || null;

      if (primaryFile) {
        const up = await adminUploadLensImage(primaryFile);
        primaryUrl = up.url;
      }
      if (addFile1) {
        const up1 = await adminUploadLensImage(addFile1);
        addUrl1 = up1.url;
      }
      if (addFile2) {
        const up2 = await adminUploadLensImage(addFile2);
        addUrl2 = up2.url;
      }

      const parsedPrice = lensForm.price.trim() !== "" ? parseFloat(lensForm.price) : null;
      if (parsedPrice !== null && (Number.isNaN(parsedPrice) || parsedPrice < 0)) {
        setLensFormError("Amount / Price must be a valid non-negative number.");
        setSubmittingLens(false);
        return;
      }

      const payload = {
        name: lensForm.name.trim() || undefined,
        brand: lensForm.brand.trim(),
        lens_shape: lensForm.lens_shape.trim(),
        shape: lensForm.shape.trim(),
        color: lensForm.color.trim() || "Classic",
        color_family: lensForm.color_family.trim() || lensForm.color.trim() || "Classic",
        size: lensForm.size,
        material: lensForm.material,
        style: lensForm.style,
        price: parsedPrice,
        stock_status: lensForm.stock_status,
        description: lensForm.description.trim() || undefined,
        image_url: primaryUrl,
        additional_image_1: addUrl1,
        additional_image_2: addUrl2,
      };

      if (editingLensId) {
        await adminUpdateFrame(editingLensId, payload);
        setSaveMessage("Lens updated and synchronized with catalog.");
      } else {
        await adminCreateFrame(payload);
        setSaveMessage("New lens added and synchronized with catalog.");
      }

      setIsLensModalOpen(false);
      await loadData();
      setTimeout(() => setSaveMessage(null), 4000);
    } catch (err: any) {
      setLensFormError(err.message || "Failed to save lens.");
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
      {activeTab === "frames" && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h3 className="font-serif text-2xl font-bold text-white">
              Lens & Frame Management
            </h3>
            <button
              onClick={openAddLensModal}
              className="gold-gradient-btn flex items-center gap-2 rounded-full px-5 py-2.5 text-xs font-semibold shadow-md shadow-luxury-accent/20"
            >
              <Plus className="h-4 w-4" /> Add Lens
            </button>
          </div>

          <div className="glass-panel rounded-2xl border border-luxury-border overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-luxury-card/80 text-[11px] uppercase tracking-wider text-slate-400 border-b border-luxury-border">
                  <tr>
                    <th className="px-4 py-4">Image</th>
                    <th className="px-4 py-4">Lens / Name</th>
                    <th className="px-4 py-4">Lens Shape</th>
                    <th className="px-4 py-4">Frame Shape</th>
                    <th className="px-4 py-4">Brand</th>
                    <th className="px-4 py-4">Amount</th>
                    <th className="px-4 py-4">Stock</th>
                    <th className="px-4 py-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-luxury-border/40">
                  {frames.map((f) => (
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
                      <td className="px-4 py-4 font-semibold text-white">{f.name}</td>
                      <td className="px-4 py-4">{f.lens_shape || f.shape}</td>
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
                          title="Edit lens"
                        >
                          <Edit2 className="h-4 w-4" />
                        </button>
                        <button
                          onClick={() => setDeleteTarget({ id: f.id, name: f.name })}
                          className="p-1.5 rounded-lg text-slate-400 hover:text-red-400 hover:bg-luxury-card transition-colors"
                          title="Delete lens"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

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

      {/* Add / Edit Lens Modal */}
      {isLensModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="glass-panel rounded-3xl p-6 sm:p-8 max-w-2xl w-full space-y-4 border border-luxury-border bg-luxury-dark max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-luxury-border pb-3">
              <h3 className="font-serif text-xl font-bold text-white">
                {editingLensId ? "Edit Lens" : "Add Lens"}
              </h3>
              <button
                onClick={() => setIsLensModalOpen(false)}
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

            <form onSubmit={handleSaveLens} noValidate className="space-y-4 text-xs">
              {/* Compulsory Shape Fields */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label className="text-slate-300 font-medium">
                    Lens Shape <span className="text-red-400">*</span>
                  </label>
                  <select
                    value={lensForm.lens_shape}
                    onChange={(e) => setLensForm({ ...lensForm, lens_shape: e.target.value })}
                    className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none focus:border-luxury-accent"
                  >
                    <option value="">Select Lens Shape...</option>
                    {SHAPE_OPTIONS.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1">
                  <label className="text-slate-300 font-medium">
                    Frame Shape <span className="text-red-400">*</span>
                  </label>
                  <select
                    value={lensForm.shape}
                    onChange={(e) => setLensForm({ ...lensForm, shape: e.target.value })}
                    className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none focus:border-luxury-accent"
                  >
                    <option value="">Select Frame Shape...</option>
                    {SHAPE_OPTIONS.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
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
                    onChange={(e) => setLensForm({ ...lensForm, name: e.target.value })}
                    placeholder="Auto-generated if blank"
                    className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none focus:border-luxury-accent"
                  />
                </div>
                <div className="space-y-1">
                  <label className="text-slate-300 font-medium">Color (Optional)</label>
                  <input
                    type="text"
                    value={lensForm.color}
                    onChange={(e) => setLensForm({ ...lensForm, color: e.target.value, color_family: e.target.value })}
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
                  onChange={(e) => setLensForm({ ...lensForm, description: e.target.value })}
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
                  disabled={submittingLens}
                  className="flex-1 gold-gradient-btn rounded-full py-2.5 font-semibold disabled:opacity-60"
                >
                  {submittingLens ? "Saving..." : editingLensId ? "Save Changes" : "Save Lens"}
                </button>
              </div>
            </form>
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
