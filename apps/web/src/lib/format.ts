export const ROLE_LABELS: Record<string, string> = {
  ml_ai: "ML / AI Engineering",
  data_science: "Data Science",
  data_engineering: "Data Engineering",
  data_analytics: "Data & BI Analytics",
  devops_cloud: "DevOps / Cloud / SRE",
  security: "Security",
  mobile: "Mobile",
  fullstack: "Full-stack",
  frontend: "Frontend",
  backend: "Backend",
  qa_testing: "QA / Testing",
  embedded: "Embedded",
  software_engineering: "Software Engineering (general)",
  other: "Non-tech / other",
};

export const roleLabel = (k: string | null | undefined) =>
  k ? (ROLE_LABELS[k] ?? k) : "Unclassified";

export function fmtNumber(n: number | null | undefined): string {
  if (n === null || n === undefined) return "–";
  return new Intl.NumberFormat("en").format(n);
}

export function fmtPct(x: number | null | undefined, digits = 0): string {
  if (x === null || x === undefined) return "–";
  return `${(x * 100).toFixed(digits)}%`;
}

export function fmtMoney(v: number, currency: string): string {
  try {
    return new Intl.NumberFormat("en", {
      style: "currency",
      currency,
      notation: "compact",
      maximumFractionDigits: 1,
    }).format(v);
  } catch {
    return `${Math.round(v).toLocaleString()} ${currency}`;
  }
}

export function fmtSalary(j: {
  salary_min: number | null;
  salary_max: number | null;
  salary_currency: string | null;
  salary_period: string | null;
}): string | null {
  if (!j.salary_currency || (!j.salary_min && !j.salary_max)) return null;
  const lo = j.salary_min ? fmtMoney(j.salary_min, j.salary_currency) : null;
  const hi = j.salary_max ? fmtMoney(j.salary_max, j.salary_currency) : null;
  const range = lo && hi && lo !== hi ? `${lo}–${hi}` : (lo ?? hi);
  const per =
    j.salary_period && j.salary_period !== "year" ? ` per ${j.salary_period}` : " per year";
  return `${range}${per}`;
}

export function timeAgo(iso: string | null | undefined): string {
  if (!iso) return "Date not given";
  const d = new Date(iso);
  const days = Math.floor((Date.now() - d.getTime()) / 86_400_000);
  if (days <= 0) return "Today";
  if (days === 1) return "Yesterday";
  if (days < 31) return `${days} days ago`;
  return d.toLocaleDateString("en", { day: "numeric", month: "short", year: "numeric" });
}

export function fmtDateTime(iso: string | null | undefined): string {
  if (!iso) return "never";
  return new Date(iso).toLocaleString("en", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
