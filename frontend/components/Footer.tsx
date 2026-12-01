import Link from "next/link";
import { Glasses, ShieldCheck, HeartHandshake, Eye } from "lucide-react";

export default function Footer() {
  return (
    <footer className="border-t border-luxury-border/80 bg-luxury-dark pt-16 pb-12">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-10 pb-12 border-b border-luxury-border/50">
          {/* Brand Info */}
          <div className="md:col-span-2 space-y-4">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-luxury-accent">
                <Glasses className="h-5 w-5 text-luxury-dark" />
              </div>
              <span className="font-serif text-xl font-bold text-white">
                AI Spectacle <span className="gold-gradient-text italic font-serif">Advisor</span>
              </span>
            </div>
            <p className="text-sm text-slate-400 max-w-md leading-relaxed">
              Pioneering the intersection of Computer Vision, geometric facial morphology, and bespoke optical styling. 
              Find the perfect spectacle frame harmonizing with your face shape, features, and skin undertone.
            </p>
            <div className="flex items-center gap-6 pt-2 text-xs text-luxury-muted">
              <span className="flex items-center gap-1.5 text-emerald-400">
                <ShieldCheck className="h-4 w-4" /> Privacy-First Architecture
              </span>
              <span className="flex items-center gap-1.5 text-amber-300">
                <Eye className="h-4 w-4" /> Aesthetic Guidance
              </span>
            </div>
          </div>

          {/* Quick Links */}
          <div>
            <h4 className="text-xs font-semibold uppercase tracking-widest text-luxury-accent mb-4">
              Platform
            </h4>
            <ul className="space-y-2.5 text-sm text-slate-300">
              <li>
                <Link href="/scan" className="hover:text-luxury-accent transition-colors">
                  AI Face Scanner
                </Link>
              </li>
              <li>
                <Link href="/frames" className="hover:text-luxury-accent transition-colors">
                  Spectacle Collection
                </Link>
              </li>
              <li>
                <Link href="/compare" className="hover:text-luxury-accent transition-colors">
                  Frame Comparison
                </Link>
              </li>
              <li>
                <Link href="/favorites" className="hover:text-luxury-accent transition-colors">
                  Saved Wishlist
                </Link>
              </li>
            </ul>
          </div>

          {/* Clinical Disclaimer & Ethics */}
          <div>
            <h4 className="text-xs font-semibold uppercase tracking-widest text-luxury-accent mb-4">
              Optical Ethics
            </h4>
            <p className="text-xs text-slate-400 leading-relaxed mb-3">
              This platform delivers personalized cosmetic and aesthetic frame fit recommendations. Facial measurements and estimated pupillary distance are approximate and not intended for medical diagnosis or prescription dispensing.
            </p>
            <Link href="/admin" className="text-xs text-slate-500 hover:text-slate-300 underline">
              Optical Staff & Admin Login
            </Link>
          </div>
        </div>

        {/* Bottom Bar */}
        <div className="pt-8 flex flex-col sm:flex-row items-center justify-between text-xs text-slate-500 gap-4">
          <p>© {new Date().getFullYear()} AI Spectacle Advisor. All rights reserved.</p>
          <div className="flex items-center gap-6">
            <span>Deterministic AI Scoring</span>
            <span>•</span>
            <span>No Biometric Identification</span>
            <span>•</span>
            <span>Ephemeral Image Processing</span>
          </div>
        </div>
      </div>
    </footer>
  );
}
