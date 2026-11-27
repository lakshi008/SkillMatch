"use client";

import { useState } from "react";
import { apiPost } from "@/lib/api";
import type { SkillGap } from "@/lib/types";
import { fmtNumber, ROLE_LABELS } from "@/lib/format";
import { SkillInput } from "@/components/skill-input";
import { Button } from "@/components/ui/button";
import { Label, Select } from "@/components/ui/input";
import { Card, CardDescription, CardTitle } from "@/components/ui/card";
import { BarList } from "@/components/charts/lazy";
import { CardSkeleton, EmptyState, ErrorState, Notice } from "@/components/states";

export function SkillGapView() {
  const [skills, setSkills] = useState<string[]>([]);
  const [role, setRole] = useState("data_science");
  const [threshold, setThreshold] = useState(0.6);
  const [data, setData] = useState<SkillGap | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const run = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      setData(
        await apiPost<SkillGap>("/skill-gap", { skills, role_family: role || null, threshold }),
      );
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid gap-8 lg:grid-cols-[360px_1fr]">
      <form onSubmit={run} className="glass h-fit space-y-5 p-5 lg:sticky lg:top-24">
        <SkillInput value={skills} onChange={setSkills} label="Skills you have" />
        <div>
          <Label htmlFor="target">Target role family</Label>
          <Select id="target" value={role} onChange={(e) => setRole(e.target.value)}>
            <option value="">All tech roles</option>
            {Object.entries(ROLE_LABELS)
              .filter(([k]) => k !== "other")
              .map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
          </Select>
        </div>
        <div>
          <Label htmlFor="threshold">
            Count a job as reachable at {Math.round(threshold * 100)}% coverage
          </Label>
          <input
            id="threshold"
            type="range"
            min={0.4}
            max={1}
            step={0.05}
            value={threshold}
            onChange={(e) => setThreshold(Number(e.target.value))}
            className="w-full accent-[#3ED8C3]"
          />
          <p className="mt-1 text-xs text-fg-muted">
            A job counts as reachable when you cover this share of its required skill weight.
          </p>
        </div>
        <Button type="submit" className="w-full" disabled={loading}>
          {loading ? "Calculating…" : "Show what to learn next"}
        </Button>
      </form>

      <div className="space-y-5" aria-live="polite">
        {error && <ErrorState message={error} />}
        {loading && <CardSkeleton rows={6} />}
        {!loading && !data && !error && (
          <EmptyState title="Pick a target and see which skill pays off most">
            Each missing skill is scored by the number of extra real postings it would make
            reachable, given the skills you already have.
          </EmptyState>
        )}
        {!loading && data && <GapResults d={data} />}
      </div>
    </div>
  );
}

function GapResults({ d }: { d: SkillGap }) {
  if (d.jobs_considered === 0)
    return (
      <EmptyState title="No indexed jobs in this role family yet">
        Run the data pipeline, or choose another role family.
      </EmptyState>
    );
  return (
    <>
      {d.low_sample_warning && (
        <Notice tone="warn">
          Only {d.jobs_considered} jobs in this role family so far. Treat the ranking as indicative
          until more data is collected.
        </Notice>
      )}
      {d.unrecognised_skills.length > 0 && (
        <Notice>Not in the skill list, so not counted: {d.unrecognised_skills.join(", ")}.</Notice>
      )}
      <div className="grid gap-4 sm:grid-cols-2">
        <Card>
          <div className="font-display text-3xl font-semibold tabular-nums">
            {fmtNumber(d.eligible_now)}
            <span className="text-lg text-fg-faint"> / {fmtNumber(d.jobs_considered)}</span>
          </div>
          <div className="mt-1 text-sm text-fg-muted">jobs reachable with your skills today</div>
        </Card>
        <Card>
          <div className="font-display text-3xl font-semibold tabular-nums text-have">
            {d.path.length
              ? `+${fmtNumber(d.path[d.path.length - 1].cumulative_eligible - d.eligible_now)}`
              : "0"}
          </div>
          <div className="mt-1 text-sm text-fg-muted">
            more if you follow the {d.path.length}-step path below
          </div>
        </Card>
      </div>

      <Card>
        <CardTitle>Jobs each skill would unlock on its own</CardTitle>
        <CardDescription>
          Extra postings that become reachable if you add just that one skill.
        </CardDescription>
        <div className="mt-4">
          {d.marginal.length ? (
            <BarList
              data={d.marginal}
              valueKey="jobs_unlocked"
              labelKey="skill"
              valueLabel="Jobs unlocked"
              color="#F4B35E"
            />
          ) : (
            <p className="text-sm text-fg-muted">
              No single skill unlocks another job at this threshold. Try lowering it.
            </p>
          )}
        </div>
      </Card>

      {d.path.length > 0 && (
        <Card>
          <CardTitle>Suggested learning path</CardTitle>
          <CardDescription>
            Greedy order: each step adds the skill with the biggest gain given everything before it.
          </CardDescription>
          <ol className="mt-4 space-y-2">
            {d.path.map((p, i) => (
              <li
                key={p.skill}
                className="flex items-center justify-between gap-3 rounded-xl border border-line bg-ink-2/60 px-4 py-3"
              >
                <span className="flex items-center gap-3">
                  <span className="font-display text-sm tabular-nums text-fg-faint">{i + 1}</span>
                  <span className="font-medium">{p.skill}</span>
                </span>
                <span className="text-sm tabular-nums text-fg-muted">
                  +{p.jobs_unlocked} jobs, {p.cumulative_eligible} reachable in total
                </span>
              </li>
            ))}
          </ol>
        </Card>
      )}
    </>
  );
}
