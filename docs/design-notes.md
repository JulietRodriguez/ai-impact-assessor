# Design notes

Why the tool works the way it does, in plain words, so each choice can be explained and challenged.

## The AI RMF as the yardstick

The NIST AI RMF 1.0 is the main U.S. reference for managing AI risk. Its Core lists outcomes:
4 functions (GOVERN, MAP, MEASURE, MANAGE), 19 categories and 72 subcategories. It plays the same
role for AI systems that SP 800-53 plays for information systems, but it describes outcomes, not
controls. That's why the tool scores outcomes and then maps the gaps to controls, instead of
pretending the AI RMF is a control catalog.

## The catalog is extracted, not typed

A hand-typed catalog drifts from the source and can't be checked. `scripts/extract_ai_rmf.py`
reads Tables 1–4 straight from NIST's PDF:

1. It splits each page at the table's column line (categories on the left, subcategories on the right).
2. It keeps only text between the table's top and bottom rules. One page ends Table 2 and starts a
   new section, and without this a line of body text ("est.") ended up glued to MAP 5.
3. It drops page furniture ("Continued on next page", "Page 22", section headings).
4. It rejoins words broken across lines.

**Line-break hyphens are decided from the PDF itself.** If NIST writes the hyphenated form elsewhere
("context-specific"), the hyphen stays; if it writes the joined word elsewhere ("documented"), the
hyphen goes. Six words appear nowhere else in AI 100-1 ("du-ties", "de-clines", "context-relevant" and
three more). For those the script uses a short, visible decision list, records each use in the
catalog's `line_break_decisions`, and stops with an error on any new case instead of guessing.

**It checks itself.** It refuses to write a catalog that isn't 6/5/4/4 categories and 19/18/22/13
subcategories. A second PDF engine (pypdf) confirmed all 91 texts. CI downloads the PDF again,
checks its SHA-256 and reruns the extraction, so the committed catalog can always be reproduced from
NIST's file.

