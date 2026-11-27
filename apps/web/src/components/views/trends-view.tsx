"use client";

import { useEffect, useState } from "react";
import { useApi } from "@/lib/use-api";
import type { Clusters, Cooccurrence, Salary, Trends } from "@/lib/types";
import { fmtMoney, fmtNumber, roleLabel } from "@/lib/format";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardDescription, CardTitle } from "@/components/ui/card";
import { CardSkeleton, EmptyState, ErrorState, Notice } from "@/components/states";
import { ClusterScatter, CooccurrenceGraph, Histogram, TrendLines } from "@/components/charts/lazy";
import { PALETTE } from "@/components/charts/theme";
import { cn } from "@/lib/utils";

export function TrendsView() {
  return (
    <Tabs defaultValue="demand" className="space-y-6">
      <TabsList aria-label="Trend views">
        <TabsTrigger value="demand">Demand over time</TabsTrigger>
        <TabsTrigger value="cooc">Skills that go together</TabsTrigger>
        <TabsTrigger value="clusters">Role clusters</TabsTrigger>
        <TabsTrigger value="salary">Salaries</TabsTrigger>
      </TabsList>
      <TabsContent value="demand">
        <Demand />
      </TabsContent>
      <TabsContent value="cooc">
        <Cooc />
      </TabsContent>
      <TabsContent value="clusters">
        <ClusterTab />
      </TabsContent>
      <TabsContent value="salary">
        <SalaryTab />
      </TabsContent>
    </Tabs>
  );
}

function Demand() {
  const { data, error, loading, reload } = useApi<Trends>("/trends/skills?top=15");
  const [picked, setPicked] = useState<string[]>([]);
  useEffect(() => {
    if (data && !picked.length) setPicked(data.series.slice(0, 6).map((s) => s.skill));
  }, [data, picked.length]);
  if (loading) return <CardSkeleton rows={8} />;
  if (error) return <ErrorState message={error} onRetry={reload} />;
  if (!data || data.n_days === 0)
    return (
      <EmptyState title="No snapshots yet">
        Trends start after the first daily collection.
      </EmptyState>
    );
  const toggle = (s: string) =>
    setPicked((p) => (p.includes(s) ? p.filter((x) => x !== s) : [...p, s]));
  return (
    <Card>
      <CardTitle>Share of postings mentioning each skill, per day</CardTitle>
      <CardDescription>
        Computed only from postings observed in that day’s snapshots. Cross-posted jobs count once.
      </CardDescription>
      {data.notice && (
        <div className="mt-4">
          <Notice tone="warn">{data.notice}</Notice>
        </div>
      )}
      <fieldset className="mt-4">
        <legend className="sr-only">Skills to show</legend>
        <div className="flex flex-wrap gap-1.5">
          {data.series.map((s) => (
            <button
              key={s.skill}
              type="button"
              aria-pressed={picked.includes(s.skill)}
              onClick={() => toggle(s.skill)}
              className={cn(
                "rounded-full border px-2.5 py-0.5 text-xs font-medium transition-colors",
                picked.includes(s.skill)
                  ? "border-peri/40 bg-peri-soft text-fg"
                  : "border-line text-fg-muted hover:text-fg",
              )}
            >
              {s.skill}
            </button>
          ))}
        </div>
      </fieldset>
      <div className="mt-4">
        <TrendLines data={data} skills={picked} />
      </div>
    </Card>
  );
}

function Cooc() {
  const { data, error, loading, reload } = useApi<Cooccurrence>("/trends/cooccurrence");
  if (loading) return <CardSkeleton rows={8} />;
  if (error) return <ErrorState message={error} onRetry={reload} />;
  if (!data || data.edges.length === 0)
    return (
      <EmptyState title="Not enough data for a co-occurrence graph">
        Pairs need to appear together in several postings before they’re drawn.
      </EmptyState>
    );
  const top = [...data.edges].sort((a, b) => b.lift - a.lift).slice(0, 8);
  return (
    <div className="grid gap-4 xl:grid-cols-[1fr_300px]">
      <Card>
        <CardTitle>Which skills are asked for together</CardTitle>
        <CardDescription>
          Node size is how many postings mention the skill; line weight is how often two skills
          appear in the same posting (minimum {data.min_support ?? "–"} postings). Hover or focus a
          skill to see its neighbours.
        </CardDescription>
        <div className="mt-4">
          <CooccurrenceGraph data={data} />
        </div>
      </Card>
      <Card>
        <CardTitle>Strongest pairings</CardTitle>
        <CardDescription>By lift: how much more often they co-occur than chance.</CardDescription>
        <ol className="mt-3 space-y-2 text-sm">
          {top.map((e) => (
            <li key={`${e.source}-${e.target}`} className="flex justify-between gap-2">
              <span>
                {e.source} + {e.target}
              </span>
              <span className="tabular-nums text-fg-muted">×{e.lift.toFixed(1)}</span>
            </li>
          ))}
        </ol>
      </Card>
    </div>
  );
}

