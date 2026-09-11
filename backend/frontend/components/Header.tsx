"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Glasses, Sparkles, SlidersHorizontal, Heart, Shield, Menu, X } from "lucide-react";
import { useState } from "react";

export default function Header() {
  const pathname = usePathname();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const navLinks = [
    { name: "Explore Frames", href: "/frames", icon: Glasses },
    { name: "Compare", href: "/compare", icon: SlidersHorizontal },
    { name: "Favorites", href: "/favorites", icon: Heart },
    { name: "Admin Portal", href: "/admin", icon: Shield },
  ];

  return (
    <header className="sticky top-0 z-50 w-full border-b border-luxury-border/60 bg-luxury-dark/80 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8 h-20">
        {/* Brand Logo */}
        <Link href="/" className="flex items-center gap-3 group">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-luxury-accent to-yellow-600 shadow-md shadow-luxury-accent/20 group-hover:scale-105 transition-transform duration-200">
            <Glasses className="h-6 w-6 text-luxury-dark" />
          </div>
          <div>
            <span className="font-serif text-xl sm:text-2xl font-bold tracking-tight text-white flex items-center gap-1.5">
              AI Spectacle <span className="gold-gradient-text font-serif italic">Advisor</span>
            </span>
            <p className="text-[10px] uppercase tracking-widest text-luxury-muted font-medium">
              Precision Optical AI
            </p>
          </div>
        </Link>

        {/* Desktop Navigation */}
        <nav className="hidden md:flex items-center gap-8">
          {navLinks.map((link) => {
            const Icon = link.icon;
            const isActive = pathname === link.href;
            return (
              <Link
                key={link.name}
                href={link.href}
                className={`flex items-center gap-2 text-sm font-medium transition-colors ${
                  isActive
                    ? "text-luxury-accent font-semibold"
                    : "text-slate-300 hover:text-white"
                }`}
              >
                <Icon className={`h-4 w-4 ${isActive ? "text-luxury-accent" : "text-slate-400"}`} />
                {link.name}
              </Link>
            );
          })}
        </nav>

        {/* Action Button */}
        <div className="hidden sm:flex items-center gap-4">
          <Link
            href="/scan"
            className="gold-gradient-btn flex items-center gap-2 rounded-full px-6 py-2.5 text-sm font-semibold shadow-lg shadow-luxury-accent/20"
          >
            <Sparkles className="h-4 w-4" />
            Start AI Face Analysis
          </Link>
        </div>

        {/* Mobile menu button */}
        <button
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          className="md:hidden p-2 rounded-lg text-slate-300 hover:text-white hover:bg-luxury-card"
          aria-label="Toggle Menu"
        >
          {mobileMenuOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
        </button>
      </div>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="md:hidden border-b border-luxury-border bg-luxury-card/95 backdrop-blur-xl px-4 pt-2 pb-6 space-y-3">
          {navLinks.map((link) => {
            const Icon = link.icon;
            const isActive = pathname === link.href;
            return (
              <Link
                key={link.name}
                href={link.href}
                onClick={() => setMobileMenuOpen(false)}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-base font-medium ${
                  isActive ? "bg-luxury-border text-luxury-accent" : "text-slate-200 hover:bg-luxury-border/50"
                }`}
              >
                <Icon className="h-5 w-5" />
                {link.name}
              </Link>
            );
          })}
          <div className="pt-2">
            <Link
              href="/scan"
              onClick={() => setMobileMenuOpen(false)}
              className="gold-gradient-btn flex w-full items-center justify-center gap-2 rounded-xl py-3 text-sm font-semibold"
            >
              <Sparkles className="h-4 w-4" />
              Start AI Face Analysis
            </Link>
          </div>
        </div>
      )}
    </header>
  );
}
