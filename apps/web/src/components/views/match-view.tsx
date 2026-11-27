"use client";

import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { ChevronDown, FileUp, Lock, X } from "lucide-react";
import { useRef, useState } from "react";
import { apiPost } from "@/lib/api";
import type { MatchResponse, MatchResult } from "@/lib/types";
import { ROLE_LABELS } from "@/lib/format";
import { SkillInput } from "@/components/skill-input";
import { ChipLegend, SkillChip } from "@/components/skill-chip";
import { JobMeta } from "@/components/job-card";
import { SourceLink } from "@/components/source-link";
import { Button } from "@/components/ui/button";
import { Label, Select } from "@/components/ui/input";
import { CardSkeleton, EmptyState, ErrorState, Notice } from "@/components/states";
import { cn } from "@/lib/utils";

const METHODS: { key: string; label: string }[] = [
  { key: "", label: "Best available (default)" },
  { key: "weighted", label: "Weighted skills (rarity × required)" },
  { key: "keyword", label: "Keyword overlap" },
  { key: "tfidf", label: "TF-IDF text similarity" },
  { key: "bm25", label: "BM25" },
  { key: "embedding", label: "Sentence embeddings" },
  { key: "ranker", label: "Learned ranker (LightGBM)" },
];
const MAX_MB = 5;

export function MatchView() {
  const [skills, setSkills] = useState<string[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [role, setRole] = useState("");
  const [method, setMethod] = useState("");
  const [remote, setRemote] = useState(false);
  const [data, setData] = useState<MatchResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const pickFile = (f: File | undefined | null) => {
    if (!f) return;
    if (!/\.(pdf|docx)$/i.test(f.name)) return setError("Upload a PDF or DOCX file.");
    if (f.size > MAX_MB * 1024 * 1024) return setError(`The file is larger than ${MAX_MB} MB.`);
    setError(null);
    setFile(f);
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!skills.length && !file) {
      setError("Add at least one skill or upload a resume.");
      return;
    }
    const fd = new FormData();
    fd.append("skills", skills.join(","));
    fd.append("top_k", "25");
    if (file) fd.append("file", file);
    if (role) fd.append("role_family", role);
    if (method) fd.append("method", method);
    fd.append("remote_only", String(remote));
    setLoading(true);
    setError(null);
    try {
      setData(await apiPost<MatchResponse>("/match", fd));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid gap-8 lg:grid-cols-[360px_1fr]">
      <form onSubmit={submit} className="glass h-fit space-y-5 p-5 lg:sticky lg:top-24" noValidate>
        <SkillInput value={skills} onChange={setSkills} />

        <div>
          <span className="mb-1.5 block text-sm font-medium">Resume (optional)</span>
          <div
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              pickFile(e.dataTransfer.files?.[0]);
            }}
            className="rounded-xl border border-dashed border-line bg-ink-2/60 p-4 text-center"
          >
            {file ? (
              <div className="flex items-center justify-between gap-2 text-sm">
                <span className="truncate">{file.name}</span>
                <Button
                  type="button"
                  size="icon"
                  variant="ghost"
                  onClick={() => setFile(null)}
                  aria-label="Remove file"
                >
                  <X />
                </Button>
              </div>
            ) : (
              <>
                <FileUp className="mx-auto size-5 text-fg-faint" aria-hidden />
                <p className="mt-2 text-sm text-fg-muted">
                  Drop a PDF or DOCX here, or{" "}
                  <button type="button" className="link" onClick={() => fileRef.current?.click()}>
                    choose a file
                  </button>
                </p>
              </>
            )}
            <input
              ref={fileRef}
              type="file"
              accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              className="sr-only"
              aria-label="Upload resume"
              onChange={(e) => pickFile(e.target.files?.[0])}
            />
          </div>
          <p className="mt-2 flex items-start gap-1.5 text-xs text-fg-muted">
            <Lock className="mt-0.5 size-3 shrink-0" aria-hidden />
            Your resume is read in memory to find skills and discarded when the request ends. It is
            never saved, stored in a database, or logged.
          </p>
        </div>

        <div>
          <Label htmlFor="role">Role family</Label>
          <Select id="role" value={role} onChange={(e) => setRole(e.target.value)}>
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
          <Label htmlFor="method">Ranking method</Label>
          <Select id="method" value={method} onChange={(e) => setMethod(e.target.value)}>
            {METHODS.map((m) => (
              <option key={m.key} value={m.key}>
                {m.label}
              </option>
            ))}
          </Select>
        </div>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={remote}
            onChange={(e) => setRemote(e.target.checked)}
            className="size-4 accent-[#3ED8C3]"
          />
          Remote jobs only
        </label>
        <Button type="submit" className="w-full" disabled={loading}>
          {loading ? "Matching…" : "Find matching jobs"}
        </Button>
      </form>

      <div className="space-y-4" aria-live="polite" aria-busy={loading}>
        {error && <ErrorState message={error} />}
        {loading && [0, 1, 2].map((i) => <CardSkeleton key={i} rows={3} />)}
        {!loading && !data && !error && (
          <EmptyState title="Your matches will appear here">
            Add skills or upload a resume, then select Find matching jobs. Results show the skills
            you match, the ones you’re missing, and why each job ranked where it did.
          </EmptyState>
        )}
        {!loading && data && <Results data={data} />}
      </div>
    </div>
  );
}

