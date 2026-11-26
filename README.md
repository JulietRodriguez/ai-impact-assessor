# ai-impact-assessor

[![CI](https://github.com/JulietRodriguez/ai-impact-assessor/actions/workflows/ci.yml/badge.svg)](https://github.com/JulietRodriguez/ai-impact-assessor/actions/workflows/ci.yml)
[![coverage](https://img.shields.io/badge/coverage-%E2%89%A595%25%20(CI%20gate)-brightgreen)](.github/workflows/ci.yml)
[![python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue)](pyproject.toml)
[![license](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

An AI impact assessment against the **NIST AI RMF 1.0** (NIST AI 100-1), connected to the RMF tools
the rest of my portfolio uses. From one YAML profile of an AI system it produces:

- an **impact level** (High / Moderate / Low) from written rules a reviewer can apply by hand
- for generative AI, the **NIST AI 600-1 risks** to consider, linked to the AI RMF outcomes NIST
  suggests actions for
- a score for **every one of the 72 AI RMF subcategories** (met / partial / missing / not
  applicable), with the evidence behind each score
- each gap **mapped to NIST SP 800-53 Rev. 5 controls** (my own mapping, labeled as such)
- a Markdown and JSON **impact assessment report**, **gap findings poam-generator can read**, and an
  **OSCAL 1.1.2 POA&M** validated against NIST's schema
- a **CI gate** that fails when a High impact system has missing outcomes

> **What it isn't.** It doesn't test models for bias, accuracy or anything else; it records what an
> assessor says is in place and the evidence they cite. It doesn't approve or certify AI systems.
> It doesn't make a federal "high-impact AI" determination. It doesn't apply NIST's SP 800-53
> control overlays for AI, which are still drafts (see [Limits](#limits)).

## Why

Organizations already run security assessments through the NIST RMF (SP 800-37) with SP 800-53
controls and POA&Ms. AI systems need the same discipline, but the AI RMF is written as outcomes,
not controls. This tool scores those outcomes, ranks the gaps by how much harm the system could do,
and turns them into the POA&M items and control references a security program already tracks.

## Quick start

```bash
git clone https://github.com/JulietRodriguez/ai-impact-assessor.git
cd ai-impact-assessor
pip install -e .

ai-impact-assessor validate samples/resume-screener/profile.yaml
ai-impact-assessor assess samples/resume-screener/profile.yaml -o out/resume
ai-impact-assessor impact samples/genai-chatbot/profile.yaml
ai-impact-assessor catalog
```

`assess` writes `impact-assessment.md`, `results.json`, `gaps-poam-generator.json` and
`poam.oscal.json` (the POA&M is skipped when there are no gaps, since OSCAL requires at least one item).

### As a CI gate

```bash
ai-impact-assessor assess profile.yaml -o out --fail-on-missing   # exit 1: High impact with missing outcomes
ai-impact-assessor assess profile.yaml -o out --fail-under 80     # exit 1: coverage below 80%
```

Exit codes: `0` success, `1` a gate failed, `2` the profile or catalog is invalid. This repo's own CI
runs both samples through the gate: the chatbot passes, the resume screener fails as expected.

## Samples (synthetic)

| Sample | System | Impact | Coverage | Gaps | Gate |
|---|---|---|---:|---|---|
| [`resume-screener`](samples/resume-screener) | Predictive model that ranks job applications and rejects those below a cutoff | **High** (H1: principal basis for a material decision) | 47.1% | 46 (28 high, 18 moderate) | fails: 28 outcomes missing |
| [`genai-chatbot`](samples/genai-chatbot) | Generative chatbot answering public questions about a fictional benefits program | **Moderate** (M2, M3, M4) | 87.9% | 14 (3 moderate, 11 low) | passes |

Each sample's `output/` folder holds the files `assess` writes; CI checks they match the code. Every
system, organization, person and document in them is invented.

## The profile

One YAML file per AI system, validated against a JSON Schema
([`profile.schema.json`](src/ai_impact_assessor/data/profile.schema.json), or `ai-impact-assessor schema`).
Every error is reported at once, and subcategory IDs that aren't in the AI RMF are rejected.

| Section | What it records |
|---|---|
| `system` | ID, name, owner, purpose, lifecycle stage, predictive or generative, model type, external-facing |
| `data_sources` | Each source and its sensitivity (public, internal, PII, sensitive PII) |
| `affected_people` | Who is affected, and at what scale |
| `decisions` | Decisions made or supported: the AI's role (principal basis, contributing, informational), the effect (legal, material, binding, significant, minor), safety |
| `human_oversight` | Where people review or can override |
| `third_party_models` | Vendor, open-source or foundation-API models |
| `generative` | For generative systems: output types, open-ended or not, trains or fine-tunes, publishes output |
| `assessment` | Date, assessor, and per subcategory: status, evidence, notes, owner, due date |

| Status | Score |
|---|---|
| `met` with evidence | 1.0 |
| `met` with no evidence | 0.5, with a warning: a claim without evidence isn't met |
| `partial` | 0.5 |
| `missing`, or not listed | 0 (unlisted outcomes are reported as "not assessed") |
| `not_applicable` | excluded; needs a reason in `notes`. GOVERN outcomes can't be not applicable |

## Impact level rules

The level is the highest one whose rule matches; the report lists each match and the facts behind it.
Human oversight never lowers the level.

| Rule | Level | Matches when |
|---|---|---|
| H1 | High | The AI's output is the principal basis for a decision with a legal, material, binding or significant effect on people |
| H2 | High | The AI contributes to a decision that affects health or safety |
| M1 | Moderate | The AI contributes to (isn't the principal basis for) a decision with a significant effect |
| M2 | Moderate | A data source is PII or sensitive PII |
| M3 | Moderate | Generative, and external-facing or publishing output without per-item review |
| M4 | Moderate | The public at large is affected |
| L1 | Low | Nothing above matches |

H1 follows the structure of "high-impact AI" in **OMB M-25-21** (April 3, 2025), Appendix Section 5,
which covers AI whose output "serves as a principal basis for decisions or actions" with a "legal,
material, binding, or significant effect" on rights, access to programs and services, health and
safety, critical infrastructure or strategic assets. M-25-21 Section 4(a) also says a determination
is possible with or without human oversight. M-25-21 applies to federal agencies and leaves the
determination to the agency; this tool only says the facts have that shape.

Gap risk combines the gap with the level: on a High system a missing outcome is high risk and a
partial one moderate; on Moderate, moderate and low; on Low, both are low.

## Where the data comes from

| Data | Source | How it got here |
|---|---|---|
| AI RMF 1.0 Core: 4 functions, 19 categories, 72 subcategories | NIST AI 100-1, Tables 1–4 | [`scripts/extract_ai_rmf.py`](scripts/extract_ai_rmf.py) reads the PDF and refuses anything but 6/5/4/4 categories and 19/18/22/13 subcategories. Text is verbatim; the PDF's SHA-256 is recorded |
| Generative AI risks (12) and suggested actions (211, tagged by subcategory and risk) | NIST AI 600-1 | [`scripts/extract_genai_profile.py`](scripts/extract_genai_profile.py), with its own completeness checks |
| SP 800-53 control IDs and titles | NIST's OSCAL catalog, release 5.2.0 | [`scripts/build_sp800_53_titles.py`](scripts/build_sp800_53_titles.py) checks every mapped control exists and isn't withdrawn |
| AI RMF → SP 800-53 mapping | **The author's own** | NIST has not published an AI RMF to SP 800-53 crosswalk (none is listed among NIST's [AI RMF crosswalks](https://airc.nist.gov/airmf-resources/crosswalks/), checked 2026-11-26). Every row has a reason; 11 rows are marked "partial only" and 5 have no close control. See [design notes](docs/design-notes.md#the-sp-800-53-mapping) |

CI downloads both NIST PDFs from nvlpubs.nist.gov, checks their SHA-256 values, reruns the
extractors and fails if the result differs from the committed data. Where the PDFs contradict
themselves (a risk named two ways, tags that don't match a risk's name), the scripts record it
rather than choosing silently.

## Connection to the RMF portfolio

- **[poam-generator](https://github.com/JulietRodriguez/poam-generator):** `gaps-poam-generator.json`
  passes `poam validate` (CI checks this against v0.6.1), so AI gaps enter the same POA&M tracker as
  security findings.
- **OSCAL:** `poam.oscal.json` is a POA&M like the ones [rmf-toolchain](https://github.com/JulietRodriguez/rmf-toolchain)
  validates. AI RMF subcategories are recorded as properties, not as 800-53 control targets, and
  mapped controls are labeled as the author's mapping.

## Limits

- **No model testing.** The tool doesn't measure bias, accuracy, robustness, privacy leakage or any
  model behavior. Scores reflect what the profile says and the evidence it cites.
- **No approval or certification.** A result is not an ATO, a certification, or evidence of AI RMF
  conformity (the AI RMF is voluntary).
- **Not a federal determination.** The impact level is this tool's rules, not a high-impact
  determination under M-25-21 or any other policy.
- **No AI control overlays.** NIST's SP 800-53 control overlays for AI (the COSAiS project, renamed
  **COSIS** on October 20, 2026) have published only a draft annotated outline. They are future work;
  see the [design notes](docs/design-notes.md#future-work).
- **The 800-53 mapping is one practitioner's judgment.** Review it before relying on it.
- **AI RMF 1.0 is being revised.** NIST says a revised version is in progress (checked 2026-11-26).
  When it's published, the extractor and its count check will need updating.
- **Generative risk flags are rules, not findings.** A flagged risk means "consider it and record how
  it's managed."

## Development

```bash
pip install -e ".[dev]"
ruff check . && ruff format --check .
pytest --cov
python tools/make_samples.py --check
```

CI runs Ruff, the tests on Python 3.10–3.14 with a 95% coverage gate, the NIST schema and catalog
checks, the sample gate, poam-generator's validator, the PDF re-extraction, and an authorship check.

Design decisions, in plain words: [docs/design-notes.md](docs/design-notes.md). A workshop built on
the samples: [docs/workshop.md](docs/workshop.md).

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
