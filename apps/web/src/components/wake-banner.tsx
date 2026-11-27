"use client";

import { Loader2 } from "lucide-react";
import { useEffect, useState } from "react";

/** Explains the free-tier cold start instead of showing a scary error. */
export function WakeBanner() {
  const [waking, setWaking] = useState(false);
  useEffect(() => {
    const on = () => setWaking(true);
    const off = () => setWaking(false);
    window.addEventListener("sm-api-waking", on);
    window.addEventListener("sm-api-awake", off);
    return () => {
      window.removeEventListener("sm-api-waking", on);
      window.removeEventListener("sm-api-awake", off);
    };
  }, []);
  if (!waking) return null;
  return (
    <div
      role="status"
      className="border-b border-peri/30 bg-peri-soft px-4 py-2 text-center text-sm text-fg"
    >
      <Loader2 className="mr-2 inline size-4 animate-spin" aria-hidden />
      The API is waking up. It runs on free hosting that sleeps when idle, so the first load can
      take up to a minute.
    </div>
  );
}