function Results({ data }: { data: MatchResponse }) {
  const have = new Set(data.profile_skills);
  return (
    <>
      <div className="space-y-3">
        <p className="text-sm text-fg-muted">
          {data.results.length} result{data.results.length === 1 ? "" : "s"} ranked by{" "}
          <span className="font-medium text-fg">{data.method}</span>. Skills used:{" "}
          {data.profile_skills.join(", ") || "none recognised"}.
        </p>
        {data.notice && <Notice tone="warn">{data.notice}</Notice>}
        {data.unrecognised_skills.length > 0 && (
          <Notice>
            Not in the skill list, so not used for matching: {data.unrecognised_skills.join(", ")}.
          </Notice>
        )}
        <ChipLegend />
      </div>
      {data.results.length === 0 && !data.notice && (
        <EmptyState title="No jobs matched">
          Try removing the role family filter or the remote-only option, or add more skills.
        </EmptyState>
      )}
      <ol className="space-y-4">
        {data.results.map((r, i) => (
          <li key={r.job.id}>
            <MatchCard r={r} rank={i + 1} have={have} />
          </li>
        ))}
      </ol>
    </>
  );
}

const SIGNAL_LABELS: Record<string, string> = {
  weighted: "Weighted skill coverage",
  req_coverage: "Required skills covered",
  keyword: "Plain skill overlap",
  tfidf: "TF-IDF text similarity",
  bm25: "BM25 (relative)",
  embedding: "Embedding similarity",
};

function MatchCard({ r, rank, have }: { r: MatchResult; rank: number; have: Set<string> }) {
  const [open, setOpen] = useState(false);
  const reduce = useReducedMotion();
  const panelId = `why-${r.job.id}`;
  return (
    <article className="glass p-5">
      <div className="flex items-start gap-4">
        <div className="hidden w-8 pt-1 text-right font-display text-sm tabular-nums text-fg-faint sm:block">
          {rank}
        </div>
        <div className="min-w-0 flex-1 space-y-3">
          <div className="flex items-start justify-between gap-4">
            <h3 className="text-lg font-semibold leading-snug">{r.job.title}</h3>
            <div className="shrink-0 text-right">
              <div className="font-display text-2xl font-semibold tabular-nums text-have">
                {Math.round(r.match_percent)}%
              </div>
              <div className="text-[11px] text-fg-faint">skill coverage</div>
            </div>
          </div>
          <JobMeta job={r.job} />
          <div className="space-y-2">
            {r.matched_skills.length > 0 && (
              <ul className="flex flex-wrap gap-1.5" aria-label="Skills you match">
                {r.matched_skills.map((s) => (
                  <li key={s.name}>
                    <SkillChip skill={s} have />
                  </li>
                ))}
              </ul>
            )}
            {r.missing_skills.length > 0 && (
              <ul className="flex flex-wrap gap-1.5" aria-label="Skills you are missing">
                {r.missing_skills.map((s) => (
                  <li key={s.name}>
                    <SkillChip skill={s} have={have.has(s.name)} />
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <SourceLink
              url={r.job.url}
              sourceKey={r.job.source_key}
              sourceName={r.job.source_name}
            />
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setOpen((o) => !o)}
              aria-expanded={open}
              aria-controls={panelId}
            >
              Why this score
              <ChevronDown
                className={cn("transition-transform", open && "rotate-180")}
                aria-hidden
              />
            </Button>
          </div>
          <AnimatePresence initial={false}>
            {open && (
              <motion.div
                id={panelId}
                initial={reduce ? false : { height: 0, opacity: 0 }}
                animate={{ height: "auto", opacity: 1 }}
                exit={reduce ? undefined : { height: 0, opacity: 0 }}
                transition={{ duration: 0.22 }}
                className="overflow-hidden"
              >
                <div className="grid gap-5 rounded-xl border border-line bg-ink-2/60 p-4 md:grid-cols-2">
                  <div>
                    <h4 className="mb-2 text-sm font-semibold">Reasons</h4>
                    <ul className="space-y-1.5 text-sm text-fg-muted">
                      {r.reasons.map((x) => (
                        <li key={x}>{x}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <h4 className="mb-2 text-sm font-semibold">Signals (0 to 1)</h4>
                    <dl className="space-y-2">
                      {Object.entries(SIGNAL_LABELS).map(([k, label]) => {
                        const v = Math.max(0, Math.min(1, r.signals[k] ?? 0));
                        return (
                          <div key={k}>
                            <div className="flex justify-between text-xs">
                              <dt className="text-fg-muted">{label}</dt>
                              <dd className="tabular-nums">{v.toFixed(2)}</dd>
                            </div>
                            <div className="mt-1 h-1.5 rounded-full bg-ink-4" aria-hidden>
                              <div
                                className="h-full rounded-full bg-brand"
                                style={{ width: `${v * 100}%` }}
                              />
                            </div>
                          </div>
                        );
                      })}
                    </dl>
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </article>
  );
}
