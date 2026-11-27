import Link from "next/link";
import { Logo } from "./logo";

export function SiteFooter() {
  return (
    <footer className="mt-24 border-t border-line">
      <div className="container grid gap-8 py-12 md:grid-cols-[1.4fr_1fr_1fr]">
        <div className="space-y-3">
          <Logo />
          <p className="max-w-[46ch] text-sm text-fg-muted">
            A student portfolio project. Job listings come from public APIs and always link back to
            the original posting: Remote OK, Jobicy, Hacker News (via the Algolia HN Search API),
            and Adzuna when enabled.
          </p>
        </div>
        <div>
          <h2 className="mb-3 text-sm font-semibold">Product</h2>
          <ul className="space-y-2 text-sm text-fg-muted">
            <li>
              <Link prefetch={false} className="hover:text-fg" href="/app/match">
                Match my skills
              </Link>
            </li>
            <li>
              <Link prefetch={false} className="hover:text-fg" href="/app/skill-gap">
                Skill gap
              </Link>
            </li>
            <li>
              <Link prefetch={false} className="hover:text-fg" href="/app/trends">
                Market trends
              </Link>
            </li>
            <li>
              <Link prefetch={false} className="hover:text-fg" href="/app/jobs">
                Browse jobs
              </Link>
            </li>
          </ul>
        </div>
        <div>
          <h2 className="mb-3 text-sm font-semibold">Transparency</h2>
          <ul className="space-y-2 text-sm text-fg-muted">
            <li>
              <Link prefetch={false} className="hover:text-fg" href="/about#method">
                Methodology
              </Link>
            </li>
            <li>
              <Link prefetch={false} className="hover:text-fg" href="/about#evaluation">
                Evaluation results
              </Link>
            </li>
            <li>
              <Link prefetch={false} className="hover:text-fg" href="/about#sources">
                Data sources and attribution
              </Link>
            </li>
            <li>
              <Link prefetch={false} className="hover:text-fg" href="/about#privacy">
                Privacy
              </Link>
            </li>
          </ul>
        </div>
      </div>
      <div className="container border-t border-line py-5 text-xs text-fg-faint">
        Not affiliated with any job board. Listing content belongs to its publishers.
      </div>
    </footer>
  );
}
