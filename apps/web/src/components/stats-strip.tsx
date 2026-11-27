"use client";

import { useApi } from "@/lib/use-api";
import type { Stats } from "@/lib/types";
import { fmtDateTime, fmtNumber } from "@/lib/format";
import { Skeleton } from "./ui/skeleton";

/** Every number here is read live from GET /stats. Nothing is hard-coded. */
export function StatsStrip() {
  const { data, error, loading } = useApi<Stats>("/stats");
  const items = [
    { label: "tech postings currently listed", value: data?.jobs_tech_active },
    { label: "sources reporting", value: data?.sources_active },
    { label: "skills tracked", value: data?.skills_tracked },
    { label: "days of daily snapshots", value: data?.snapshot_days },
  ];
  return (
    <section aria-labelledby="stats-heading" className="container py-10">
      <h2 id="stats-heading" className="sr-only">
        Live numbers from the database
      </h2>
      <div className="glass grid grid-cols-2 divide-line overflow-hidden md:grid-cols-4 md:divide-x">
        {items.map((it) => (
          <div key={it.label} className="p-5">
            {loading ? (
              <Skeleton className="h-8 w-20" />
            ) : (
              <div className="font-display text-3xl font-semibold tabular-nums">
                {error ? "–" : fmtNumber(it.value)}
              </div>
            )}
            <div className="mt-1 text-sm text-fg-muted">{it.label}</div>
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-fg-faint">
        {error
          ? "Live numbers appear when the API is running."
          : `Read live from the database. Last update: ${fmtDateTime(data?.last_update)}.`}
      </p>
    </section>
  );
}
