# AI Impact Assessor

Assess an AI system against the **NIST AI RMF 1.0 Core** (NIST AI 100-1) and get:

- an **impact tier** (Low / Moderate / High) from a transparent, point-based rubric
- **coverage by function**: GOVERN, MAP, MEASURE, MANAGE
- a prioritized **gap list**: each gap's risk level combines what's missing with the system's impact tier
- a Markdown **AI impact assessment** you can hand to a governance board
- an **OSCAL 1.1.2 POA&M** (JSON) for the gaps, validated against NIST's official schema in CI

Where it fits: AI governance and risk work, the kind covered by AI risk assessment, AI impact assessment and
AI third-party risk. It complements my RMF toolchain repos, which cover NIST SP 800-37 for information systems.

> **Status: v0.1.0, catalog pending.** The AI RMF catalog is built by a script from the NIST AI 100-1 PDF
> (see [Build the catalog](#build-the-catalog)). Until it is generated, the tool runs on a synthetic
> catalog in `tests/fixtures/` with the same IDs and counts as the AI RMF Core and placeholder text.

## Install

```bash
git clone https://github.com/JulietRodriguez/ai-impact-assessor.git
cd ai-impact-assessor
pip install -e ".[dev]"
```

## Usage

```bash
# Full assessment: impact-assessment.md, results.json, poam.json
ai-impact-assessor assess examples/benefits-assistant.yaml -o assessment/

# Until the real catalog is built, point at the synthetic one
ai-impact-assessor assess examples/benefits-assistant.yaml -o assessment/ \
  --catalog tests/fixtures/synthetic_catalog.json

# Impact tier only, with the points behind it
ai-impact-assessor tier examples/benefits-assistant.yaml

# Show the loaded catalog and its counts
ai-impact-assessor catalog

# CI gate: fail the build below 80% coverage or on any high-risk gap
ai-impact-assessor assess profile.yaml --fail-under 80 --fail-on-high
```

Example output (synthetic system, synthetic catalog):

```
Benefits Eligibility Assistant (BEA-DEMO)
  Impact tier:  High (9 points)
  GOVERN         57.9%  (8/19 implemented)
  MAP            61.1%  (8/18 implemented)
  MEASURE        37.5%  (4/20 implemented)
  MANAGE         42.3%  (3/13 implemented)
  Overall:      50.0%
  Gaps:         47 (23 high, 24 moderate, 0 low)
  Warnings:     2 (see impact-assessment.md)
```

## The profile

One YAML file per AI system: what it is, the factors that drive its impact, and a status for each AI RMF
subcategory. See [`examples/benefits-assistant.yaml`](examples/benefits-assistant.yaml) (all synthetic).

| Status | Score | Notes |
|---|---|---|
| `implemented` + evidence | 1.0 | |
| `implemented`, no evidence | 0.5 | Counted as partial, with a warning. A claim without evidence isn't implemented. |
| `partial` | 0.5 | |
| `planned`, `not_implemented` | 0 | |
| not listed | 0 | Reported as "not assessed" |
| `not_applicable` | excluded | Needs a justification in `notes`. GOVERN outcomes can't be not applicable. |

## Impact tier rubric

| Factor | Points |
|---|---|
| Role in decisions about people | determinative 3, assistive 1, none 0 |
| Affects rights or safety | 3 |
| Human oversight | none 2, on the loop 1, in the loop 0 |
| Data sensitivity | sensitive PII 2, PII 1 |
| Population affected | public 2, organization 1 |
| Generative AI | 1 |
| External-facing | 1 |

7+ is High, 4–6 Moderate, 0–3 Low. Determinative decisions that affect rights or safety are always High.

Gap risk = gap × tier:

| | Missing | Partial |
|---|---|---|
| High tier | high | moderate |
| Moderate tier | moderate | low |
| Low tier | low | low |

## Build the catalog

```bash
pip install -e ".[extract]"
# Download NIST AI 100-1 from https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf
python scripts/extract_ai_rmf.py NIST.AI.100-1.pdf
```

The script reads the two-column layout of Tables 1–4, records the PDF's SHA-256, and refuses to write a
catalog unless it matches the published structure: 6 / 5 / 4 / 4 categories and 19 / 18 / 22 / 13
subcategories (19 categories and 72 subcategories in total). NIST AI 100-1 is a U.S. Government work,
so the extracted catalog is committed.

## What this tool is not

- It does **not** certify conformity with the AI RMF, which is voluntary guidance.
- The impact tier is this tool's own rubric. It does **not** decide whether a system is high-impact or
  rights-impacting under any law, policy or OMB memo.
- AI RMF subcategories are not SP 800-53 controls. The POA&M records them as properties, not control targets.
- Results are only as good as the statuses and evidence in the profile.

## Development

```bash
ruff check .
pytest --cov
```

CI runs Ruff and the tests on Python 3.10–3.13, downloads NIST's OSCAL 1.1.2 POA&M JSON Schema (pinned by
SHA-256), and validates the CLI's POA&M output against it. The extractor is tested against a generated PDF
laid out like Tables 1–4. All test data is synthetic.

Design decisions: [`docs/DESIGN.md`](docs/DESIGN.md).
