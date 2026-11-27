import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";
import { DashboardView } from "@/components/views/dashboard-view";

export const metadata: Metadata = { title: "Market overview" };

export default function DashboardPage() {
  return (
    <section className="container py-10">
      <PageHeader title="Market overview">
        What the collected tech postings ask for right now. Every number is computed from the
        database.
      </PageHeader>
      <DashboardView />
    </section>
  );
}
