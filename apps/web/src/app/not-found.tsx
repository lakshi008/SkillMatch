import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <section className="container flex min-h-[60vh] flex-col items-start justify-center gap-4 py-20">
      <p className="font-display text-7xl font-semibold text-fg-faint">404</p>
      <h1 className="text-display-md font-semibold">This page isn’t in the index</h1>
      <p className="max-w-[52ch] text-fg-muted">
        The address may be mistyped, or the page was moved. Head back to the start or go straight to
        matching your skills.
      </p>
      <div className="flex gap-3">
        <Button asChild>
          <Link href="/">Go to the home page</Link>
        </Button>
        <Button asChild variant="secondary">
          <Link href="/app/match">Match my skills</Link>
        </Button>
      </div>
    </section>
  );
}
