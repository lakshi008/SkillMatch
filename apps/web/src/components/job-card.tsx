import { MapPin, Wallet } from "lucide-react";
import type { Job } from "@/lib/types";
import { fmtSalary, roleLabel, timeAgo } from "@/lib/format";
import { Badge } from "./ui/badge";
import { SourceLink } from "./source-link";

export function JobMeta({ job }: { job: Job }) {
  const salary = fmtSalary(job);
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-fg-muted">
      {job.company && <span className="font-medium text-fg">{job.company}</span>}
      {job.location && (
        <span className="inline-flex items-center gap-1">
          <MapPin className="size-3.5" aria-hidden />
          {job.location}
        </span>
      )}
      {salary && (
        <span className="inline-flex items-center gap-1">
          <Wallet className="size-3.5" aria-hidden />
          {salary}
        </span>
      )}
      <span>{timeAgo(job.posted_at)}</span>
    </div>
  );
}

export function JobCard({ job }: { job: Job }) {
  return (
    <article className="glass flex flex-col gap-3 p-5">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h3 className="text-lg font-semibold leading-snug">{job.title}</h3>
        <div className="flex gap-1.5">
          {job.is_remote && <Badge variant="peri">Remote</Badge>}
          <Badge>{roleLabel(job.role_family)}</Badge>
        </div>
      </div>
      <JobMeta job={job} />
      {job.skills && job.skills.length > 0 && (
        <ul className="flex flex-wrap gap-1.5" aria-label="Skills in this posting">
          {job.skills.slice(0, 12).map((s) => (
            <li key={s.name}>
              <Badge className={s.required ? "" : "border-dashed"}>{s.name}</Badge>
            </li>
          ))}
          {job.skills.length > 12 && (
            <li className="text-xs text-fg-faint">+{job.skills.length - 12} more</li>
          )}
        </ul>
      )}
      <SourceLink url={job.url} sourceKey={job.source_key} sourceName={job.source_name} />
    </article>
  );
}