The same approach covers NIST AI 600-1. Its suggested-action tables give NIST's own link between
each generative AI risk and the AI RMF subcategories, which is what makes the generative AI section
of the report useful. The extractor checks that it found exactly the 211 actions whose IDs start a
line in the PDF. Where NIST is inconsistent (risk 6 is "Harmful Bias **or** Homogenization" in one
place and "**and**" in another; one tag reads "Environmental" instead of "Environmental Impacts"; one
tag, "Civil Rights violations", isn't one of the 12 risks), the script records the quirk rather than
fixing it quietly.

## Impact rules instead of a points score

An earlier version added up points. Points are hard to explain: why is "external-facing" worth one
point and not two? Rules are easier to defend. Each one is a sentence a reviewer can apply by hand,
and the report shows which rule matched and which facts triggered it.

**Rule H1 follows OMB M-25-21's definition of high-impact AI**: AI whose output is the principal
basis for a decision with a legal, material, binding or significant effect (Appendix, Section 5).
Using the same structure means a federal reviewer recognizes the logic. The tool doesn't make the
federal determination, though. M-25-21 applies to agencies, lists purposes it presumes are
high-impact, and leaves the call to the agency.

**Oversight never lowers the level.** M-25-21 Section 4(a) says a high-impact determination is
possible with or without human oversight. A person in the loop is a control on a risky system, not a
reason the system isn't risky.

*Checked 2026-11-26:* M-25-21 is the current OMB memo on agency AI use; it replaced M-24-10. Since the
September 29, 2026 executive order, some federal projects use "Super Intelligence" (SI) where they
used to say "AI" (NIST's overlay project is one, below), so newer documents may use either term.

## Scoring with evidence

- **"Met" needs evidence.** In an assessment, a claim with no evidence is a finding. So "met" with no
  evidence scores as partial, with a warning. That matches how an assessor treats a control.
- **Unlisted outcomes are missing.** An assessment that skips an outcome hasn't shown it's in place.
  The report says "not assessed" so the reader can tell it apart from "assessed and missing".
- **GOVERN can't be not applicable.** GOVERN covers organization-wide policies, roles, culture and
  third-party oversight, and one system can't opt out of those.
- **Gap risk = gap × impact level.** The same missing outcome matters more on a system that rejects
  job applicants than on one that sorts internal tickets. A small 2×3 table is easy to explain.

## The CI gate

The gate fails on one thing: a High impact system with any missing outcome. Partial outcomes and
lower-impact systems still show up in the report, but they don't block. That keeps the gate
predictable, so teams don't learn to ignore it. `--fail-under` is there for teams that also want a
coverage floor.

## The SP 800-53 mapping

**Why it's mine and labeled that way.** NIST hasn't published an AI RMF to SP 800-53 crosswalk. Its
AI RMF crosswalk page lists mappings to ISO/IEC 42001, 23894 and 42005, AI Verify, the OECD and
others, but not to 800-53 (checked 2026-11-26). NIST's AI control overlay project (below) works the
other way: it starts from 800-53 and AI attack types, not from the AI RMF. So the mapping is my
judgment, and every place it appears says so.

**How I built it.**
- For each subcategory, I asked which 800-53 control a security team would point to as the place
  that outcome lives.
- I prefer program-level (PM) and planning (PL, RA, CA) controls, because most AI RMF outcomes are
  about governance and process, not technical mechanisms. MANAGE 1.1 (decide whether to deploy)
  maps to CA-6 (Authorization); MANAGE 1.2 (prioritize treatment) maps to CA-5 and PM-4 (POA&Ms);
  GOVERN 1.6 (inventory) maps to PM-5 and CM-8.
- **"Partial only"** marks 11 rows where the closest control covers part of the outcome. PM-26
  (Complaint Management) handles feedback, but it isn't full stakeholder engagement.
- **No control** is listed for 5 outcomes with no honest match: team diversity (GOVERN 3.1,
  MAP 1.2), human-subject protections (MEASURE 2.2), fairness and bias (MEASURE 2.11) and
  environmental impact (MEASURE 2.12). Leaving these empty is more useful than stretching AC or SI
  controls to cover them, because it shows where AI risk goes beyond a security control catalog.
- Every control ID is checked against NIST's OSCAL catalog (release 5.2.0, pinned by commit and
  SHA-256), so a typo or a withdrawn control fails CI.

**How it shows up.** In the POA&M, mapped controls are properties (`mapped-sp800-53-control`), not
control targets, because the gap is against an AI RMF outcome, not against the control. In the
poam-generator findings, the first mapped control fills `security_control`. Outcomes with no mapped
control get "AI RMF <subcategory>" instead of a made-up control.

## Generative AI risk flags

NIST AI 600-1 names 12 risks "unique to or exacerbated by" generative AI. The tool flags the ones
that apply using rules on profile facts. For example, data privacy is flagged when a data source has
personal data, and value chain risk when a third-party model is used. For each flagged risk, it lists
the subcategories NIST tags with suggested actions for that risk, and which of those are gaps here.
A flag means "consider this and record how it's managed". The tool doesn't test outputs, so it can't
say a risk is present.

## OSCAL POA&M

POA&Ms are how gaps get tracked, owned and funded, and OSCAL lets them move between GRC tools.
- Every gap gets an observation (what was seen), a risk (the unmet outcome) and a POA&M item.
- UUIDs come from the system ID and the subcategory, and timestamps from the assessment date, so the
  same profile always produces the same file and diffs stay readable.
- OSCAL requires at least one POA&M item, so no POA&M is written when there are no gaps.
- CI validates the samples against NIST's OSCAL 1.1.2 POA&M schema.

## Future work

- **NIST's SP 800-53 control overlays for AI.** The project started as COSAiS (Control Overlays for
  Securing AI Systems) and was renamed **COSIS** (Control Overlays for Super Intelligence Systems) on
  October 20, 2026, after EO 14434. As of 2026-11-26 its only overlay content is a January 2026
  draft annotated outline for predictive AI; the overlays themselves are still drafts. When they're
  final, a profile could name an overlay and the gaps could map to its tailored controls instead of
  my mapping.
- **AI RMF revision.** NIST says AI RMF 1.0 is being revised. The extractor's count check will catch
  structural changes; the mapping and flag rules would need review.
- **Other frameworks.** The same profile could be scored against ISO/IEC 42001 using NIST's
  published AI RMF to 42001 crosswalk.
