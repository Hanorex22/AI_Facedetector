import type { Metadata, Viewport } from "next";
import "./globals.css";
import Header from "@/components/Header";
import Footer from "@/components/Footer";

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 5,
  userScalable: true,
  themeColor: "#0B0F17",
};

export const metadata: Metadata = {
  title: "AI Spectacle Advisor — Precision Optical Recommendations & Virtual Try-On",
  description: "AI-powered optical consultation platform analyzing face shape, facial proportions, eyebrow curvature, and skin undertone to recommend the ideal spectacle frames.",
  keywords: ["eyewear", "spectacles", "glasses", "face shape detector", "virtual try on", "AI optical advisor", "frames"],
  manifest: "/manifest.json",
  icons: {
    icon: "/favicon.ico",
    apple: "/apple-touch-icon.png",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <head>
        <link rel="manifest" href="/manifest.json" />
        <meta name="theme-color" content="#0B0F17" />
        <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
      </head>
      <body className="bg-luxury-dark text-slate-100 antialiased min-h-screen flex flex-col selection:bg-luxury-accent selection:text-luxury-dark">
        <Header />
        <main className="flex-1">
          {children}
        </main>
        <Footer />
        <script
          dangerouslySetInnerHTML={{
            __html: `
              if ('serviceWorker' in navigator && window.location.protocol.startsWith('http')) {
                window.addEventListener('load', function() {
                  navigator.serviceWorker.register('/sw.js').catch(function(err) {
                    console.log('ServiceWorker registration skipped:', err);
                  });
                });
              }
            `,
          }}
        />
      </body>
    </html>
  );
}
