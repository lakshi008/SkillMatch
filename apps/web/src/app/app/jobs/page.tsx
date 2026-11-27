import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";
import { JobsView } from "@/components/views/jobs-view";

export const metadata: Metadata = { title: "Browse jobs" };

export default function JobsPage() {
  return (
    <section className="container py-10">
      <PageHeader title="Browse jobs">
        Every currently listed tech posting, deduplicated across sources. Each one links to the
        original listing on the board it came from.
      </PageHeader>
      <JobsView />
    </section>
  );
}
