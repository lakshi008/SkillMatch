"use client";

import { useApi } from "@/lib/use-api";
import type { SourceInfo } from "@/lib/types";
import { fmtDateTime, fmtNumber } from "@/lib/format";
import { AdzunaLabel } from "./source-link";
import { CardSkeleton, ErrorState } from "./states";
import { Badge } from "./ui/badge";

export function SourcesList({ compact = false }: { compact?: boolean }) {
  const { data, error, loading, reload } = useApi<SourceInfo[]>("/sources");
  if (loading) return <CardSkeleton rows={3} />;
  if (error) return <ErrorState message={error} onRetry={reload} />;
  if (!data?.length)
    return (
      <p className="text-sm text-fg-muted">
        No sources registered yet. They appear after the first collection run.
      </p>
    );
  return (
    <ul className="grid gap-3 md:grid-cols-2">
      {data.map((s) => (
        <li key={s.key} className="glass p-4">
          <div className="flex items-center justify-between gap-2">
            <a
              href={s.homepage}
              target="_blank"
              rel="noopener"
              className="font-semibold hover:text-have"
            >
              {s.name}
            </a>
            <StatusBadge s={s} />
          </div>
          {!compact && <p className="mt-2 text-sm text-fg-muted">{s.attribution}</p>}
          {s.key === "adzuna" && (
            <div className="mt-2">
              <AdzunaLabel />
            </div>
          )}
          <dl className="mt-3 grid grid-cols-2 gap-2 text-xs text-fg-muted">
            <div>
              <dt className="text-fg-faint">Listed now</dt>
              <dd className="tabular-nums text-fg">{fmtNumber(s.active_jobs)}</dd>
            </div>
            <div>
              <dt className="text-fg-faint">Last successful pull</dt>
              <dd className="text-fg">{fmtDateTime(s.last_success)}</dd>
            </div>
          </dl>
          {!compact && (
            <a
              href={s.terms_url}
              target="_blank"
              rel="noopener"
              className="link mt-3 inline-block text-xs"
            >
              Terms we follow
            </a>
          )}
        </li>
      ))}
    </ul>
  );
}

function StatusBadge({ s }: { s: SourceInfo }) {
  if (!s.enabled) return <Badge>Off</Badge>;
  if (!s.last_status) return <Badge>Not run yet</Badge>;
  if (s.last_status === "skipped")
    return <Badge title={s.last_message ?? undefined}>Not configured</Badge>;
  if (s.last_status === "failed" || s.last_zero_flag)
    return (
      <Badge variant="need" title={s.last_message ?? undefined}>
        Needs attention
      </Badge>
    );
  return <Badge variant="have">Active</Badge>;
}