function ClusterTab() {
  const { data, error, loading, reload } = useApi<Clusters>("/clusters");
  if (loading) return <CardSkeleton rows={8} />;
  if (error) return <ErrorState message={error} onRetry={reload} />;
  if (!data || data.status !== "ok")
    return (
      <EmptyState title="Not enough data to cluster roles yet">
        Clustering needs at least {data?.min_jobs_needed ?? 60} postings with two or more skills.
        There are {data?.jobs_with_2plus_skills ?? 0} so far.
      </EmptyState>
    );
  return (
    <div className="space-y-4">
      <Card>
        <CardTitle>Roles grouped by the skills they ask for</CardTitle>
        <CardDescription>
          K-means over skill profiles; k = {data.k} chosen by silhouette score (
          {data.silhouette?.toFixed(2)}). Labels are the skills most over-represented in each group.
        </CardDescription>
        <div className="mt-4">
          <ClusterScatter data={data} />
        </div>
      </Card>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {data.clusters.map((c, i) => (
          <Card key={c.id}>
            <div className="flex items-center gap-2">
              <span
                className="size-2.5 rounded-full"
                style={{ background: PALETTE[i % PALETTE.length] }}
                aria-hidden
              />
              <CardTitle className="text-base">{c.label}</CardTitle>
            </div>
            <p className="mt-1 text-sm text-fg-muted">{fmtNumber(c.size)} postings</p>
            <ul className="mt-3 space-y-1 text-sm">
              {c.top_skills.map((s) => (
                <li key={s.skill} className="flex justify-between">
                  <span>{s.skill}</span>
                  <span className="tabular-nums text-fg-muted">{Math.round(s.share * 100)}%</span>
                </li>
              ))}
            </ul>
          </Card>
        ))}
      </div>
    </div>
  );
}

function SalaryTab() {
  const { data, error, loading, reload } = useApi<Salary>("/analytics/salary");
  const [cur, setCur] = useState<string | null>(null);
  if (loading) return <CardSkeleton rows={8} />;
  if (error) return <ErrorState message={error} onRetry={reload} />;
  if (!data || data.n === 0)
    return (
      <EmptyState title="No stated salaries yet">
        Only postings that publish a salary are counted; nothing is estimated.
      </EmptyState>
    );
  const block = data.by_currency.find((b) => b.currency === cur) ?? data.by_currency[0];
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Currency">
        {data.by_currency.map((b) => (
          <button
            key={b.currency}
            type="button"
            aria-pressed={b.currency === block.currency}
            onClick={() => setCur(b.currency)}
            className={cn(
              "rounded-lg border px-3 py-1.5 text-sm",
              b.currency === block.currency
                ? "border-peri/40 bg-peri-soft"
                : "border-line text-fg-muted",
            )}
          >
            {b.currency} <span className="text-fg-faint">({b.n})</span>
          </button>
        ))}
      </div>
      <p className="text-xs text-fg-faint">{data.note}</p>
      <div className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardTitle>Distribution of stated yearly pay ({block.currency})</CardTitle>
          <CardDescription>
            {block.n} postings; median {fmtMoney(block.median, block.currency)}. Midpoint of each
            stated range, converted to a yearly figure.
          </CardDescription>
          <div className="mt-4">
            <Histogram bins={block.histogram} currency={block.currency} />
          </div>
        </Card>
        <Card>
          <CardTitle>By role family</CardTitle>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">Salary quartiles by role family</caption>
              <thead className="text-left text-xs text-fg-faint">
                <tr>
                  <th className="py-2 font-medium">Role family</th>
                  <th className="py-2 text-right font-medium">n</th>
                  <th className="py-2 text-right font-medium">25th pct</th>
                  <th className="py-2 text-right font-medium">Median</th>
                  <th className="py-2 text-right font-medium">75th pct</th>
                </tr>
              </thead>
              <tbody>
                {block.by_role_family.map((r) => (
                  <tr key={r.role_family} className="border-t border-line">
                    <td className="py-2">
                      {roleLabel(r.role_family)}
                      {r.n < 5 && <span className="ml-1 text-xs text-need">(small sample)</span>}
                    </td>
                    <td className="py-2 text-right tabular-nums">{r.n}</td>
                    <td className="py-2 text-right tabular-nums">
                      {fmtMoney(r.p25, block.currency)}
                    </td>
                    <td className="py-2 text-right tabular-nums">
                      {fmtMoney(r.median, block.currency)}
                    </td>
                    <td className="py-2 text-right tabular-nums">
                      {fmtMoney(r.p75, block.currency)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </div>
  );
}
