"""Markdown AI impact assessment and machine-readable JSON results."""

from __future__ import annotations

import json
from datetime import date

from . import __version__
from .assess import Assessment

DISCLAIMER = (
    "This assessment is a working aid. It does not certify conformity with the NIST AI RMF, "
    "which is voluntary guidance, and it does not decide whether the system is high-impact or "
    "rights-impacting under any law or policy. The impact tier comes from this tool's own "
    "published rubric. Results are only as accurate as the statuses and evidence in the profile."
)

SUMMARY_NOTE = (
    "Outcome text in this report is a short summary of each AI RMF subcategory, not NIST's wording. "
    "See NIST AI 100-1, Tables 1-4, for the official text."
)

_LABELS = {
    "decision_role": "Role in decisions about people",
    "affects_rights_or_safety": "Affects rights or safety",
    "human_oversight": "Human oversight",
    "data_sensitivity": "Data sensitivity",
    "population_scale": "Population affected",
    "generative": "Generative AI",
    "external_facing": "External-facing",
}


def _md_escape(text: str) -> str:
    return text.replace("|", "\\|")


def to_markdown(a: Assessment, today: date | None = None) -> str:
    p = a.profile
    today = today or date.today()
    counts = a.gap_counts()
    src = a.catalog.source or {}
    lines = [
        f"# AI Impact Assessment: {p.name}",
        "",
        f"- **System ID:** {p.system_id}",
        f"- **Owner:** {p.owner or 'Not recorded'}",
        f"- **Lifecycle stage:** {p.lifecycle_stage}",
        f"- **Model source:** {p.model_source}" + (f" ({p.vendor})" if p.vendor else ""),
        f"- **Assessed against:** {src.get('identifier', 'AI RMF catalog')} {src.get('version', '')}".rstrip(),
        f"- **Date:** {today.isoformat()}",
        f"- **Tool:** ai-impact-assessor {__version__}",
        "",
    ]
    if p.description:
        lines += [p.description, ""]

    lines += [
        "## Summary",
        "",
        f"- **Impact tier:** {a.impact.tier} ({a.impact.points} points)",
        f"- **AI RMF coverage:** {a.overall}%",
        f"- **Gaps:** {len(a.gaps)} ({counts['high']} high, {counts['moderate']} moderate, {counts['low']} low)",
        f"- **Not applicable:** {len(a.not_applicable)}",
        "",
        "## Impact tier",
        "",
        "| Factor | Value | Points |",
        "|---|---|---|",
    ]
    for name, value, pts in a.impact.factors:
        lines.append(f"| {_LABELS[name]} | {value} | {pts} |")
    lines += ["", f"**Total: {a.impact.points} → {a.impact.tier}** (7+ High, 4–6 Moderate, 0–3 Low)", ""]
    if a.impact.override:
        lines += [f"> {a.impact.override}", ""]

    lines += [
        "## Coverage by function",
        "",
        "| Function | Applicable | Implemented | Coverage |",
        "|---|---|---|---|",
    ]
    for s in a.scores:
        lines.append(f"| {s.function} | {s.applicable} | {s.implemented} | {s.percent}% |")
    lines.append("")

    lines += ["## Gaps", ""]
    if not a.gaps:
        lines += ["No gaps: every applicable outcome is implemented with evidence.", ""]
    else:
        lines += ["| Risk | Subcategory | Status | Outcome | Finding |", "|---|---|---|---|---|"]
        for g in a.gaps:
            lines.append(
                f"| {g.risk} | {g.subcategory.id} | {g.status} | {_md_escape(g.subcategory.text)} "
                f"| {_md_escape(g.reason)} |"
            )
        lines.append("")

    if a.not_applicable:
        lines += ["## Not applicable", "", "| Subcategory | Justification |", "|---|---|"]
        for pr in a.not_applicable:
            lines.append(f"| {pr.id} | {_md_escape(pr.notes) or '**None given**'} |")
        lines.append("")

    if a.warnings:
        lines += ["## Warnings", ""] + [f"- {w}" for w in a.warnings] + [""]

    lines += ["## About this assessment", "", DISCLAIMER, ""]
    if src.get("text_type") == "summary":
        lines += [SUMMARY_NOTE, ""]
    return "\n".join(lines)


def to_dict(a: Assessment) -> dict:
    p = a.profile
    return {
        "tool": {"name": "ai-impact-assessor", "version": __version__},
        "catalog": a.catalog.source,
        "system": {
            "id": p.system_id,
            "name": p.name,
            "owner": p.owner,
            "lifecycle_stage": p.lifecycle_stage,
            "model_source": p.model_source,
            "vendor": p.vendor,
        },
        "impact": {
            "tier": a.impact.tier,
            "points": a.impact.points,
            "override": a.impact.override,
            "factors": [{"factor": n, "value": v, "points": pts} for n, v, pts in a.impact.factors],
        },
        "coverage": {
            "overall_percent": a.overall,
            "functions": [
                {
                    "function": s.function,
                    "applicable": s.applicable,
                    "implemented": s.implemented,
                    "percent": s.percent,
                }
                for s in a.scores
            ],
        },
        "gaps": [
            {
                "subcategory": g.subcategory.id,
                "function": g.subcategory.function,
                "status": g.status,
                "risk": g.risk,
                "reason": g.reason,
            }
            for g in a.gaps
        ],
        "gap_counts": a.gap_counts(),
        "not_applicable": [{"subcategory": pr.id, "justification": pr.notes} for pr in a.not_applicable],
        "warnings": a.warnings,
    }


def to_json(a: Assessment) -> str:
    return json.dumps(to_dict(a), indent=2) + "\n"
