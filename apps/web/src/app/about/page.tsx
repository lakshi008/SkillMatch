import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";
import { EvaluationView } from "@/components/views/evaluation-view";
import { SourcesList } from "@/components/sources-list";

export const metadata: Metadata = {
  title: "Methodology",
  description: "How SkillMatch collects data, extracts skills, matches jobs and evaluates itself.",
};

function Section({
  id,
  title,
  children,
}: {
  id: string;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section id={id} aria-labelledby={`${id}-h`} className="border-t border-line py-12">
      <h2 id={`${id}-h`} className="mb-5 text-display-md font-semibold">
        {title}
      </h2>
      <div className="space-y-4 text-fg-muted [&_p]:max-w-[70ch]">{children}</div>
    </section>
  );
}

export default function AboutPage() {
  return (
    <div className="container py-10">
      <PageHeader title="How SkillMatch works">
        The methods, the measured results, the known limits, where the data comes from, and what
        happens to your resume.
      </PageHeader>

      <Section id="method" title="Method">
        <p>
          <strong className="text-fg">Collection.</strong> Once a day each approved source is
          queried with a polite delay and a clear User-Agent. The raw response is saved as a dated
          snapshot, so the pipeline can be re-run without calling the API again.
        </p>
        <p>
          <strong className="text-fg">Cleaning.</strong> HTML and boilerplate (anti-spam lines,
          equal-opportunity statements) are removed. Titles, companies and locations are normalised.
          Salaries are taken from structured fields, or parsed from text only on lines that mention
          pay, and implausible values are discarded rather than guessed. The same job posted on two
          boards is merged using fuzzy matching on company, title and description.
        </p>
        <p>
          <strong className="text-fg">Skill extraction.</strong> A hand-curated taxonomy of 200+
          skills, each with aliases, is matched with spaCy’s PhraseMatcher. Names that are ordinary
          words (Go, Rust, Spark) only match with exact capitalisation and not at the start of a
          sentence. An improved method adds a linker that maps typos and variants to the taxonomy
          using sentence embeddings, or fuzzy string similarity if embeddings are unavailable.
          Skills under “nice to have” style headings are marked as preferred.
        </p>
        <p>
          <strong className="text-fg">Matching.</strong> The default score is weighted skill
          coverage: each skill in a job weighs its inverse document frequency (rarer skills weigh
          more), times 1.0 if required or 0.5 if preferred. Keyword overlap, TF-IDF, BM25 and
          embedding search are also available, and a LightGBM ranker combines them once enough human
          ratings exist to train it.
        </p>
        <p>
          <strong className="text-fg">Skill gap.</strong> A job counts as reachable when you cover a
          chosen share of its required skill weight. For every missing skill, the tool counts how
          many more jobs become reachable, then builds a greedy learning path.
        </p>
      </Section>

      <Section id="evaluation" title="Evaluation">
        <p>
          All scores below come from labels written by people. Skill extraction is compared with a
          hand-labelled gold set; matching is compared with 0–2 relevance ratings from consenting
          raters, using NDCG@10, MRR and precision at 5 and 10. Where labels don’t exist yet, this
          page says so instead of showing a number.
        </p>
        <EvaluationView />
      </Section>

      <Section id="limitations" title="Limitations">
        <ul className="list-disc space-y-2 pl-5 marker:text-fg-faint">
          <li>
            The sources lean towards remote and English-language roles, so they don’t represent the
            whole job market.
          </li>
          <li>
            Several feeds only expose recent postings (Jobicy: 7 days). A job that drops out of a
            feed is marked as no longer listed, which is not proof it was filled.
          </li>
          <li>Adzuna returns shortened descriptions, so fewer skills are found in its postings.</li>
          <li>
            Trends only cover days on which data was actually collected. Early on, that is a short
            window.
          </li>
          <li>
            Role families come from title rules and can misfile unusual titles. Salaries are not
            converted between currencies.
          </li>
          <li>
            The match percentage measures skill coverage. It ignores experience, location
            preferences, visas and everything else a recruiter weighs.
          </li>
        </ul>
      </Section>

      <Section id="sources" title="Data sources and attribution">
        <p>
          Every source was checked against its published terms before use. Sources whose terms
          forbid passing listings on, and sites that prohibit scraping such as LinkedIn and Indeed,
          are not used. Each job links to its original posting.
        </p>
        <SourcesList />
      </Section>

      <Section id="privacy" title="Privacy">
        <p>
          Resumes are processed in memory only. The file is parsed to text, skills are extracted,
          and both are discarded when the request ends. Resumes are never written to disk, stored in
          the database, or logged, and nothing about you is sent to a third party.
        </p>
        <p>
          Skill lists you type are used for that request only. Requests are rate-limited by IP
          address; the address is held in memory for the rate limit window and not stored.
        </p>
      </Section>
    </div>
  );
}
