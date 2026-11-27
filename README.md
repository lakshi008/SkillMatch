<div align="center">

# SkillMatch

**Explainable job matching and skill-gap analysis on real tech job postings.**

### [Live demo](https://skill-match-phi-nine.vercel.app/)

![CI](https://github.com/lakshi008/SkillMatch/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB)
![Next.js](https://img.shields.io/badge/Next.js-15-black)
![License](https://img.shields.io/badge/license-MIT-green)

</div>

SkillMatch collects tech postings every day from public job APIs, extracts the skills each one
asks for, and tells you which jobs your skills already fit, what you're missing, why each job
ranked where it did, and which single skill would open up the most new jobs.

## Screenshots

| Landing page with live preview | Match results with explanations |
|---|---|
| ![Landing](docs/screenshots/landing.png) | ![Match](docs/screenshots/match.png) |

| Skill gap | Market trends |
|---|---|
| ![Skill gap](docs/screenshots/skill-gap.png) | ![Trends](docs/screenshots/trends.png) |

<sub>Captured from the running app with real collected data (`scripts/screenshots.py`).</sub>

## What it does

- **Collects** postings daily from Remote OK, Jobicy, Hacker News "Who is hiring?" and Adzuna,
  with retries, backoff, rate limiting, and idempotent daily snapshots.
- **Cleans** the messy text: strips HTML and boilerplate, normalises titles, locations and
  salaries, and merges the same job posted on several boards using fuzzy matching.
- **Extracts skills** with a 204-skill taxonomy and alias normalisation (`torch`, `PyTorch` →
  PyTorch), plus an embedding-based linker for variants the dictionary misses. It also separates
  required skills from nice-to-haves.
- **Matches** a resume (PDF/DOCX, processed in memory only) or a skill list against every job,
  with six methods compared on the same benchmark.
- **Explains** every match: skills you have, skills you're missing, and the reasons for the score.
- **Recommends what to learn next**, ranked by how many additional jobs each skill would make you
  eligible for, plus a greedy learning path.
- **Shows the market**: skill demand over time, a skill co-occurrence graph, unsupervised role
  clusters, and stated salary distributions.

## Architecture

```mermaid
flowchart LR
  S[Public job APIs] -->|polite daily collection| C[Collectors]
  C --> RAW[(Raw snapshots)]
  C --> DB[(PostgreSQL)]
  DB --> P[Clean, dedupe,<br/>extract skills] --> DB
  DB --> B[Build indexes<br/>TF-IDF, BM25, FAISS,<br/>analytics] --> ART[(Artifacts)]
  ART --> API[FastAPI]
  DB --> API
  API --> WEB[Next.js app]
  H[Human labels<br/>and ratings] --> E[Evaluation<br/>+ MLflow] --> ART
```

More detail and the reasoning behind each design decision: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Matching methods

| Method | Idea |
|---|---|
| Keyword overlap | Share of a job's skills the candidate has |
| TF-IDF | Cosine similarity of profile text and job text (1–2 grams) |
| BM25 | Okapi BM25 with the profile as the query |
| Sentence embeddings | `all-MiniLM-L6-v2` vectors searched with FAISS |
| **Weighted skills** (default) | Coverage where each skill weighs IDF × (1.0 required, 0.5 preferred), so rare required skills count most |
| LightGBM ranker | LambdaRank over all signals, trained only on human ratings, evaluated with GroupKFold by profile |

## Results

All numbers come from human labels. Nothing is simulated. Full, auto-generated report:
[docs/EVALUATION.md](docs/EVALUATION.md).

| Task | Metric | Result |
|---|---|---|
| Skill extraction (dictionary) | Micro F1 vs. hand-labelled gold set | not yet evaluated |
| Skill extraction (dictionary + linker) | Micro F1 vs. hand-labelled gold set | not yet evaluated |
| Matching (all six methods) | NDCG@10, MRR, P@5, P@10 vs. human ratings | not yet evaluated |

## Tech stack

| Layer | Tools |
|---|---|
| Data and ML | Python 3.12, pandas, DuckDB, spaCy, scikit-learn, rank-bm25, sentence-transformers, FAISS, LightGBM, MLflow |
| Backend | FastAPI, Pydantic, SQLAlchemy 2, Alembic, PostgreSQL, slowapi |
| Frontend | Next.js 15 (App Router), TypeScript, Tailwind CSS, shadcn/ui-style components on Radix, Framer Motion, Recharts, d3-force |
| Quality | pytest, ruff, mypy, ESLint, Prettier, pre-commit, GitHub Actions |
| Delivery | Multi-stage non-root Docker images, Docker Compose |

## Data sources and ethics

Every source was checked against its published terms before use, and the decisions are recorded
in [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md). Sources whose terms forbid passing listings on
were left out, and sites that prohibit scraping (LinkedIn, Indeed) are never touched. Each job in
the UI names its source and links to the original posting, in the form each source asks for.

There is no fabricated data anywhere: no fake jobs, testimonials, logos or metrics. If something
has not been measured, the app says "not yet evaluated".

## Privacy

Uploaded resumes are parsed in memory and discarded when the request ends. They are never written
to disk, stored, or logged. See [docs/PRIVACY.md](docs/PRIVACY.md).

## Project structure

```
skillmatch/
├── apps/
│   ├── api/            FastAPI service (+ Dockerfile)
│   └── web/            Next.js app (+ Dockerfile)
├── core/               config, logging, database models
├── pipelines/          collectors, cleaning, skill extraction, labelling CLI
├── ml/                 matching, ranking, skill gap, analytics, evaluation
├── alembic/            migrations
├── notebooks/          EDA
├── tests/              pytest suite
├── docs/               architecture, data sources, evaluation, privacy, deployment
└── docker-compose.yml
```

## Limitations

- The sources skew towards remote, English-language roles.
- Several feeds expose only recent postings, so "no longer listed" doesn't prove a job was filled.
- Trends cover only the days data was actually collected.
- Role families come from title rules; salaries are not converted between currencies.
- The match score measures skill coverage, not hiring likelihood.

## License

MIT. Job listing content belongs to its publishers.
