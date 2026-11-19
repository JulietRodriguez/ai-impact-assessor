"""Score a profile against the AI RMF 1.0 Core and list the gaps.

Scoring per subcategory:
    implemented with evidence   1.0
    implemented, no evidence    0.5  (treated as partial: a claim without evidence)
    partial                     0.5
    planned / not_implemented   0.0
    not assessed (missing)      0.0
    not_applicable              excluded, but must give a reason in notes

Gap risk level combines the gap with the system's impact tier:

                 missing    partial
    High tier    high       moderate
    Moderate     moderate   low
    Low          low        low

GOVERN outcomes are organization-wide; a GOVERN subcategory can't be marked
not_applicable, so it is counted as not assessed with a warning.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .catalog import FUNCTIONS, Catalog, Subcategory
from .impact import ImpactResult, assess_impact
from .profile import Practice, Profile

_RISK = {
    "High": {"missing": "high", "partial": "moderate"},
    "Moderate": {"missing": "moderate", "partial": "low"},
    "Low": {"missing": "low", "partial": "low"},
}
RISK_ORDER = {"high": 0, "moderate": 1, "low": 2}


@dataclass
class Gap:
    subcategory: Subcategory
    status: str  # effective status: partial, planned, not_implemented, not_assessed
    kind: str  # "missing" or "partial"
    risk: str  # high, moderate, low
    reason: str
    practice: Practice | None = None


@dataclass
class FunctionScore:
    function: str
    applicable: int
    points: float
    implemented: int

    @property
    def percent(self) -> float:
        return round(100 * self.points / self.applicable, 1) if self.applicable else 100.0


@dataclass
class Assessment:
    profile: Profile
    catalog: Catalog
    impact: ImpactResult
    scores: list[FunctionScore] = field(default_factory=list)
    gaps: list[Gap] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    not_applicable: list[Practice] = field(default_factory=list)

    @property
    def overall(self) -> float:
        applicable = sum(s.applicable for s in self.scores)
        points = sum(s.points for s in self.scores)
        return round(100 * points / applicable, 1) if applicable else 100.0

    def gap_counts(self) -> dict[str, int]:
        counts = {"high": 0, "moderate": 0, "low": 0}
        for g in self.gaps:
            counts[g.risk] += 1
        return counts


def _evaluate(sub: Subcategory, practice: Practice | None, warnings: list[str]) -> tuple[float, str, str]:
    """Return (points, effective_status, reason) for one subcategory."""
    if practice is None:
        return 0.0, "not_assessed", "Not assessed: no status recorded for this outcome."
    status = practice.status
    if status == "not_applicable" and sub.function == "GOVERN":
        warnings.append(f"{sub.id}: GOVERN outcomes apply organization-wide and can't be not_applicable.")
        return 0.0, "not_assessed", "Marked not_applicable, but GOVERN outcomes apply to every AI system."
    if status == "implemented":
        if practice.evidence:
            return 1.0, "implemented", ""
        warnings.append(f"{sub.id}: marked implemented with no evidence cited; scored as partial.")
        return 0.5, "partial", "Marked implemented, but no evidence is cited."
    if status == "partial":
        return 0.5, "partial", practice.notes or "Partially implemented."
    if status == "planned":
        return 0.0, "planned", practice.notes or "Planned, not yet implemented."
    return 0.0, "not_implemented", practice.notes or "Not implemented."


def assess(profile: Profile, catalog: Catalog) -> Assessment:
    impact = assess_impact(profile.factors)
    result = Assessment(profile=profile, catalog=catalog, impact=impact)

    for fid in FUNCTIONS:
        subs = catalog.by_function(fid)
        if not subs:
            continue
        applicable, points, implemented = 0, 0.0, 0
        for sub in subs:
            practice = profile.practices.get(sub.id)
            if practice and practice.status == "not_applicable" and fid != "GOVERN":
                if not practice.notes:
                    result.warnings.append(f"{sub.id}: not_applicable with no justification in notes.")
                result.not_applicable.append(practice)
                continue
            applicable += 1
            pts, status, reason = _evaluate(sub, practice, result.warnings)
            points += pts
            if pts == 1.0:
                implemented += 1
                continue
            kind = "partial" if status == "partial" else "missing"
            result.gaps.append(
                Gap(
                    subcategory=sub,
                    status=status,
                    kind=kind,
                    risk=_RISK[impact.tier][kind],
                    reason=reason,
                    practice=practice,
                )
            )
        result.scores.append(FunctionScore(fid, applicable, points, implemented))

    result.gaps.sort(key=lambda g: (RISK_ORDER[g.risk], FUNCTIONS.index(g.subcategory.function), _id_key(g)))
    return result


def _id_key(gap: Gap) -> tuple[int, int]:
    num = gap.subcategory.id.split(" ")[1]
    cat, sub = num.split(".")
    return int(cat), int(sub)
