"use client";

import { useEffect, useMemo, useState } from "react";
import { useApi } from "@/lib/use-api";
import type { JobPage, SourceInfo } from "@/lib/types";
import { fmtNumber, ROLE_LABELS } from "@/lib/format";
import { JobCard } from "@/components/job-card";
import { Input, Label, Select } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { CardSkeleton, EmptyState, ErrorState } from "@/components/states";

const PAGE_SIZE = 20;

export function JobsView() {
  const [q, setQ] = useState("");
  const [debounced, setDebounced] = useState("");
  const [role, setRole] = useState("");
  const [source, setSource] = useState("");
  const [remote, setRemote] = useState(false);
  const [salary, setSalary] = useState(false);
  const [sort, setSort] = useState("newest");
  const [page, setPage] = useState(1);
  const sources = useApi<SourceInfo[]>("/sources");

  useEffect(() => {
    const t = setTimeout(() => setDebounced(q.trim()), 300);
    return () => clearTimeout(t);
  }, [q]);
  useEffect(() => setPage(1), [debounced, role, source, remote, salary, sort]);

  const path = useMemo(() => {
    const p = new URLSearchParams({ page: String(page), page_size: String(PAGE_SIZE), sort });
    if (debounced) p.set("q", debounced);
    if (role) p.set("role_family", role);
    if (source) p.set("source", source);
    if (remote) p.set("remote", "true");
    if (salary) p.set("has_salary", "true");
    return `/jobs?${p}`;
  }, [debounced, role, source, remote, salary, sort, page]);
  const { data, error, loading, reload } = useApi<JobPage>(path);
  const pages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  return (
    <div className="space-y-6">
      <div className="glass grid gap-4 p-5 md:grid-cols-2 lg:grid-cols-[2fr_1fr_1fr_1fr]">
        <div>
          <Label htmlFor="q">Search title or company</Label>
          <Input
            id="q"
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="e.g. data engineer"
          />
        </div>
        <div>
          <Label htmlFor="rf">Role family</Label>
          <Select id="rf" value={role} onChange={(e) => setRole(e.target.value)}>
            <option value="">All</option>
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
          <Label htmlFor="src">Source</Label>
          <Select id="src" value={source} onChange={(e) => setSource(e.target.value)}>
            <option value="">All sources</option>
            {(sources.data ?? []).map((s) => (
              <option key={s.key} value={s.key}>
                {s.name}
              </option>
            ))}
          </Select>
        </div>
        <div>
          <Label htmlFor="sort">Sort</Label>
          <Select id="sort" value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="newest">Newest first</option>
            <option value="oldest">Oldest first</option>
            <option value="salary">Highest stated salary</option>
          </Select>
        </div>
        <div className="flex flex-wrap gap-5 md:col-span-2 lg:col-span-4">
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={remote}
              onChange={(e) => setRemote(e.target.checked)}
              className="size-4 accent-[#3ED8C3]"
            />
            Remote only
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={salary}
              onChange={(e) => setSalary(e.target.checked)}
              className="size-4 accent-[#3ED8C3]"
            />
            Stated salary only
          </label>
        </div>
      </div>

      <div aria-live="polite" aria-busy={loading} className="space-y-4">
        {error && <ErrorState message={error} onRetry={reload} />}
        {!error && data && (
          <p className="text-sm text-fg-muted">
            {fmtNumber(data.total)} posting{data.total === 1 ? "" : "s"} currently listed
          </p>
        )}
        {loading && !data && [0, 1, 2, 3].map((i) => <CardSkeleton key={i} />)}
        {!loading && data && data.items.length === 0 && (
          <EmptyState title="No postings match these filters">
            Clear a filter or try a broader search. If this is a fresh install, run the data
            pipeline first.
          </EmptyState>
        )}
        <ul className={loading ? "space-y-4 opacity-60" : "space-y-4"}>
          {data?.items.map((j) => (
            <li key={j.id}>
              <JobCard job={j} />
            </li>
          ))}
        </ul>
        {data && data.total > PAGE_SIZE && (
          <nav className="flex items-center justify-between" aria-label="Pagination">
            <Button
              variant="secondary"
              size="sm"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
            >
              Previous
            </Button>
            <span className="text-sm text-fg-muted">
              Page {page} of {pages}
            </span>
            <Button
              variant="secondary"
              size="sm"
              disabled={page >= pages}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </Button>
          </nav>
        )}
      </div>
    </div>
  );
}
