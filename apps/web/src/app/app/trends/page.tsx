import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";
import { TrendsView } from "@/components/views/trends-view";

export const metadata: Metadata = { title: "Market trends" };

export default function TrendsPage() {
  return (
    <section className="container py-10">
      <PageHeader title="Market trends">
        Skill demand over time, skills that travel together, role clusters and stated salaries.
        Short histories are labelled as such.
      </PageHeader>
      <TrendsView />
    </section>
  );
}
