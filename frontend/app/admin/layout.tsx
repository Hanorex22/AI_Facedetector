"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { adminMe } from "@/lib/api";

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const isLoginRoute = pathname === "/admin/login";

  const [authorized, setAuthorized] = useState(isLoginRoute);
  const [checking, setChecking] = useState(!isLoginRoute);

  useEffect(() => {
    if (isLoginRoute) {
      setAuthorized(true);
      setChecking(false);
      return;
    }

    let mounted = true;
    setChecking(true);
    setAuthorized(false);

    adminMe()
      .then(() => {
        if (mounted) {
          setAuthorized(true);
          setChecking(false);
        }
      })
      .catch(() => {
        if (mounted) {
          setAuthorized(false);
          setChecking(false);
          router.replace("/admin/login");
        }
      });

    return () => {
      mounted = false;
    };
  }, [pathname, isLoginRoute, router]);

  if (isLoginRoute) {
    return <>{children}</>;
  }

  if (checking || !authorized) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center p-6 space-y-3">
        <div className="h-10 w-10 rounded-full border-4 border-luxury-accent/20 border-t-luxury-accent animate-spin" />
        <p className="text-xs text-slate-400">Verifying admin session...</p>
      </div>
    );
  }

  return <>{children}</>;
}
