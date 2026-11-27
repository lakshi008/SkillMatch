"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiPost } from "@/lib/api";
import type { MatchResponse } from "@/lib/types";
import { SkillInput } from "./skill-input";
import { SkillChip, ChipLegend } from "./skill-chip";
import { Skeleton } from "./ui/skeleton";

const STARTER = ["Python", "SQL", "Docker"];

/** The landing page's live product preview: real matches from the real index. */
export function HeroPreview() {
  const [skills, setSkills] = useState<string[]>(STARTER);
  const [data, setData] = useState<MatchResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!skills.length) {
      setData(null);
      setLoading(false);
      return;
    }
    const ctrl = new AbortController();
    const t = setTimeout(() => {
      setLoading(true);
      const fd = new FormData();
      fd.append("skills", skills.join(","));
      fd.append("top_k", "3");
      apiPost<MatchResponse>("/match", fd, ctrl.signal)
        .then((d) => {
          setData(d);
          setError(null);
        })
        .catch((e: Error) => e.name !== "AbortError" && setError(e.message))
        .finally(() => !ctrl.signal.aborted && setLoading(false));
    }, 350);
    return () => {
      clearTimeout(t);
      ctrl.abort();
    };
  }, [skills]);

  const have = new Set(data?.profile_skills ?? []);

  return (
    <div className="glass relative p-5 sm:p-6" aria-live="polite">
      <SkillInput value={skills} onChange={setSkills} label="Try it with your skills" />
      <div className="mt-5 space-y-3">
        {loading && !data && [0, 1, 2].map((i) => <Skeleton key={i} className="h-[92px] w-full" />)}
        {error && (
          <p className="rounded-xl border border-line p-4 text-sm text-fg-muted">
            The live preview needs the API running. {error}
          </p>
        )}
        {!error && data && data.results.length === 0 && (
          <p className="rounded-xl border border-line p-4 text-sm text-fg-muted">
            {data.notice ?? "No indexed jobs match these skills yet."}
          </p>
        )}
        {data?.results.map((r, i) => (
          <article
            key={r.job.id}
            style={{ animationDelay: `${i * 80}ms` }}
            className="rounded-xl border border-line bg-ink-2/70 p-4 duration-300 animate-in fade-in-0 slide-in-from-bottom-3 fill-mode-both"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <h3 className="truncate font-display text-base font-semibold">{r.job.title}</h3>
                <p className="truncate text-sm text-fg-muted">
                  {r.job.company ?? "Company not given"} · via{" "}
                  <a href={r.job.url} target="_blank" rel="noopener" className="hover:text-fg">
                    {r.job.source_name}
                  </a>
                </p>
              </div>
              <div className="text-right">
                <div className="font-display text-xl font-semibold tabular-nums text-have">
                  {Math.round(r.match_percent)}%
                </div>
                <div className="text-[11px] text-fg-faint">skill coverage</div>
              </div>
            </div>
            <ul className="mt-3 flex flex-wrap gap-1.5" aria-label="Skills">
              {[...r.matched_skills, ...r.missing_skills].slice(0, 7).map((s) => (
                <li key={s.name}>
                  <SkillChip skill={s} have={have.has(s.name)} />
                </li>
              ))}
            </ul>
          </article>
        ))}
      </div>
      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <ChipLegend />
        <Link href="/app/match" className="text-sm font-medium text-have hover:underline">
          Full results with explanations
        </Link>
      </div>
    </div>
  );
}
