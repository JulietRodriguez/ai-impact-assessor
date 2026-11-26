"""Score every AI RMF 1.0 subcategory and list the gaps.

Per subcategory, from the profile's assessment:

    met, with evidence        1.0   met
    met, no evidence          0.5   partial  (a claim without evidence isn't met; warning)
    partial                   0.5   partial
    missing                   0.0   missing
    not listed in the profile 0.0   missing  (reported as "not assessed")
    not_applicable            excluded from the score; needs a reason in notes (warning if not)

GOVERN outcomes are organization-wide, so a GOVERN subcategory can't be not_applicable: it is
scored as missing (not assessed) with a warning.

Each gap's risk combines the gap with the system's impact level:

                  missing    partial
    High          high       moderate
    Moderate      moderate   low
    Low           low        low
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .catalog import FUNCTIONS, Catalog, Subcategory
from .genai import FlaggedRisk, flag_risks
from .impact import ImpactResult, assess_impact
from .mapping import Mapping, for_subcategory
from .profile import Profile, SubcategoryResult

_RISK = {
    "High": {"missing": "high", "partial": "moderate"},
    "Moderate": {"missing": "moderate", "partial": "low"},
    "Low": {"missing": "low", "partial": "low"},
}
RISK_ORDER = {"high": 0, "moderate": 1, "low": 2}


@dataclass
class Score:
    subcategory: Subcategory
    status: str  # met, partial, missing, not_applicable
    points: float | None  # None when not applicable
    basis: str  # why this score: the evidence, or what is missing
    recorded: SubcategoryResult | None
    not_assessed: bool = False


@dataclass
class Gap:
    score: Score
    kind: str  # missing or partial
    risk: str  # high, moderate, low
    mapping: Mapping

    @property
    def subcategory(self) -> Subcategory:
        return self.score.subcategory


@dataclass
class FunctionScore:
    function: str
    applicable: int
    points: float
    met: int
    partial: int
    missing: int
    not_applicable: int

    @property
    def percent(self) -> float:
        return round(100 * self.points / self.applicable, 1) if self.applicable else 100.0


@dataclass
class Assessment:
    profile: Profile
    catalog: Catalog
    impact: ImpactResult
    genai_risks: list[FlaggedRisk] = field(default_factory=list)
    scores: list[Score] = field(default_factory=list)
    functions: list[FunctionScore] = field(default_factory=list)
    gaps: list[Gap] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def overall(self) -> float:
        applicable = sum(f.applicable for f in self.functions)
        points = sum(f.points for f in self.functions)
        return round(100 * points / applicable, 1) if applicable else 100.0

    def gap_counts(self) -> dict[str, int]:
        counts = {"high": 0, "moderate": 0, "low": 0}
        for g in self.gaps:
            counts[g.risk] += 1
        return counts

    @property
    def missing(self) -> list[Gap]:
        return [g for g in self.gaps if g.kind == "missing"]

    @property
    def gate_failures(self) -> list[Gap]:
        """Missing outcomes on a High impact system: what the CI gate fails on."""
        return self.missing if self.impact.level == "High" else []

    def gap_ids(self) -> set[str]:
        return {g.subcategory.id for g in self.gaps}


def _score(sub: Subcategory, r: SubcategoryResult | None, warnings: list[str]) -> Score:
    if r is None:
        return Score(sub, "missing", 0.0, "Not assessed: the profile has no status for this outcome.", None, True)
    evidence = "; ".join(r.evidence)
    if r.status == "not_applicable":
        if sub.function == "GOVERN":
            warnings.append(
                f"{sub.id}: GOVERN outcomes apply organization-wide and can't be not_applicable; scored as missing."
            )
            return Score(
                sub, "missing", 0.0, "Marked not_applicable, but GOVERN outcomes apply to every AI system.", r, True
            )
        if not r.notes:
            warnings.append(f"{sub.id}: not_applicable with no reason in notes.")
        return Score(sub, "not_applicable", None, r.notes or "Not applicable (no reason given).", r)
    if r.status == "met":
        if evidence:
            return Score(sub, "met", 1.0, f"Evidence: {evidence}", r)
        warnings.append(f"{sub.id}: marked met with no evidence; scored as partial.")
        return Score(sub, "partial", 0.5, "Marked met, but no evidence is cited.", r)
    if r.status == "partial":
        basis = r.notes or "Partially in place."
        return Score(sub, "partial", 0.5, f"{basis} Evidence: {evidence}" if evidence else basis, r)
    return Score(sub, "missing", 0.0, r.notes or "Not in place.", r)


def assess(profile: Profile, catalog: Catalog) -> Assessment:
    impact = assess_impact(profile)
    result = Assessment(profile=profile, catalog=catalog, impact=impact, genai_risks=flag_risks(profile))
    for fid in FUNCTIONS:
        subs = catalog.by_function(fid)
        if not subs:
            continue
        counts = {"met": 0, "partial": 0, "missing": 0, "not_applicable": 0}
        points = 0.0
        for sub in subs:
            s = _score(sub, profile.subcategories.get(sub.id), result.warnings)
            result.scores.append(s)
            counts[s.status] += 1
            if s.points is not None:
                points += s.points
            if s.status in ("missing", "partial"):
                result.gaps.append(Gap(s, s.status, _RISK[impact.level][s.status], for_subcategory(sub.id)))
        applicable = len(subs) - counts["not_applicable"]
        result.functions.append(
            FunctionScore(
                fid, applicable, points, counts["met"], counts["partial"], counts["missing"], counts["not_applicable"]
            )
        )
    result.gaps.sort(
        key=lambda g: (RISK_ORDER[g.risk], FUNCTIONS.index(g.subcategory.function), _id_key(g.subcategory.id))
    )
    return result


def _id_key(sid: str) -> tuple[int, int]:
    cat, sub = sid.split(" ")[1].split(".")
    return int(cat), int(sub)
