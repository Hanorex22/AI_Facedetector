import type { Metadata } from "next";
import "./globals.css";
import Header from "@/components/Header";
import Footer from "@/components/Footer";

export const metadata: Metadata = {
  title: "AI Spectacle Advisor — Precision Optical Recommendations & Virtual Try-On",
  description: "AI-powered optical consultation platform analyzing face shape, facial proportions, eyebrow curvature, and skin undertone to recommend the ideal spectacle frames.",
  keywords: ["eyewear", "spectacles", "glasses", "face shape detector", "virtual try on", "AI optical advisor", "frames"],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="bg-luxury-dark text-slate-100 antialiased min-h-screen flex flex-col selection:bg-luxury-accent selection:text-luxury-dark">
        <Header />
        <main className="flex-1">
          {children}
        </main>
        <Footer />
      </body>
    </html>
  );
}
