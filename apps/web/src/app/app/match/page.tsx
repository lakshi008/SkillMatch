import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";
import { MatchView } from "@/components/views/match-view";

export const metadata: Metadata = {
  title: "Match my skills",
  description: "Rank real tech jobs by how well your skills or resume fit them, with explanations.",
};

export default function MatchPage() {
  return (
    <section className="container py-10">
      <PageHeader title="Match my skills">
        Ranked against every indexed tech posting. The percentage is how much of a job’s weighted
        skill requirements you cover; rare and required skills count most.
      </PageHeader>
      <MatchView />
    </section>
  );
}
