"use client";

import { useEffect, useState } from "react";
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
  Users,
  Layers,
  Save,
  RefreshCw
} from "lucide-react";
import {
  getAdminAnalytics,
  getFrames,
  adminCreateFrame,
  adminDeleteFrame,
  getAdminRules,
  updateAdminRules
} from "@/lib/api";
import { Frame } from "@/types";

export default function AdminPage() {
  const [activeTab, setActiveTab] = useState<"overview" | "frames" | "weights">("overview");
  const [analytics, setAnalytics] = useState<any>(null);
  const [frames, setFrames] = useState<Frame[]>([]);
  const [weights, setWeights] = useState<Record<string, number>>({});
  const [loading, setLoading] = useState(true);
  const [saveMessage, setSaveMessage] = useState<string | null>(null);

  // New Frame Form Modal state
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [newFrame, setNewFrame] = useState({
    name: "",
    brand: "Artisan Eyewear",
    shape: "Wayfarer",
    color: "Classic Tortoise",
    color_family: "Tortoise",
    size: "Medium",
    material: "Acetate",
    style: "Classic",
    price: 195.0,
    stock_status: "IN_STOCK",
    image_url: "/frames/wayfarer_tortoise.png",
    description: "Premium optical frame handcrafted from cellulose acetate.",
  });

  const loadData = async () => {
    try {
      setLoading(true);
      const [analyticsData, framesData, rulesData] = await Promise.all([
        getAdminAnalytics(),
        getFrames({ limit: 100 }),
        getAdminRules(),
      ]);
      setAnalytics(analyticsData);
      setFrames(framesData.items);
      setWeights(rulesData.weights || {});
    } catch (e) {
      console.error("Admin data load error:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreateFrame = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await adminCreateFrame(newFrame);
      setIsAddModalOpen(false);
      setSaveMessage(`Frame '${newFrame.name}' added to database.`);
      loadData();
      setTimeout(() => setSaveMessage(null), 3000);
    } catch (err: any) {
      alert("Failed to create frame: " + err.message);
    }
  };

  const handleDeleteFrame = async (id: string, name: string) => {
    if (!confirm(`Are you sure you want to delete '${name}'?`)) return;
    try {
      await adminDeleteFrame(id);
      setFrames((prev) => prev.filter((f) => f.id !== id));
      setSaveMessage(`Frame '${name}' deleted.`);
      setTimeout(() => setSaveMessage(null), 3000);
    } catch (e: any) {
      alert("Delete failed: " + e.message);
    }
  };

  const handleSaveWeights = async () => {
    try {
      await updateAdminRules(weights);
      setSaveMessage("Recommendation algorithm weights updated successfully.");
      setTimeout(() => setSaveMessage(null), 3000);
    } catch (e: any) {
      alert("Update failed: " + e.message);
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

        <button
          onClick={loadData}
          className="flex items-center gap-2 rounded-full border border-luxury-border bg-luxury-card px-4 py-2 text-xs font-semibold text-slate-300 hover:text-white"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Refresh Data
        </button>
      </div>

      {saveMessage && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-950/40 p-4 text-emerald-200 text-xs font-semibold flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 text-emerald-400" />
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

      {/* 2. FRAME INVENTORY TAB */}
      {activeTab === "frames" && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h3 className="font-serif text-2xl font-bold text-white">
              Optical Frame Database
            </h3>
            <button
              onClick={() => setIsAddModalOpen(true)}
              className="gold-gradient-btn flex items-center gap-2 rounded-full px-5 py-2.5 text-xs font-semibold shadow-md shadow-luxury-accent/20"
            >
              <Plus className="h-4 w-4" /> Add New Frame
            </button>
          </div>

          <div className="glass-panel rounded-2xl border border-luxury-border overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-luxury-card/80 text-[11px] uppercase tracking-wider text-slate-400 border-b border-luxury-border">
                  <tr>
                    <th className="px-6 py-4">Frame Name</th>
                    <th className="px-6 py-4">Brand</th>
                    <th className="px-6 py-4">Silhouette</th>
                    <th className="px-6 py-4">Color</th>
                    <th className="px-6 py-4">Size</th>
                    <th className="px-6 py-4">Price</th>
                    <th className="px-6 py-4">Stock</th>
                    <th className="px-6 py-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-luxury-border/40">
                  {frames.map((f) => (
                    <tr key={f.id} className="hover:bg-luxury-card/50 transition-colors">
                      <td className="px-6 py-4 font-semibold text-white">{f.name}</td>
                      <td className="px-6 py-4">{f.brand}</td>
                      <td className="px-6 py-4">{f.shape}</td>
                      <td className="px-6 py-4">{f.color}</td>
                      <td className="px-6 py-4">{f.size}</td>
                      <td className="px-6 py-4 text-luxury-accent font-bold">${f.price}</td>
                      <td className="px-6 py-4">
                        <span className="px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 font-semibold text-[10px]">
                          {f.stock_status}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-right">
                        <button
                          onClick={() => handleDeleteFrame(f.id, f.name)}
                          className="p-1.5 rounded-lg text-slate-400 hover:text-red-400 hover:bg-luxury-card transition-colors"
                          title="Delete frame"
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

      {/* Add Frame Modal */}
      {isAddModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="glass-panel rounded-3xl p-6 sm:p-8 max-w-lg w-full space-y-4 border border-luxury-border bg-luxury-dark max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-luxury-border pb-3">
              <h3 className="font-serif text-xl font-bold text-white">Add New Frame to Catalog</h3>
              <button onClick={() => setIsAddModalOpen(false)} className="text-slate-400 hover:text-white">✕</button>
            </div>

            <form onSubmit={handleCreateFrame} className="space-y-4 text-xs">
              <div className="space-y-1">
                <label className="text-slate-300 font-medium">Frame Name</label>
                <input
                  type="text"
                  required
                  value={newFrame.name}
                  onChange={(e) => setNewFrame({ ...newFrame, name: e.target.value })}
                  className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none focus:border-luxury-accent"
                  placeholder="e.g. Vintage Aviator Titanium"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label className="text-slate-300 font-medium">Brand</label>
                  <input
                    type="text"
                    required
                    value={newFrame.brand}
                    onChange={(e) => setNewFrame({ ...newFrame, brand: e.target.value })}
                    className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none focus:border-luxury-accent"
                  />
                </div>
                <div className="space-y-1">
                  <label className="text-slate-300 font-medium">Silhouette Shape</label>
                  <select
                    value={newFrame.shape}
                    onChange={(e) => setNewFrame({ ...newFrame, shape: e.target.value })}
                    className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none focus:border-luxury-accent"
                  >
                    <option value="Round">Round</option>
                    <option value="Oval">Oval</option>
                    <option value="Square">Square</option>
                    <option value="Rectangle">Rectangle</option>
                    <option value="Wayfarer">Wayfarer</option>
                    <option value="Aviator">Aviator</option>
                    <option value="Cat Eye">Cat Eye</option>
                    <option value="Browline">Browline</option>
                    <option value="Rimless">Rimless</option>
                    <option value="Geometric">Geometric</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div className="space-y-1">
                  <label className="text-slate-300 font-medium">Color</label>
                  <input
                    type="text"
                    required
                    value={newFrame.color}
                    onChange={(e) => setNewFrame({ ...newFrame, color: e.target.value })}
                    className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none"
                  />
                </div>
                <div className="space-y-1">
                  <label className="text-slate-300 font-medium">Size</label>
                  <select
                    value={newFrame.size}
                    onChange={(e) => setNewFrame({ ...newFrame, size: e.target.value })}
                    className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none"
                  >
                    <option value="Small">Small</option>
                    <option value="Medium">Medium</option>
                    <option value="Large">Large</option>
                  </select>
                </div>
                <div className="space-y-1">
                  <label className="text-slate-300 font-medium">Price ($)</label>
                  <input
                    type="number"
                    required
                    value={newFrame.price}
                    onChange={(e) => setNewFrame({ ...newFrame, price: parseFloat(e.target.value) || 0 })}
                    className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none"
                  />
                </div>
              </div>

              <div className="space-y-1">
                <label className="text-slate-300 font-medium">Description</label>
                <textarea
                  rows={3}
                  value={newFrame.description}
                  onChange={(e) => setNewFrame({ ...newFrame, description: e.target.value })}
                  className="w-full rounded-xl border border-luxury-border bg-luxury-card px-3 py-2 text-white outline-none"
                />
              </div>

              <div className="flex gap-3 pt-3">
                <button
                  type="button"
                  onClick={() => setIsAddModalOpen(false)}
                  className="flex-1 rounded-full border border-luxury-border py-2.5 font-semibold text-slate-400 hover:bg-luxury-card"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 gold-gradient-btn rounded-full py-2.5 font-semibold"
                >
                  Save Frame
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
