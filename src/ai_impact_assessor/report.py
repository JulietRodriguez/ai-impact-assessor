"""The AI impact assessment report: Markdown for people, JSON for tools."""

from __future__ import annotations

import json

from . import __version__
from .assess import Assessment
from .genai import genai_profile
from .impact import M25_21, RULES
from .mapping import control_titles, display, mapping_source

LIMITS = [
    "It does not test models. It doesn't measure bias, accuracy, robustness or any other property of a model's "
    "output; it records what the assessor says is in place and the evidence they cite.",
    "It does not approve, certify or authorize an AI system, and a result doesn't show conformity with the AI RMF, "
    "which is voluntary guidance.",
    "The impact level is this tool's own rules. It is not a determination of high-impact AI under OMB M-25-21 or "
    "any other law or policy; that determination belongs to the responsible agency or organization.",
    "It does not apply NIST's SP 800-53 control overlays for AI. That NIST project (renamed COSIS in October 2026) "
    "has published only a draft outline; see docs/design-notes.md.",
    "The SP 800-53 mapping is the author's own judgment, not a NIST crosswalk.",
]


def _md_escape(text: str) -> str:
    return (text or "").replace("|", "\\|").replace("\n", " ")


def _row(*cells: object) -> str:
    """One Markdown table row; cells are escaped."""
    return "| " + " | ".join(_md_escape(str(c)) for c in cells) + " |"


def _yes(flag: bool) -> str:
    return "yes" if flag else "no"


def _controls(controls: tuple[str, ...]) -> str:
    return ", ".join(display(c) for c in controls) if controls else "none close"


