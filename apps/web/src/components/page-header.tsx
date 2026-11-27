import type { ReactNode } from "react";

export function PageHeader({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="mb-8 space-y-2">
      <h1 className="text-display-lg font-semibold">{title}</h1>
      {children && <div className="max-w-[68ch] text-fg-muted">{children}</div>}
    </div>
  );
}
