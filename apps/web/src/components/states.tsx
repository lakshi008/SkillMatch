import { AlertTriangle, Inbox, Info } from "lucide-react";
import type { ReactNode } from "react";
import { Button } from "./ui/button";
import { Skeleton } from "./ui/skeleton";
import { cn } from "@/lib/utils";

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="glass flex flex-col items-start gap-3 border-danger/30 p-5">
      <div className="flex items-center gap-2 font-medium text-danger">
        <AlertTriangle className="size-4" aria-hidden /> Couldn’t load this
      </div>
      <p className="text-sm text-fg-muted">{message}</p>
      {onRetry && (
        <Button size="sm" variant="secondary" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}

export function EmptyState({
  title,
  children,
  action,
  className,
  as: Heading = "h2",
}: {
  as?: "h2" | "h3";
  title: string;
  children?: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("glass flex flex-col items-start gap-2 p-6", className)}>
      <Inbox className="size-5 text-fg-faint" aria-hidden />
      <Heading className="text-base font-semibold">{title}</Heading>
      {children && <div className="max-w-[60ch] text-sm text-fg-muted">{children}</div>}
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}

export function Notice({
  children,
  tone = "info",
}: {
  children: ReactNode;
  tone?: "info" | "warn";
}) {
  return (
    <div
      className={cn(
        "flex items-start gap-2 rounded-xl border px-3.5 py-2.5 text-sm",
        tone === "warn"
          ? "border-need/30 bg-need-soft text-need"
          : "border-peri/30 bg-peri-soft text-fg",
      )}
    >
      <Info className="mt-0.5 size-4 shrink-0" aria-hidden />
      <div>{children}</div>
    </div>
  );
}

export function CardSkeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="glass space-y-3 p-5" aria-busy="true" aria-label="Loading">
      <Skeleton className="h-5 w-1/3" />
      {Array.from({ length: rows }).map((_, i) => (
        <Skeleton key={i} className="h-4 w-full" />
      ))}
    </div>
  );
}

export function NoDataYet() {
  return (
    <EmptyState title="No data collected yet">
      Run the data pipeline (<code className="text-fg">skillmatch pipeline</code>) to collect real
      postings. Nothing on this page is filled in until real data exists.
    </EmptyState>
  );
}