def to_markdown(a: Assessment) -> str:
    p = a.profile
    src = a.catalog.source or {}
    gp = genai_profile()["source"]
    counts = a.gap_counts()
    w: list[str] = []
    add = w.append

    add(f"# AI impact assessment: {p.name} ({p.system_id})")
    add("")
    add(
        f"Assessed {p.assessed_on} by {p.assessor} against the NIST AI RMF 1.0 Core "
        f"({src.get('identifier', 'NIST AI 100-1')}), with ai-impact-assessor {__version__}."
    )
    add("")
    add(
        "> **What this is.** A structured record of how this AI system's risk management practices line up with the "
        "AI RMF 1.0 outcomes, based on the statuses and evidence in the profile. **What it isn't:** a model test, an "
        "approval or certification, or a federal high-impact determination. See [Limits](#limits)."
    )
    add("")
    add("## Summary")
    add("")
    add("| | |")
    add("|---|---|")
    add(f"| Impact level | **{a.impact.level}** (rules: {', '.join(sorted({m.rule for m in a.impact.matches}))}) |")
    add(f"| Coverage | {a.overall}% of applicable outcomes (met = 1, partial = 0.5) |")
    add(f"| Gaps | {len(a.gaps)}: {counts['high']} high, {counts['moderate']} moderate, {counts['low']} low risk |")
    if p.is_generative:
        add(f"| Generative AI risks to consider | {len(a.genai_risks)} of 12 (NIST AI 600-1) |")
    gate = (
        f"FAIL: {len(a.gate_failures)} outcomes missing on a High impact system"
        if a.gate_failures
        else "pass (no missing outcomes on a High impact system)"
    )
    add(f"| CI gate | {gate} |")
    add(f"| Warnings | {len(a.warnings)} |")
    add("")

    add("## System")
    add("")
    add("| | |")
    add("|---|---|")
    for label, value in (
        ("Purpose", p.purpose),
        ("Owner", p.owner),
        ("Lifecycle stage", p.lifecycle_stage),
        ("AI type", p.ai_type),
        ("Model type", p.model_type),
        ("External-facing", "yes" if p.external_facing else "no"),
    ):
        add(f"| {label} | {_md_escape(value)} |")
    add("")
    add("**Data sources**")
    add("")
    add("| Source | Sensitivity | Description |")
    add("|---|---|---|")
    for d in p.data_sources:
        add(f"| {_md_escape(d.name)} | {d.sensitivity} | {_md_escape(d.description)} |")
    add("")
    add("**People affected**")
    add("")
    if p.affected_people:
        add("| Group | Scale | Description |")
        add("|---|---|---|")
        for g in p.affected_people:
            add(f"| {_md_escape(g.group)} | {g.scale} | {_md_escape(g.description)} |")
    else:
        add("None listed.")
    add("")
    add("**Decisions made or supported**")
    add("")
    if p.decisions:
        add("| Decision | AI's role | Effect | Affects safety |")
        add("|---|---|---|---|")
        for d in p.decisions:
            add(_row(d.description, d.ai_role.replace("_", " "), d.effect, _yes(d.affects_safety)))
    else:
        add("None: the system informs no decisions about people.")
    add("")
    add("**Human oversight**")
    add("")
    if p.human_oversight:
        add("| Oversight point | Type | Can override |")
        add("|---|---|---|")
        for h in p.human_oversight:
            add(f"| {_md_escape(h.point)} | {h.type.replace('_', ' ')} | {'yes' if h.can_override else 'no'} |")
    else:
        add("None recorded.")
    add("")
    add("**Third-party models**")
    add("")
    if p.third_party_models:
        add("| Model | Provider | Kind | Version |")
        add("|---|---|---|---|")
        for m in p.third_party_models:
            add(_row(m.name, m.provider, m.kind.replace("_", " "), m.version or "-"))
    else:
        add("None.")
    add("")

    add("## Impact level")
    add("")
    add(f"**{a.impact.level}.** The level is the highest one whose rule matched. Human oversight never lowers it.")
    add("")
    add("| Rule | Level | Rule text | Matched because |")
    add("|---|---|---|---|")
    for m in a.impact.matches:
        add(f"| {m.rule} | {m.level} | {_md_escape(m.text)} | {_md_escape(m.because)} |")
    add("")
    add(
        f'Federal context: rule H1 follows the structure of "high-impact AI" in {M25_21["citation"]}, '
        f"{M25_21['definition_section']}; the memo also says a determination is possible with or without human "
        "oversight (Section 4(a)). "
        + (
            "These facts have that shape, so if this were a federal agency's system it would need the agency's "
            "high-impact review. "
            if a.impact.m25_21_shape
            else ""
        )
        + "This tool doesn't make the determination."
    )
    add("")
    add("<details><summary>All impact rules</summary>")
    add("")
    for rid, (level, text) in RULES.items():
        add(f"- **{rid}** ({level}): {text}")
    add("")
    add("</details>")
    add("")

    if p.is_generative:
        add("## Generative AI risks (NIST AI 600-1)")
        add("")
        add(
            "Risks to consider for this system under this tool's flagging rules, with the AI RMF subcategories NIST "
            'AI 600-1 tags with suggested actions for each risk. Flagged means "consider and record how it is '
            'managed", not "found present": this tool doesn\'t test outputs.'
        )
        add("")
        add("| Risk | Why flagged | NIST-tagged subcategories that are gaps here |")
        add("|---|---|---|")
        gap_ids = a.gap_ids()
        for r in a.genai_risks:
            open_ = [s for s in r.subcategories if s in gap_ids]
            cell = (
                f"{len(open_)} of {len(r.subcategories)}: " + ", ".join(open_)
                if open_
                else f"none of {len(r.subcategories)}"
            )
            add(f"| {r.id} {_md_escape(r.name)} (§{r.section}) | {_md_escape(r.because)} | {cell} |")
        not_flagged = [x for x in genai_profile()["risks"] if x["id"] not in {r.id for r in a.genai_risks}]
        if not_flagged:
            add("")
            add("Not flagged: " + "; ".join(f"{x['id']} {x['name']}" for x in not_flagged) + ".")
        add("")

    add("## Coverage by function")
    add("")
    add("| Function | Coverage | Met | Partial | Missing | Not applicable |")
    add("|---|---:|---:|---:|---:|---:|")
    for f in a.functions:
        add(f"| {f.function} | {f.percent}% | {f.met} | {f.partial} | {f.missing} | {f.not_applicable} |")
    add(
        f"| **All** | **{a.overall}%** | {sum(f.met for f in a.functions)} | {sum(f.partial for f in a.functions)} | "
        f"{sum(f.missing for f in a.functions)} | {sum(f.not_applicable for f in a.functions)} |"
    )
    add("")

    add("## Gaps")
    add("")
    if a.gaps:
        add(
            "Sorted by risk, then function. SP 800-53 controls are the author's mapping "
            "(see [below](#about-the-sp-800-53-mapping))."
        )
        add("")
        add(
            _row(
                "Risk",
                "Subcategory",
                "Status",
                "AI RMF outcome (NIST AI 100-1)",
                "What's missing",
                "SP 800-53",
                "Owner",
                "Due",
            )
        )
        add("|---|---|---|---|---|---|---|---|")
        for g in a.gaps:
            s = g.score
            status = "not assessed" if s.not_assessed else s.status
            r = s.recorded
            owner = (r.owner if r else "") or "-"
            due = (r.due if r else "") or "-"
            add(
                _row(
                    g.risk,
                    g.subcategory.id,
                    status,
                    g.subcategory.text,
                    s.basis,
                    _controls(g.mapping.controls),
                    owner,
                    due,
                )
            )
    else:
        add("None.")
    add("")

    met = [s for s in a.scores if s.status == "met"]
    add("## Met")
    add("")
    if met:
        add("| Subcategory | Evidence |")
        add("|---|---|")
        for s in met:
            add(f"| {s.subcategory.id} | {_md_escape('; '.join(s.recorded.evidence) if s.recorded else '')} |")
    else:
        add("None.")
    add("")
    na = [s for s in a.scores if s.status == "not_applicable"]
    add("## Not applicable")
    add("")
    if na:
        add("| Subcategory | Reason |")
        add("|---|---|")
        for s in na:
            add(f"| {s.subcategory.id} | {_md_escape(s.basis)} |")
    else:
        add("None.")
    add("")
    add("## Warnings")
    add("")
    add("\n".join(f"- {x}" for x in a.warnings) if a.warnings else "None.")
    add("")

    ms = mapping_source()
    add("## About the SP 800-53 mapping")
    add("")
    add(
        f"The gap-to-control mapping is **{ms['author']}'s own**, not NIST's. {ms['basis']} "
        f"Control IDs and titles are checked against {ms['sp800_53']}. {ms['relationship']}"
    )
    add("")

    add("## Sources")
    add("")
    add(
        f"- {src.get('title')} ({src.get('identifier')}), {src.get('tables')}, text extracted from the PDF "
        f"(SHA-256 `{src.get('sha256')}`). {src.get('url')}"
    )
    add(
        f"- {gp['title']} ({gp['identifier']}, {gp['date']}), risks and suggested-action tags extracted from the PDF "
        f"(SHA-256 `{gp['sha256']}`). {gp['url']}"
    )
    add(f"- {M25_21['citation']}. {M25_21['url']}")
    add("")

    add("## Limits")
    add("")
    add("\n".join(f"- {x}" for x in LIMITS))
    add("")
    return "\n".join(w)


