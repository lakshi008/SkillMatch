# Data sources

Every source was checked against its own published documentation and terms **before** any
collector was written. Terms change, so re-check each link before deploying publicly and update
the "Last checked" date.

**Last checked:** 2026-11-27

| Source | Endpoint | Auth | Rate limit / politeness | Attribution required | Redistribution | Decision |
|---|---|---|---|---|---|---|
| Remote OK | `https://remoteok.com/api` | None | One request per run, once a day | Followed link (no `nofollow`) to the job's Remote OK URL, and name "Remote OK". Logo not allowed without permission | Allowed with the attribution above; API access can be suspended if it's missing | **Use** |
| Jobicy | `https://jobicy.com/api/jobs` (cursor pages) | None | 30 req/s/IP shared quota; at most one automated pass per hour; avoid minute 00; honour `Retry-After` | Credit Jobicy as the source; free-API apply links must stay on the Jobicy listing; don't present listings as your own | Explicitly allowed: storing, caching, redistributing, and AI-derived outputs (skills, match scores, explanations) | **Use** |
| Hacker News "Who is hiring?" | Algolia HN Search API, `https://hn.algolia.com/api/v1` | None | 10,000 requests/hour/IP (a run uses about 2) | Credit Hacker News and Algolia; link each post to its HN comment | Posts belong to their authors; only short excerpts are shown, always linked | **Use** |
| Adzuna | `https://api.adzuna.com/v1/api/jobs/{country}/search/{page}` | Free `app_id` + `app_key` | Default per-key limits shown in your Adzuna account | Every displayed advert labelled "Jobs by Adzuna" (at least 116×23 px), linking to Adzuna. Predicted salaries need "Adzuna Jobsworth" labelling | Personal and academic research use permitted; ongoing commercial use needs a licence | **Use when a key is configured** (predicted salaries dropped) |
| Arbeitnow | `https://www.arbeitnow.com/api/job-board-api` | None | "Please do not abuse" | Link back to Arbeitnow | **Conflicting.** The API section allows use with a link back and says permission can be revoked. The site's general licence grants "personal, non-commercial transitory viewing only" and forbids "public display" | **Built, disabled by default. Needs the owner's decision** |
| Remotive | Public API | None | n/a | n/a | API terms ask not to submit Remotive jobs to third-party websites; robots.txt disallows the API path | **Skip** |
| Himalayas | Public API | None | n/a | n/a | Terms: show jobs only on sites you operate, do not pass them to other job boards or aggregators | **Skip** |
| We Work Remotely | RSS feeds | None | n/a | n/a | No readable terms covering reuse could be verified | **Skip** (unclear terms, per project rules) |
| LinkedIn, Indeed, Glassdoor | n/a | n/a | n/a | n/a | Prohibit scraping; no public feed for this use | **Never used** |

## How the rules are enforced in code

| Rule | Where |
|---|---|
| Clear User-Agent with contact email | `pipelines/collectors/http.py` (`CONTACT_EMAIL`) |
| Minimum delay between requests, exponential backoff on 429/5xx, `Retry-After` honoured | `PoliteClient` in `pipelines/collectors/http.py` |
| One snapshot per source per day; re-runs reuse the file instead of calling the API | `pipelines/collect.py` |
| Remote OK followed link + source name | `SourceLink` component (`rel="noopener"`, no `nofollow`) |
| Jobicy apply link stays on Jobicy | the stored `url` is the Jobicy listing URL; no ATS key is used |
| "Jobs by Adzuna" label on every Adzuna listing | `AdzunaLabel` in `apps/web/src/components/source-link.tsx` |
| Adzuna predicted salaries excluded | `pipelines/collectors/adzuna.py` |
| HN author usernames not stored | dropped in `HNWhoIsHiringCollector.fetch_raw` |
| Every job shows its source and links to the original | job cards, match cards, hero preview |
| Daily cron avoids minute 00 | `.github/workflows/collect.yml` (`17 6 * * *`) |

## Decision needed from the project owner

**Arbeitnow.** If you decide the API-specific permission (link back) governs API use, enable it by
adding `arbeitnow` to `ENABLED_SOURCES`. If you read the general licence as forbidding public
display, leave it off. The rest of the system works the same either way.

## Known coverage biases

Remote OK, Jobicy and HN skew towards remote, English-language, US/EU-facing roles. Adzuna adds
country-specific coverage (default `ADZUNA_COUNTRY=in`), but its API returns truncated
descriptions, so fewer skills are extracted per Adzuna posting. These biases are listed in the
UI's Limitations section.
