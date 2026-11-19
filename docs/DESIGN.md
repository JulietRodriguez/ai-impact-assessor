# Design notes

Why the tool works the way it does, so each choice can be explained and challenged.

## Why the AI RMF Core as the catalog

AI RMF 1.0 is the U.S. reference framework for AI risk. Its Core is a short, stable list of outcomes:
4 functions, 19 categories, 72 subcategories. It fills the same role for AI systems that SP 800-53
fills for information systems. Scoring against outcomes, not a vendor checklist, keeps the tool
framework-neutral. A later version can map the same profile to ISO/IEC 42001 or the EU AI Act.

## Why the catalog is extracted by script, not typed in

A hand-typed catalog drifts from the source and can't be checked. The extractor records the PDF's
SHA-256 and refuses to write anything that doesn't match the published counts, so a parsing error
fails loudly instead of quietly dropping an outcome. Tests build a PDF with the same two-column table
layout and check that the extracted text matches exactly.

## Why the bundled catalog uses summaries

The exact wording has to come from the PDF, and the PDF wasn't available when v0.1.0 was built. Typing
NIST's wording from memory or a web page and calling it official would break the rule above. So the
bundled catalog keeps NIST's IDs and structure, which are checked against the published counts, and uses
a short summary of each outcome, marked `text_type: summary` and noted in every report. Running the
extractor on the PDF swaps in the exact text without changing anything else.

## Why "implemented without evidence" is scored as partial

In an assessment, a control with no evidence is a finding, not a pass. Scoring it at 0.5 with a warning
keeps self-assessments honest and matches how an assessor would treat it.

## Why GOVERN can't be not applicable

GOVERN outcomes are organization-wide: policies, roles, culture, third-party oversight. A single system
can't opt out of them. Marking one not applicable is treated as "not assessed" with a warning.

## Why the impact tier is a points rubric

Prioritizing needs some measure of how much harm a system could do. Laws and policies define
high-impact or rights-impacting AI in different ways, and the tool shouldn't pretend to make those
legal determinations. A published points rubric is transparent: the report lists every point, so a
reviewer can see exactly why a system is High and argue with a factor. The one override (determinative
decisions affecting rights or safety are always High) exists so a system can't score its way out of
the most serious case.

## Why gap risk combines gap and tier

The same missing outcome matters more on a system that decides benefits than on an internal search
tool. A two-by-three matrix is simple enough to explain in one slide and sorts remediation work in a
sensible order.

## Why OSCAL POA&M, and why subcategories are properties

POA&Ms are how gaps get tracked and funded, and OSCAL lets them flow into existing GRC tools. AI RMF
subcategories aren't SP 800-53 controls, so pointing a finding at a control statement would be wrong.
They're recorded as properties in this tool's namespace. Item UUIDs are UUIDv5 values derived from the
system and subcategory, so the same gap keeps the same UUID across runs and POA&M diffs stay readable.
OSCAL requires at least one poam-item, so no POA&M is written when there are no gaps.
