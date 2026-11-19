"""Impact tier: how much harm the AI system could do if its risks are not managed.

This is the tool's own transparent rubric, not a regulatory definition. It does not
decide whether a system is "high-impact" or "rights-impacting" under any law, policy
or OMB memo; it ranks systems so gaps on the riskiest ones get worked first.
Every point awarded is listed in the report so a reviewer can disagree with it.

Points:
    decision_role            determinative 3, assistive 1, none 0
    affects_rights_or_safety true 3
    human_oversight          none 2, on_the_loop 1, in_the_loop 0
    data_sensitivity         sensitive_pii 2, pii 1, internal/public 0
    population_scale         public 2, organization 1, team/individual 0
    generative               true 1
    external_facing          true 1

Tier: 7+ High, 4-6 Moderate, 0-3 Low. A system that makes determinative decisions
affecting rights or safety is always High, whatever its other points.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .profile import ImpactFactors

HIGH_THRESHOLD = 7
MODERATE_THRESHOLD = 4

_POINTS = {
    "decision_role": {"determinative": 3, "assistive": 1, "none": 0},
    "human_oversight": {"none": 2, "on_the_loop": 1, "in_the_loop": 0},
    "data_sensitivity": {"sensitive_pii": 2, "pii": 1, "internal": 0, "public": 0},
    "population_scale": {"public": 2, "organization": 1, "team": 0, "individual": 0},
}
_FLAG_POINTS = {"affects_rights_or_safety": 3, "generative": 1, "external_facing": 1}


@dataclass
class ImpactResult:
    tier: str
    points: int
    factors: list[tuple[str, str, int]] = field(default_factory=list)  # (factor, value, points)
    override: str = ""


def assess_impact(f: ImpactFactors) -> ImpactResult:
    rows: list[tuple[str, str, int]] = []
    for name, table in _POINTS.items():
        value = getattr(f, name)
        rows.append((name, value, table[value]))
    for name, pts in _FLAG_POINTS.items():
        value = getattr(f, name)
        rows.append((name, "true" if value else "false", pts if value else 0))

    total = sum(r[2] for r in rows)
    if total >= HIGH_THRESHOLD:
        tier = "High"
    elif total >= MODERATE_THRESHOLD:
        tier = "Moderate"
    else:
        tier = "Low"

    override = ""
    if f.decision_role == "determinative" and f.affects_rights_or_safety and tier != "High":
        tier = "High"
        override = "Determinative decisions that affect rights or safety are always High."
    return ImpactResult(tier=tier, points=total, factors=rows, override=override)
