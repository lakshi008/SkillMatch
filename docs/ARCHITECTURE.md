# Architecture

```mermaid
flowchart LR
  subgraph Sources["Public job APIs"]
    R[Remote OK]
    J[Jobicy]
    H[HN Who is hiring<br/>via Algolia]
    A[Adzuna<br/>optional key]
  end

  subgraph Pipeline["Python pipeline (skillmatch CLI)"]
    C[collect<br/>polite client, daily snapshots]
    P[process<br/>clean, normalise, dedupe,<br/>extract skills]
    B[build<br/>TF-IDF, BM25, FAISS,<br/>skill matrix, analytics]
  end

  RAW[(data/raw<br/>json.gz snapshots)]
  DB[(PostgreSQL<br/>jobs, skills, runs,<br/>snapshots)]
  ART[(data/artifacts<br/>indexes + analytics.json)]

  API[FastAPI<br/>models loaded once]
  WEB[Next.js app]
  EVAL[Evaluation<br/>gold labels, human ratings,<br/>MLflow]

  R & J & H & A --> C
  C --> RAW
  C --> DB
  DB --> P --> DB
  DB --> B --> ART
  ART --> API
  DB --> API
  API --> WEB
  ART --> EVAL
  DB --> EVAL
  EVAL -->|ranker.joblib| ART
```

## Repository layout

| Path | Responsibility |
|---|---|
| `core/` | Settings (env-driven), logging, SQLAlchemy models, sessions |
| `alembic/` | Database migrations |
| `pipelines/collectors/` | One collector per source behind `Collector` (`fetch_raw` + `parse`) |
| `pipelines/collect.py` | Snapshots, upserts, removal tracking, run monitoring |
| `pipelines/text.py`, `salary.py`, `process.py` | Cleaning, normalisation, dedup, quality report |
| `pipelines/skills/` | Taxonomy, dictionary extractor, embedding/fuzzy linker |
| `pipelines/label_gold.py` | Hand-labelling CLI for the skill gold set |
| `pipelines/cli.py` | The `skillmatch` command |
| `ml/corpus.py` | Builds all retrieval artifacts from the database |
| `ml/matching.py` | Six matching methods plus explanations |
| `ml/skill_gap.py` | Marginal-gain and greedy learning-path recommender |
| `ml/analytics.py` | Trends (DuckDB), co-occurrence, clustering, salaries |
| `ml/rating.py`, `ml/evaluation.py`, `ml/metrics.py` | Human ratings, metrics, ranker CV, report |
| `apps/api/` | FastAPI service and its Dockerfile |
| `apps/web/` | Next.js app and its Dockerfile |

## Key decisions (and why)

**Monorepo with Python packages at the root.** `core`, `pipelines` and `ml` are shared by the CLI,
the API and the tests. Keeping them as top-level packages (instead of nesting under `apps/api`)
avoids duplicating code between the API and the pipeline, which run from the same Docker image.

**Raw snapshots on disk, structured data in Postgres.** Snapshots are the audit trail and make
parsing replayable (`fetch_raw` and `parse` are separate). Postgres holds what the app queries.

**"Removed" means "dropped out of the feed".** Several sources only expose a recent window, so
absence is not proof a role closed. The UI and docs say this explicitly. Adzuna is
query-based, so removal tracking is disabled for it.

**Hand-curated taxonomy with aliases.** Precise, explainable, and easy to evaluate. The linker
recovers variants the dictionary misses. See `SKILL_TAXONOMY.md`.

**Weighted skill coverage as the default and displayed score.** Each skill weighs
IDF × (1.0 required / 0.5 preferred). It is interpretable ("you cover 72% of this job's weighted
requirements"), which matters more for a user-facing score than a raw model output. Other methods
change the order, never the displayed percentage.

**Learned ranker only after human ratings exist.** The LightGBM LambdaRank model needs labels,
and the project rules forbid generating them. Until ratings exist, the ranker is not offered.
When it is trained, evaluation uses GroupKFold by profile so no profile leaks across folds.

**Pooled, method-blind rating.** Candidates for raters are pooled from every method's top 10 and
shuffled (TREC-style), so the ratings don't favour whichever method chose the candidates.

**Condensed-list evaluation.** Methods re-rank only the jobs that were actually rated for a
profile. Unrated jobs are never assumed irrelevant.

**Analytics precomputed at build time.** Trends, co-occurrence, clusters and salary stats are
written to `analytics.json`, so the API serves them in milliseconds. The API reloads artifacts
automatically when `manifest.json` changes, so a pipeline run needs no API restart.

**Optional embeddings.** sentence-transformers and FAISS are an extra. Without them, the linker
falls back to fuzzy matching and the embedding method is hidden. CI builds the slim image.

**Client-side data fetching in the web app.** Pages are static shells that call the API from the
browser. That keeps the web container independent of the API's internal address and lets every
page show proper loading, empty and error states.
