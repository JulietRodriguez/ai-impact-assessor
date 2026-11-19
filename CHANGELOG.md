# Changelog

## 0.1.0 (unreleased)

- AI system profile (YAML) with validation that reports every error at once
- Impact tier from a published points rubric, with the determinative + rights/safety override
- Scoring against the AI RMF 1.0 Core by function; implemented without evidence counts as partial
- Gap list with risk from gap type and impact tier
- Markdown AI impact assessment, JSON results and OSCAL 1.1.2 POA&M (validated against NIST's schema in CI)
- `assess`, `tier` and `catalog` commands; `--fail-under` and `--fail-on-high` CI gates
- Script to extract the AI RMF Core from NIST AI 100-1, tested against a generated PDF
- Bundled AI RMF 1.0 catalog: NIST's IDs and structure with summarized outcome text, labeled as such
- Synthetic test catalog and synthetic example system
