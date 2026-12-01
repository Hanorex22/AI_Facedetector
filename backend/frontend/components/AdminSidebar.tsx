"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Glasses, BarChart3, Settings, Sliders, Tag, Award, LayoutDashboard } from "lucide-react";

export function AdminSidebar() {
  const pathname = usePathname();

  const links = [
    { href: "/admin", label: "Overview", icon: LayoutDashboard },
    { href: "/admin/frames", label: "Frames Catalog", icon: Glasses },
    { href: "/admin/brands", label: "Brands", icon: Award },
    { href: "/admin/categories", label: "Categories", icon: Tag },
    { href: "/admin/recommendation-rules", label: "Recommendation Rules", icon: Sliders },
    { href: "/admin/analytics", label: "Analytics", icon: BarChart3 },
    { href: "/admin/settings", label: "Settings", icon: Settings },
  ];

  return (
    <aside className="w-64 bg-slate-900 border-r border-slate-800 p-6 flex flex-col justify-between min-h-screen">
      <div>
        <div className="flex items-center gap-2 mb-8">
          <Glasses className="w-6 h-6 text-amber-400" />
          <span className="font-black text-lg text-white">Admin Console</span>
        </div>

        <nav className="space-y-1">
          {links.map((item) => {
            const IconComp = item.icon;
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 px-4 py-3 rounded-xl text-xs font-semibold transition-colors ${
                  isActive
                    ? "bg-amber-400 text-slate-950 font-bold"
                    : "text-slate-400 hover:text-white hover:bg-slate-800/60"
                }`}
              >
                <IconComp className="w-4 h-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>
      </div>

      <div className="text-[10px] text-slate-500 uppercase tracking-widest pt-6 border-t border-slate-800">
        AI Spectacle Advisor v1.0
      </div>
    </aside>
  );
}
