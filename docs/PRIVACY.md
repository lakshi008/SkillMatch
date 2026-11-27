# Privacy

## Resumes

- Uploaded resumes (PDF or DOCX, max 5 MB) are read **in memory only** by `ml/resume.py`.
- The bytes are parsed to text, skills are extracted, and both are discarded when the request
  ends (`del` is called explicitly in `apps/api/skillmatch_api/routers/match.py`).
- Resumes are never written to disk, stored in the database, or passed to the logger. No code path
  logs request bodies.
- The response contains only the recognised skill names and the matched jobs, not resume text.

## Skill lists

Typed skills are used for the single request and not stored.

## Rate limiting

Requests are rate-limited per client IP (`slowapi`, in-memory). The IP is held only for the
limit window and is not persisted.

## Evaluation data (offline, opt-in)

- **Gold skill labels** (`data/gold/`) contain job IDs and skill names typed by the labeller. No
  personal data.
- **Rater profiles** (`data/ratings/profiles.jsonl`) store a non-identifying label (for example
  `peer-1`) and a **skill list only**, and only after the person explicitly confirms consent in
  the CLI. If a resume is used to suggest skills, it is read in memory and never saved.
- **Ratings** store profile ID, job ID, the 0/1/2 rating, the rater's chosen name, and a timestamp.
- All of `data/` is gitignored and never committed.

## Job data

Job postings are public listings from the sources in `DATA_SOURCES.md`. For Hacker News posts,
author usernames are dropped before snapshots are saved.

## Third parties

The app makes no calls to third-party services on behalf of users. The embedding model is
downloaded once from Hugging Face and then runs locally.
