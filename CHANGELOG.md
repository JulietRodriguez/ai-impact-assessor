# Changelog

## 0.2.0 (unreleased)

### Changed

- **The bundled AI RMF 1.0 catalog is now NIST's exact text**, extracted from NIST AI 100-1 (SHA-256
  recorded) instead of summaries. The extractor now reads only the ruled table area, drops page
  furniture, and decides line-break hyphens from the PDF's own words, recording the six it can't
  settle that way.
- **New profile format (schema_version 2)**, validated against a JSON Schema: purpose, data sources,
  affected people, decisions made or supported, human oversight points, third-party models, and a
  generative section for generative systems.
- **Statuses are met / partial / missing / not_applicable**, each with the evidence behind it.
- **Impact level from written rules** (H1, H2, M1–M4, L1) instead of a points score. H1 follows the
  structure of OMB M-25-21's high-impact AI definition; the tool doesn't make that determination.
- **CI gate:** `--fail-on-missing` fails on missing outcomes in High impact systems (replaces
  `--fail-on-high`). Invalid input now exits 2.
- Commands: `assess`, `validate`, `impact` (was `tier`), `catalog`, `schema`.

### Added

- NIST AI 600-1 generative AI risks: 12 risks and 211 suggested actions extracted from the PDF, with
  rules that flag which risks a system should consider.
- AI RMF → NIST SP 800-53 Rev. 5 mapping for all 72 subcategories, labeled as the author's own (NIST
  has published no such crosswalk), with control titles checked against NIST's OSCAL catalog.
- Gap findings in poam-generator's input format (`gaps-poam-generator.json`).
- Mapped 800-53 controls as properties in the OSCAL POA&M; POA&M output is now deterministic.
- Two synthetic samples: a High impact resume screener and a Moderate impact generative chatbot.
- CI: Python 3.10–3.14, 95% coverage gate, PDF re-extraction check, poam-generator validation,
  sample gate, authorship check.
- Apache-2.0 license.

## 0.1.0 (not released)

First version: points-based impact tier, scoring against a summarized AI RMF catalog, Markdown,
JSON and OSCAL POA&M output.
