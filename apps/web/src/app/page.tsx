import Link from "next/link";
import {
  FileText,
  GitCompareArrows,
  LineChart,
  ListChecks,
  ShieldCheck,
  Target,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { HeroPreview } from "@/components/hero-preview";
import { StatsStrip } from "@/components/stats-strip";
import { SourcesList } from "@/components/sources-list";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";

const STEPS = [
  {
    title: "Collect",
    body: "Once a day, public job APIs are queried politely and each response is saved as a dated snapshot.",
  },
  {
    title: "Clean",
    body: "HTML and boilerplate are stripped, titles and salaries normalised, and the same job posted on two boards is merged.",
  },
  {
    title: "Extract skills",
    body: "A 200+ skill taxonomy with aliases (torch, PyTorch) finds skills and whether each is required or a nice-to-have.",
  },
  {
    title: "Match and explain",
    body: "Your skills are scored against every job, rare required skills weigh most, and every score shows its reasons.",
  },
];

const FEATURES = [
  {
    icon: Target,
    title: "Matches you can argue with",
    body: "Each result lists the skills you have, the ones you’re missing, and the reasons behind the score, not a black-box number.",
    href: "/app/match",
    wide: true,
  },
  {
    icon: ListChecks,
    title: "What to learn next",
    body: "Skills ranked by how many more jobs each one would make you eligible for, plus a step-by-step learning path.",
    href: "/app/skill-gap",
  },
  {
    icon: LineChart,
    title: "Market trends",
    body: "Skill demand over time, which skills appear together, role clusters, and stated salary ranges.",
    href: "/app/trends",
  },
  {
    icon: FileText,
    title: "Resume in, nothing stored",
    body: "Upload a PDF or DOCX. It’s read in memory to find skills and discarded when the request ends.",
    href: "/about#privacy",
  },
  {
    icon: GitCompareArrows,
    title: "Six methods, one benchmark",
    body: "Keyword, TF-IDF, BM25, embeddings, weighted skills and a learned ranker are compared on human ratings.",
    href: "/about#evaluation",
  },
];

const FAQ = [
  {
    q: "Where do the jobs come from?",
    a: "From public job APIs whose terms allow this use: Remote OK, Jobicy, the monthly Hacker News “Who is hiring?” thread, and Adzuna when an API key is configured. Sites that prohibit scraping, such as LinkedIn and Indeed, are never touched. Every job links back to its original posting.",
  },
  {
    q: "What does the match percentage mean?",
    a: "It’s the share of a job’s skill requirements you cover, where each skill is weighted by rarity (rare skills count more) and by whether it is required (full weight) or preferred (half weight). It is a coverage score, not a hiring probability.",
  },
  {
    q: "Is my resume saved?",
    a: "No. The file is parsed in memory, skills are extracted, and both the file and its text are dropped when the request finishes. Nothing is written to disk, to the database, or to logs.",
  },
  {
    q: "How accurate is it?",
    a: "Accuracy is measured against hand-labelled skills and human relevance ratings, and the results are published on the Method page. Until those labels exist, the page says “not yet evaluated” rather than showing a made-up number.",
  },
  {
    q: "Why are the trends short?",
    a: "Trends are built only from snapshots that were actually collected, one per day. A new installation has only a few days of history, and the trends page says so.",
  },
];

export default function Home() {
  return (
    <>
      {/* Hero: the live preview is the one bold element on the page */}
      <section className="container grid items-center gap-10 pb-6 pt-14 lg:grid-cols-[1.05fr_1fr] lg:pt-20">
        <div className="space-y-6">
          <h1 className="text-display-xl font-semibold">
            Find the tech jobs your skills already fit, and the one skill that opens the most new
            ones.
          </h1>
          <p className="max-w-[52ch] text-lg text-fg-muted">
            SkillMatch reads real postings from public job boards every day, pulls out the skills
            each one asks for, and compares them with yours. You see what you match, what you’re
            missing, and why.
          </p>
          <div className="flex flex-wrap gap-3">
            <Button asChild size="lg">
              <Link href="/app/match">Match my skills</Link>
            </Button>
            <Button asChild size="lg" variant="secondary">
              <Link href="/about">How it works</Link>
            </Button>
          </div>
        </div>
        <HeroPreview />
      </section>

      <StatsStrip />

      <section id="how" aria-labelledby="how-heading" className="container py-16">
        <h2 id="how-heading" className="mb-10 max-w-[22ch] text-display-lg font-semibold">
          From raw postings to an explained match in four steps
        </h2>
        <ol className="grid gap-px overflow-hidden rounded-2xl border border-line bg-line md:grid-cols-4">
          {STEPS.map((s, i) => (
            <li key={s.title} className="bg-ink-2 p-6">
              <span className="font-display text-sm font-semibold tabular-nums text-have">
                Step {i + 1}
              </span>
              <h3 className="mt-2 text-xl font-semibold">{s.title}</h3>
              <p className="mt-2 text-sm text-fg-muted">{s.body}</p>
            </li>
          ))}
        </ol>
      </section>

      <section aria-labelledby="features-heading" className="container py-16">
        <h2 id="features-heading" className="mb-10 text-display-lg font-semibold">
          What you can do with it
        </h2>
        <div className="grid gap-4 md:grid-cols-3">
          {FEATURES.map((f) => (
            <Link
              key={f.title}
              href={f.href}
              className={`glass group flex flex-col gap-3 p-6 transition-colors hover:border-have/30 ${
                f.wide ? "md:col-span-2" : ""
              }`}
            >
              <f.icon className="size-6 text-have" aria-hidden />
              <h3 className="text-xl font-semibold group-hover:text-have">{f.title}</h3>
              <p className="max-w-[56ch] text-sm text-fg-muted">{f.body}</p>
            </Link>
          ))}
        </div>
      </section>

      <section
        id="methodology"
        aria-labelledby="method-heading"
        className="container grid gap-10 py-16 lg:grid-cols-[1fr_1.2fr]"
      >
        <div className="space-y-4">
          <h2 id="method-heading" className="text-display-lg font-semibold">
            Built on real data, measured honestly
          </h2>
          <p className="max-w-[56ch] text-fg-muted">
            Nothing on this site is synthetic. Job counts, trends and salaries are computed from
            collected postings. Model quality is measured against labels written by people, and when
            those don’t exist yet, the site says “not yet evaluated”.
          </p>
          <p className="max-w-[56ch] text-fg-muted">
            Every source was checked against its published terms before use. Sources whose terms
            forbid redistribution were left out.
          </p>
          <div className="flex items-center gap-2 text-sm text-fg-muted">
            <ShieldCheck className="size-4 text-have" aria-hidden /> Each listing credits its source
            and links to the original.
          </div>
          <Button asChild variant="secondary">
            <Link href="/about">Read the full methodology</Link>
          </Button>
        </div>
        <SourcesList compact />
      </section>

      <section aria-labelledby="plan-heading" className="container py-16">
        <h2 id="plan-heading" className="mb-8 text-display-lg font-semibold">
          Plan
        </h2>
        <div className="glass max-w-xl p-6">
          <div className="flex items-baseline justify-between">
            <h3 className="text-2xl font-semibold">Free demo</h3>
            <span className="rounded-full border border-line px-2.5 py-0.5 text-xs text-fg-muted">
              Design placeholder
            </span>
          </div>
          <p className="mt-2 text-sm text-fg-muted">
            This is a portfolio project. There are no paid plans and no payments. Everything is
            available to everyone.
          </p>
          <ul className="mt-4 space-y-1.5 text-sm">
            <li>Unlimited skill matching within the API rate limit</li>
            <li>Skill-gap analysis for every role family</li>
            <li>All market trend views</li>
          </ul>
          <Button asChild className="mt-6">
            <Link href="/app/match">Start matching</Link>
          </Button>
        </div>
      </section>

      <section aria-labelledby="faq-heading" className="container py-16">
        <h2 id="faq-heading" className="mb-6 text-display-lg font-semibold">
          Questions
        </h2>
        <Accordion type="single" collapsible className="max-w-3xl">
          {FAQ.map((f, i) => (
            <AccordionItem key={f.q} value={`q${i}`}>
              <AccordionTrigger>{f.q}</AccordionTrigger>
              <AccordionContent>{f.a}</AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
      </section>

      <section className="container py-16">
        <div className="glass flex flex-col items-start justify-between gap-6 p-8 md:flex-row md:items-center">
          <div>
            <h2 className="text-display-md font-semibold">See where you stand today</h2>
            <p className="mt-2 text-fg-muted">
              Add your skills or upload a resume to get ranked, explained matches.
            </p>
          </div>
          <Button asChild size="lg">
            <Link href="/app/match">Match my skills</Link>
          </Button>
        </div>
      </section>
    </>
  );
}
