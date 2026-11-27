# data/ (gitignored)

Everything in this folder is produced locally by the pipeline and is never committed.

| Path | Contents |
|---|---|
| `raw/<source>/<YYYY-MM-DD>.json.gz` | One idempotent daily snapshot per source, exactly as the API returned it |
| `artifacts/` | Built indexes, vectorizers, cluster and analytics outputs |
| `gold/` | Your hand-labelled skill gold set (`gold_skills.jsonl`) and the sampled job list |
| `ratings/` | Human relevance ratings (`ratings.jsonl`) and consenting rater profiles (skill lists only) |
| `reports/` | Data quality reports written by `skillmatch process` |
