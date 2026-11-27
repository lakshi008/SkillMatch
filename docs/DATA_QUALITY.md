# Data quality: what goes wrong and how it's handled

Each `skillmatch process` run writes a report with real counts to
`data/reports/quality_<date>.md` (rows before and after every stage). This page documents the
rules those reports measure.

| Problem | Example | Handling | Code |
|---|---|---|---|
| HTML in descriptions | `<p>`, `<li>`, entities, `&nbsp;` | Parsed with BeautifulSoup; block tags become line breaks; Unicode NFKC-normalised | `pipelines/text.py:html_to_text` |
| Anti-spam and boilerplate lines | Remote OK "Please mention the word … when applying"; EEO statements; `#LI-` tags | Line-level regex removal (patterns listed in `BOILERPLATE_PATTERNS`) | `pipelines/text.py` |
| Noisy titles | `Senior Data Engineer (Remote, EU)`, `(m/w/d)` | Location/contract/gender tags stripped for the normalised title; original kept for display | `normalize_title` |
| Seniority hidden in titles | `Sr.`, `Staff`, `Principal` | Rule-based mapping to intern/junior/mid/senior/lead | `detect_seniority` |
| Non-tech roles mixed in | Sales, recruiting, support | Title rules assign `other`; excluded from matching and analytics by default | `classify_role_family` |
| Company name variants | `Acme Inc.` vs `ACME` | Lower-cased, legal suffixes removed | `normalize_company` |
| Remote vs location | `Remote - Worldwide`, `Anywhere` | `is_remote` flag plus cleaned location | `normalize_location` |
| Salary "0" meaning not disclosed | Remote OK `salary_min: 0` | Treated as missing, never as zero pay | `positive_or_none` |
| Salary only in free text | HN header line `… | $140k–$180k` | Parsed only from header lines or lines with pay keywords; implausible values rejected | `pipelines/salary.py` |
| Non-yearly pay | `$60/hr` | Converted with documented factors (2080 h, 260 d, 52 wk, 12 mo) | `to_yearly` |
| Adzuna predicted salaries | `salary_is_predicted: 1` | Dropped | `adzuna.py` |
| Cross-posted duplicates | Same job on Remote OK and Jobicy | Fuzzy match on company (≥90) and title (≥90), plus description (≥80) when both are long; union-find groups; longest text kept as canonical | `pipelines/process.py:deduplicate` |
| Jobs leaving the feed | Jobicy only exposes 7 days | Marked `removed` (= "no longer in feed"), only if that run returned data; never on a failed run | `pipelines/collect.py:ingest` |
| Broken source / parser drift | API returns `[]` | Run flagged `zero_result_flag`; visible in `skillmatch status` and the UI | `runs` table |
| Missing fields | No company or date | Left NULL and counted in the report; never guessed | `clean_job` |
