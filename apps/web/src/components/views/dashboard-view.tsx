"use client";

import Link from "next/link";
import { useApi } from "@/lib/use-api";
import type { Breakdowns, Overview, Stats } from "@/lib/types";
import { fmtDateTime, fmtNumber, fmtPct, roleLabel } from "@/lib/format";
import { Card, CardDescription, CardTitle } from "@/components/ui/card";
import { CardSkeleton, ErrorState, NoDataYet } from "@/components/states";
import { BarList } from "@/components/charts/lazy";
import { Button } from "@/components/ui/button";

export function DashboardView() {
  const stats = useApi<Stats>("/stats");
  const ov = useApi<Overview>("/analytics/overview");
  const br = useApi<Breakdowns>("/analytics/breakdowns");

  if (stats.error) return <ErrorState message={stats.error} onRetry={stats.reload} />;
  if (stats.loading || ov.loading)
    return (
      <div className="grid gap-4 md:grid-cols-2">
        <CardSkeleton />
        <CardSkeleton />
        <CardSkeleton rows={6} />
        <CardSkeleton rows={6} />
      </div>
    );
  const s = stats.data!;
  if (!s.jobs_indexed && !s.jobs_total) return <NoDataYet />;
  const o = ov.data ?? {};
  const top = (o.top_skills ?? []).slice(0, 15).map((t) => ({ ...t, pct: t.share * 100 }));
  const fams = Object.entries(o.role_families ?? {}).map(([k, v]) => ({
    label: roleLabel(k),
    jobs: v,
  }));

  const kpis = [
    { label: "Tech postings listed now", value: fmtNumber(s.jobs_tech_active) },
    { label: "Indexed for matching", value: fmtNumber(s.jobs_indexed) },
    { label: "Postings with a stated salary", value: fmtNumber(o.jobs_with_salary) },
    { label: "Remote share", value: fmtPct(br.data?.remote_share) },
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {kpis.map((k) => (
          <Card key={k.label}>
            <div className="font-display text-3xl font-semibold tabular-nums">{k.value}</div>
            <div className="mt-1 text-sm text-fg-muted">{k.label}</div>
          </Card>
        ))}
      </div>
      <p className="text-xs text-fg-faint">
        {fmtNumber(s.snapshot_days)} day(s) of snapshots since {s.first_snapshot ?? "–"}. Last
        update {fmtDateTime(s.last_update)}. Analytics built {fmtDateTime(o.generated_at)}.
      </p>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardTitle>Most requested skills</CardTitle>
          <CardDescription>Share of indexed tech postings that mention each skill.</CardDescription>
          <div className="mt-4">
            <BarList
              data={top}
              valueKey="pct"
              labelKey="skill"
              valueLabel="Share of jobs"
              format={(v) => `${v.toFixed(0)}%`}
            />
          </div>
        </Card>
        <Card>
          <CardTitle>Jobs by role family</CardTitle>
          <CardDescription>Classified from job titles with documented rules.</CardDescription>
          <div className="mt-4">
            <BarList
              data={fams}
              valueKey="jobs"
              labelKey="label"
              valueLabel="Jobs"
              color="#7E8CFF"
            />
          </div>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <RankedList title="Most active companies" items={br.data?.top_companies ?? []} />
        <RankedList title="Most common locations" items={br.data?.top_locations ?? []} />
        <Card>
          <CardTitle>By source</CardTitle>
          <ul className="mt-3 space-y-2 text-sm">
            {Object.entries(o.sources ?? {}).map(([k, v]) => (
              <li key={k} className="flex justify-between">
                <span>{k}</span>
                <span className="tabular-nums text-fg-muted">{fmtNumber(v)}</span>
              </li>
            ))}
          </ul>
          <Button asChild variant="link" className="mt-3 h-auto p-0">
            <Link href="/about#sources">Source terms and freshness</Link>
          </Button>
        </Card>
      </div>
    </div>
  );
}

function RankedList({ title, items }: { title: string; items: { name: string; jobs: number }[] }) {
  return (
    <Card>
      <CardTitle>{title}</CardTitle>
      {items.length === 0 ? (
        <p className="mt-3 text-sm text-fg-muted">Not enough data yet.</p>
      ) : (
        <ol className="mt-3 space-y-2 text-sm">
          {items.slice(0, 10).map((it) => (
            <li key={it.name} className="flex justify-between gap-3">
              <span className="truncate">{it.name}</span>
              <span className="tabular-nums text-fg-muted">{fmtNumber(it.jobs)}</span>
            </li>
          ))}
        </ol>
      )}
    </Card>
  );
}
