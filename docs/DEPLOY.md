# Deployment

Free tiers change. These were checked on 2026-11-27; re-check before relying on them.

## Setup at a glance

| Part | Host (free tier) | Why |
|---|---|---|
| PostgreSQL | **Neon** | 1 GB per project, scales to zero, doesn't expire |
| FastAPI | **Render** web service (Docker, Free instance) | Builds `apps/api/Dockerfile`; sleeps after 15 min idle, wakes in about a minute |
| Next.js | **Vercel** (Hobby) | Hobby is for personal, non-commercial use, which a portfolio fits |
| Daily collection | **GitHub Actions** (`collect.yml`) | Builds the same image as Render, runs the pipeline, publishes indexes to Postgres |

## How data flows in production

Render's free instances have an **ephemeral disk**: local files vanish on every restart or
spin-down, and persistent disks aren't available on Free. So the API never builds or
stores indexes itself:

1. GitHub Actions runs `skillmatch pipeline --publish`, which collects jobs, processes them,
   builds the indexes, and stores them in Postgres as one compressed bundle (`artifact_bundles`).
2. On startup, the API (`PULL_ARTIFACTS_ON_START=true`) downloads the newest bundle. While
   running, it checks for a newer one every 10 minutes.
3. Both build from `requirements.lock`, so pickled indexes load with identical library versions.

Evaluation results come from labels you make locally; `skillmatch eval-*` writes
`docs/evaluation.json`, which you commit, and the deployed API serves it.

## Environment variables

**Render (API):**

| Key | Value |
|---|---|
| `DATABASE_URL` | Neon string with the prefix changed to `postgresql+psycopg://` |
| `CORS_ORIGINS` | Your Vercel URL, e.g. `https://skillmatch-yourname.vercel.app` |
| `PULL_ARTIFACTS_ON_START` | `true` |
| `USE_EMBEDDINGS` | `false` (512 MB RAM is too little for PyTorch) |
| `CONTACT_EMAIL` | Your email |

**Vercel (web):** `NEXT_PUBLIC_API_URL` = your Render URL, and `NEXT_PUBLIC_SITE_URL` = your
Vercel URL. Both are baked in at build time, so redeploy after changing them.

**GitHub (Actions):**
- Secrets: `DATABASE_URL`, and optionally `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`.
- Variables: `ENABLE_COLLECTION=true`, `CONTACT_EMAIL`, and optionally `API_URL` (wakes the API
  after each run).

## Known trade-offs

- The first visit after 15 idle minutes waits about a minute; the site shows a "waking up"
  banner and retries automatically.
- Render grants 750 free instance hours a month per workspace, which covers one always-on
  service. Don't add a second free service that runs all the time.
- The learned ranker isn't in production: it trains on ratings stored on your machine. The
  live site uses the weighted-skill method, as documented.
- Neon's 1 GB covers many months of postings. If it fills up, writes fail; delete old removed
  jobs or upgrade.
