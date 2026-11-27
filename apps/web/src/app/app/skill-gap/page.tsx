import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";
import { SkillGapView } from "@/components/views/skill-gap-view";

export const metadata: Metadata = {
  title: "Skill gap",
  description: "See which skill would make you eligible for the most additional real tech jobs.",
};

export default function SkillGapPage() {
  return (
    <section className="container py-10">
      <PageHeader title="What to learn next">
        Missing skills ranked by how many more real postings each would put within reach, computed
        from the current job index.
      </PageHeader>
      <SkillGapView />
    </section>
  );
}
