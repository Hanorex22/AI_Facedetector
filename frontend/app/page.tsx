import Link from "next/link";
import {
  Sparkles,
  Glasses,
  ScanFace,
  SlidersHorizontal,
  Palette,
  Eye,
  CheckCircle2,
  ArrowRight,
  ShieldCheck,
  Zap,
  Award,
  Layers,
  Ruler
} from "lucide-react";
import { getFrameSvgDataUri } from "@/lib/frameSvg";
import HomeEyewearShowcase from "@/components/HomeEyewearShowcase";

export default function HomePage() {
  const previewFrameSvg = getFrameSvgDataUri("Wayfarer", "#8B4513");

  return (
    <div className="flex flex-col items-center">
      {/* 1. HERO SECTION */}
      <section className="relative w-full overflow-hidden py-24 sm:py-32 px-4 sm:px-6 lg:px-8 border-b border-luxury-border/40">
        {/* Subtle Luxury Glow Accents */}
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[350px] bg-luxury-accent/10 blur-[130px] rounded-full pointer-events-none" />
        
        <div className="relative mx-auto max-w-5xl text-center space-y-8">
          <div className="inline-flex items-center gap-2 rounded-full border border-luxury-accent/30 bg-luxury-card/90 px-4 py-1.5 text-xs font-medium text-luxury-goldLight shadow-inner backdrop-blur-md">
            <Sparkles className="h-3.5 w-3.5 text-luxury-accent animate-pulse" />
            <span>Next-Generation Computer Vision Optical Advisory</span>
          </div>

          <h1 className="font-serif text-5xl sm:text-7xl font-bold tracking-tight text-white leading-[1.15]">
            Find the Frame <br />
            <span className="gold-gradient-text italic font-serif">That Fits You</span>
          </h1>

          <p className="mx-auto max-w-2xl text-lg sm:text-xl text-slate-300 font-light leading-relaxed">
            AI-powered facial analysis and personalized eyewear recommendations.
            Discover spectacle silhouettes engineered for your face shape, features, and skin undertone.
          </p>

          {/* Action Buttons */}
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 pt-4">
            <Link
              href="/scan"
              className="gold-gradient-btn flex w-full sm:w-auto items-center justify-center gap-3 rounded-full px-8 py-4 text-base font-semibold shadow-xl shadow-luxury-accent/25 hover:scale-105 transition-all duration-200"
            >
              <ScanFace className="h-5 w-5" />
              Start AI Face Analysis
            </Link>
            <Link
              href="/frames"
              className="flex w-full sm:w-auto items-center justify-center gap-2 rounded-full border border-luxury-border bg-luxury-card/60 px-8 py-4 text-base font-medium text-slate-200 hover:bg-luxury-card hover:text-white hover:border-slate-500 transition-all duration-200"
            >
              <Glasses className="h-5 w-5 text-luxury-accent" />
              Explore Frames
            </Link>
          </div>

          {/* Key Assurance Badges */}
          <div className="pt-10 flex flex-wrap items-center justify-center gap-8 text-xs text-slate-400 font-medium">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-luxury-accent" />
              <span>18-Point Facial Morphology</span>
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-luxury-accent" />
              <span>Real-Time Virtual Try-On</span>
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-luxury-accent" />
              <span>Ephemeral Privacy Guarantee</span>
            </div>
          </div>
        </div>
      </section>

      {/* 2. HOW IT WORKS */}
      <section className="w-full py-24 px-4 sm:px-6 lg:px-8 border-b border-luxury-border/40 bg-luxury-dark/40">
        <div className="mx-auto max-w-7xl">
          <div className="text-center max-w-3xl mx-auto mb-16 space-y-3">
            <p className="text-xs uppercase tracking-widest text-luxury-accent font-semibold">The Consultation Flow</p>
            <h2 className="font-serif text-3xl sm:text-4xl font-bold text-white">How It Works</h2>
            <p className="text-slate-400 text-sm sm:text-base">
              From instantaneous biometric landmark extraction to your curated personal spectacle wardrobe.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {/* Step 1 */}
            <div className="glass-panel rounded-2xl p-8 space-y-4 hover:border-luxury-accent/40 transition-colors">
              <div className="h-12 w-12 rounded-xl bg-luxury-border/80 flex items-center justify-center text-luxury-accent font-serif font-bold text-xl border border-luxury-border">
                01
              </div>
              <h3 className="text-xl font-bold text-white">Capture or Upload</h3>
              <p className="text-sm text-slate-400 leading-relaxed">
                Take a secure front-facing portrait with your camera or drag and drop an existing photo. Our quality analyzer ensures ideal lighting and head angle.
              </p>
            </div>

            {/* Step 2 */}
            <div className="glass-panel-gold rounded-2xl p-8 space-y-4">
              <div className="h-12 w-12 rounded-xl bg-luxury-accent text-luxury-dark flex items-center justify-center font-serif font-bold text-xl">
                02
              </div>
              <h3 className="text-xl font-bold text-white">AI Morphology Analysis</h3>
              <p className="text-sm text-slate-300 leading-relaxed">
                Our computer vision model calculates 18 facial markers: face shape, cheekbone-to-jaw ratios, eyebrow curvature, eye spacing, CIELAB skin undertone, and contrast.
              </p>
            </div>

            {/* Step 3 */}
            <div className="glass-panel rounded-2xl p-8 space-y-4 hover:border-luxury-accent/40 transition-colors">
              <div className="h-12 w-12 rounded-xl bg-luxury-border/80 flex items-center justify-center text-luxury-accent font-serif font-bold text-xl border border-luxury-border">
                03
              </div>
              <h3 className="text-xl font-bold text-white">Curated Fit & Try-On</h3>
              <p className="text-sm text-slate-400 leading-relaxed">
                Receive ranked frame matches with transparent percentage breakdowns and reasons. Try on frames virtually in real-time and compare side-by-side.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* 3. AI ANALYSIS HIGHLIGHTS */}
      <section className="w-full py-24 px-4 sm:px-6 lg:px-8 border-b border-luxury-border/40">
        <div className="mx-auto max-w-7xl">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-16 items-center">
            <div className="space-y-6">
              <div className="inline-flex items-center gap-2 rounded-full border border-luxury-accent/30 bg-luxury-card px-3.5 py-1 text-xs font-medium text-luxury-goldLight">
                <Zap className="h-3.5 w-3.5 text-luxury-accent" />
                <span>Deterministic Science Over Guesswork</span>
              </div>

              <h2 className="font-serif text-3xl sm:text-5xl font-bold text-white leading-tight">
                Deep Facial Anatomy, <br />
                <span className="gold-gradient-text italic font-serif">Aesthetic Harmony</span>
              </h2>

              <p className="text-slate-300 leading-relaxed text-base">
                Unlike generic shopping filters, the AI Spectacle Advisor evaluates the structural geometry of your face using 7 calibrated aesthetic dimensions:
              </p>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
                <div className="border border-luxury-border/60 bg-luxury-card/40 rounded-xl p-4 space-y-1">
                  <div className="flex items-center gap-2 text-luxury-accent text-sm font-semibold">
                    <ScanFace className="h-4 w-4" /> Face Shape (30%)
                  </div>
                  <p className="text-xs text-slate-400">Classifies Round, Oval, Square, Oblong, Heart, Diamond, and Triangle silhouettes.</p>
                </div>

                <div className="border border-luxury-border/60 bg-luxury-card/40 rounded-xl p-4 space-y-1">
                  <div className="flex items-center gap-2 text-luxury-accent text-sm font-semibold">
                    <Ruler className="h-4 w-4" /> Proportions (20%)
                  </div>
                  <p className="text-xs text-slate-400">Evaluates classical facial thirds and length-to-width balance.</p>
                </div>

                <div className="border border-luxury-border/60 bg-luxury-card/40 rounded-xl p-4 space-y-1">
                  <div className="flex items-center gap-2 text-luxury-accent text-sm font-semibold">
                    <Layers className="h-4 w-4" /> Frame Sizing (15%)
                  </div>
                  <p className="text-xs text-slate-400">Recommends Small, Medium, or Large category based on bizygomatic width.</p>
                </div>

                <div className="border border-luxury-border/60 bg-luxury-card/40 rounded-xl p-4 space-y-1">
                  <div className="flex items-center gap-2 text-luxury-accent text-sm font-semibold">
                    <Palette className="h-4 w-4" /> Skin Undertone (10%)
                  </div>
                  <p className="text-xs text-slate-400">CIELAB colorimetry to pair Warm, Cool, or Neutral palettes.</p>
                </div>
              </div>
            </div>

            {/* Spotlight Interactive Preview Card */}
            <div className="glass-panel-gold rounded-3xl p-8 space-y-6 relative">
              <div className="flex items-center justify-between border-b border-luxury-border/80 pb-4">
                <div>
                  <span className="text-xs uppercase tracking-widest text-luxury-accent font-semibold">AI Match Spotlight</span>
                  <h4 className="font-serif text-xl font-bold text-white">Classic Tortoise Wayfarer</h4>
                </div>
                <div className="flex flex-col items-end">
                  <span className="text-2xl font-bold text-luxury-accent">94%</span>
                  <span className="text-[10px] text-slate-400 uppercase tracking-wider">Match Score</span>
                </div>
              </div>

              {/* Frame SVG Graphic */}
              <div className="flex justify-center items-center py-6 bg-luxury-dark/60 rounded-2xl border border-luxury-border/40">
                <img src={previewFrameSvg} alt="Classic Tortoise Wayfarer" className="w-56 h-auto drop-shadow-2xl" />
              </div>

              <div className="space-y-3">
                <p className="text-xs text-slate-400 font-semibold uppercase tracking-wider">Why It Suits You</p>
                <p className="text-xs sm:text-sm text-slate-300 leading-relaxed italic bg-luxury-border/20 p-3.5 rounded-xl border border-luxury-border/40">
                  "Your oval face shape pairs exceptionally well with this structured wayfarer design. The subtle angular browline adds definition while the warm Havana tortoise tone complements your warm skin undertone."
                </p>
              </div>

              <div className="grid grid-cols-3 gap-2 text-center text-xs">
                <div className="bg-luxury-card rounded-lg p-2 border border-luxury-border/40">
                  <span className="text-slate-400 block text-[10px]">Face Shape</span>
                  <span className="text-emerald-400 font-bold">96%</span>
                </div>
                <div className="bg-luxury-card rounded-lg p-2 border border-luxury-border/40">
                  <span className="text-slate-400 block text-[10px]">Proportions</span>
                  <span className="text-emerald-400 font-bold">92%</span>
                </div>
                <div className="bg-luxury-card rounded-lg p-2 border border-luxury-border/40">
                  <span className="text-slate-400 block text-[10px]">Undertone</span>
                  <span className="text-emerald-400 font-bold">95%</span>
                </div>
              </div>

              <Link
                href="/scan"
                className="gold-gradient-btn flex w-full items-center justify-center gap-2 rounded-xl py-3 text-sm font-semibold"
              >
                Analyze Your Face Now
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* 4. DYNAMIC EYEWEAR COLLECTION */}
      <HomeEyewearShowcase />

      {/* 5. VIRTUAL TRY-ON & COMPARE CALLOUT */}
      <section className="w-full py-24 px-4 sm:px-6 lg:px-8 border-b border-luxury-border/40 bg-gradient-to-b from-luxury-dark to-luxury-card/30">
        <div className="mx-auto max-w-7xl grid grid-cols-1 md:grid-cols-2 gap-12 items-center">
          <div className="glass-panel rounded-3xl p-8 space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-luxury-border bg-luxury-card px-3 py-1 text-xs font-medium text-slate-300">
              <Eye className="h-3.5 w-3.5 text-luxury-accent" />
              <span>Real-Time Canvas Engine</span>
            </div>
            <h3 className="font-serif text-3xl font-bold text-white">Live Virtual Try-On</h3>
            <p className="text-sm text-slate-300 leading-relaxed">
              Test-drive spectacle frames directly on your face. Our canvas engine maps frame bridges to your nose coordinates, dynamically aligning scale, tilt, and rotation to your head position.
            </p>
            <div className="flex items-center gap-4">
              <Link href="/scan" className="gold-gradient-btn rounded-full px-6 py-2.5 text-sm font-semibold">
                Try Live Camera
              </Link>
              <Link href="/frames" className="text-sm font-medium text-luxury-accent hover:underline">
                Browse 32+ Frames →
              </Link>
            </div>
          </div>

          <div className="glass-panel rounded-3xl p-8 space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-luxury-border bg-luxury-card px-3 py-1 text-xs font-medium text-slate-300">
              <SlidersHorizontal className="h-3.5 w-3.5 text-luxury-accent" />
              <span>Tri-Frame Comparison</span>
            </div>
            <h3 className="font-serif text-3xl font-bold text-white">Compare Side-by-Side</h3>
            <p className="text-sm text-slate-300 leading-relaxed">
              Compare up to 3 candidate frames across price, eyebrow contour alignment, skin undertone harmony, and facial contrast compatibility, with the Best Overall Match spotlighted.
            </p>
            <div>
              <Link href="/compare" className="text-sm font-semibold text-white border border-luxury-border bg-luxury-card rounded-full px-6 py-2.5 inline-block hover:border-luxury-accent">
                Open Compare Tool
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* 5. ETHICS & PRIVACY */}
      <section className="w-full py-20 px-4 sm:px-6 lg:px-8 bg-luxury-dark text-center">
        <div className="mx-auto max-w-4xl space-y-4">
          <div className="inline-flex items-center justify-center h-12 w-12 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 mb-2">
            <ShieldCheck className="h-6 w-6" />
          </div>
          <h3 className="font-serif text-2xl sm:text-3xl font-bold text-white">
            Ethical, Privacy-First Eyewear Advisory
          </h3>
          <p className="text-sm text-slate-400 leading-relaxed max-w-2xl mx-auto">
            Your face is yours alone. We do not perform biometric identification, store facial templates, or make demographic inferences. Uploaded photos are strictly processed for aesthetic style recommendations and can be deleted instantly at any time.
          </p>
          <div className="pt-4">
            <Link
              href="/scan"
              className="gold-gradient-btn inline-flex items-center gap-2 rounded-full px-8 py-3.5 text-sm font-semibold shadow-xl shadow-luxury-accent/20"
            >
              <ScanFace className="h-4 w-4" />
              Experience Your Optical Analysis
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
