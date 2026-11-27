import { ExternalLink } from "lucide-react";

/**
 * Attribution required by each source's terms (see docs/DATA_SOURCES.md):
 * - Remote OK: followed link to the job's Remote OK URL, naming Remote OK (no nofollow).
 * - Jobicy: credit Jobicy, apply link stays on the Jobicy listing.
 * - Adzuna: the label "Jobs by Adzuna", with both words linking to Adzuna.
 * - Hacker News: link to the original comment.
 */
export function SourceLink({
  url,
  sourceKey,
  sourceName,
}: {
  url: string;
  sourceKey: string;
  sourceName: string;
}) {
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
      <a
        href={url}
        target="_blank"
        rel="noopener"
        className="inline-flex items-center gap-1.5 font-medium text-have hover:underline"
      >
        View on {sourceName}
        <ExternalLink className="size-3.5" aria-hidden />
        <span className="sr-only">(opens the original posting in a new tab)</span>
      </a>
      {sourceKey === "adzuna" && <AdzunaLabel />}
    </div>
  );
}

export function AdzunaLabel() {
  return (
    <span className="inline-flex min-h-[23px] min-w-[116px] items-center gap-1 rounded border border-line px-2 text-xs text-fg-muted">
      <a href="https://www.adzuna.com" target="_blank" rel="noopener" className="hover:text-fg">
        Jobs
      </a>
      <span>by</span>
      <a
        href="https://www.adzuna.com"
        target="_blank"
        rel="noopener"
        className="font-semibold hover:text-fg"
      >
        Adzuna
      </a>
    </span>
  );
}

export function SourceTag({ name }: { name: string }) {
  return <span className="text-xs text-fg-faint">via {name}</span>;
}