def to_dict(a: Assessment) -> dict:
    p = a.profile
    titles = control_titles()
    return {
        "tool": {"name": "ai-impact-assessor", "version": __version__},
        "catalog": a.catalog.source,
        "system": {
            "id": p.system_id,
            "name": p.name,
            "owner": p.owner,
            "purpose": p.purpose,
            "lifecycle_stage": p.lifecycle_stage,
            "ai_type": p.ai_type,
            "model_type": p.model_type,
            "external_facing": p.external_facing,
        },
        "assessed_on": p.assessed_on,
        "assessor": p.assessor,
        "impact": {
            "level": a.impact.level,
            "rules_matched": [m.__dict__ for m in a.impact.matches],
            "m25_21_definition_shape": a.impact.m25_21_shape,
            "note": "This tool's rules; not a federal high-impact determination.",
        },
        "genai_risks": [r.__dict__ for r in a.genai_risks],
        "coverage": {
            "overall_percent": a.overall,
            "functions": [{**f.__dict__, "percent": f.percent} for f in a.functions],
        },
        "subcategories": [
            {
                "id": s.subcategory.id,
                "function": s.subcategory.function,
                "status": s.status,
                "not_assessed": s.not_assessed,
                "points": s.points,
                "basis": s.basis,
                "evidence": list(s.recorded.evidence) if s.recorded else [],
            }
            for s in a.scores
        ],
        "gaps": [
            {
                "subcategory": g.subcategory.id,
                "outcome": g.subcategory.text,
                "kind": g.kind,
                "not_assessed": g.score.not_assessed,
                "risk": g.risk,
                "basis": g.score.basis,
                "owner": g.score.recorded.owner if g.score.recorded else "",
                "due": g.score.recorded.due if g.score.recorded else "",
                "sp800_53": [{"id": display(c), "title": titles[c]} for c in g.mapping.controls],
                "sp800_53_rationale": g.mapping.rationale,
            }
            for g in a.gaps
        ],
        "gap_counts": a.gap_counts(),
        "gate": {
            "rule": "fail when the impact level is High and any outcome is missing",
            "failures": [g.subcategory.id for g in a.gate_failures],
        },
        "warnings": a.warnings,
        "sp800_53_mapping": mapping_source(),
        "limits": LIMITS,
    }


def to_json(a: Assessment) -> str:
    return json.dumps(to_dict(a), indent=2, ensure_ascii=False) + "\n"
