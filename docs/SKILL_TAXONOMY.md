# Skill taxonomy

`pipelines/skills/taxonomy.yaml` holds 204 hand-curated skills across languages, frontend,
backend, databases, cloud, DevOps, data engineering, analytics, ML, generative AI, mobile,
testing, security, tools and practices.

## Why hand-curated instead of ESCO or O*NET

Both were considered. ESCO (European Commission) is free to reuse with attribution, and O*NET is
published under CC BY 4.0. They were not imported because:

1. Their skill concepts are broad occupational descriptions ("use databases") rather than the
   concrete technologies job postings name (PostgreSQL, dbt, Terraform).
2. Mapping their thousands of concepts to tech-stack terms would itself be a large labelling
   project.

If you later want ESCO or O*NET alignment, add a `esco_uri` / `onet_code` field per skill and
keep their attribution in this file.

## Format

```yaml
- {name: Go, category: language, aliases: [golang], exact: [Go]}
```

- `aliases` match case-insensitively (pytorch, PyTorch and torch all map to **PyTorch**).
- `exact` matches with exact capitalisation only. It's for names that are ordinary words in lower
  case (Go, Rust, Spark, R, Excel). Single-token exact matches are also rejected at the start of a
  sentence, where capitalisation tells you nothing.
- When a skill has `exact` entries, its name is not added as a case-insensitive alias.

## Growing it from the data

`skillmatch suggest-skills` lists frequent terms from collected postings that are not yet in the
taxonomy. Review them by hand, add real skills with sensible aliases, then run
`skillmatch process --all` and re-run the evaluation.
