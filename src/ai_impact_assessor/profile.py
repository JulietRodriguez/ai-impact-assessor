"""AI system profile: what the system is, the factors that drive its impact, and
the status of each AI RMF practice (subcategory) for it.

Example (YAML):

    system:
      id: BEA-DEMO
      name: Benefits Eligibility Assistant
      owner: Office of Digital Services
      description: Drafts eligibility recommendations for caseworkers.
      lifecycle_stage: deployment
      model_source: vendor
      vendor: ExampleAI Inc.
    impact_factors:
      decision_role: assistive
      affects_rights_or_safety: true
      human_oversight: in_the_loop
      data_sensitivity: sensitive_pii
      population_scale: public
      generative: true
      external_facing: false
    practices:
      GOVERN 1.1:
        status: implemented
        evidence: AI policy v2, section 3
      MAP 1.1:
        status: partial
        notes: Context documented for pilot only
        owner: AI governance lead
        due: 2027-03-31
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path

import yaml

LIFECYCLE_STAGES = ("design", "development", "deployment", "operation", "retired")
MODEL_SOURCES = ("in_house", "vendor", "open_source", "foundation_api")
DECISION_ROLES = ("none", "assistive", "determinative")
OVERSIGHT = ("in_the_loop", "on_the_loop", "none")
DATA_SENSITIVITY = ("public", "internal", "pii", "sensitive_pii")
POPULATION_SCALE = ("individual", "team", "organization", "public")
STATUSES = ("implemented", "partial", "planned", "not_implemented", "not_applicable")


class ProfileError(ValueError):
    """The profile file is invalid. ``errors`` lists every problem found."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


@dataclass
class Practice:
    id: str
    status: str
    evidence: str = ""
    notes: str = ""
    owner: str = ""
    due: str = ""


@dataclass
class ImpactFactors:
    decision_role: str
    affects_rights_or_safety: bool
    human_oversight: str
    data_sensitivity: str
    population_scale: str
    generative: bool
    external_facing: bool


@dataclass
class Profile:
    system_id: str
    name: str
    owner: str
    description: str
    lifecycle_stage: str
    model_source: str
    vendor: str
    factors: ImpactFactors
    practices: dict[str, Practice] = field(default_factory=dict)


def _choice(errors: list[str], section: dict, key: str, allowed: tuple[str, ...], where: str) -> str:
    value = section.get(key)
    if value not in allowed:
        errors.append(f"{where}.{key} must be one of {', '.join(allowed)} (got {value!r})")
        return ""
    return value


def _bool(errors: list[str], section: dict, key: str, where: str) -> bool:
    value = section.get(key)
    if not isinstance(value, bool):
        errors.append(f"{where}.{key} must be true or false (got {value!r})")
        return False
    return value


def _text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, (dt.date, dt.datetime)):
        return value.isoformat()[:10]
    return " ".join(str(value).split())


def parse_profile(data: dict, known_ids: set[str] | None = None) -> Profile:
    """Validate a profile dict. ``known_ids`` (from the catalog) catches typos in practice IDs."""
    errors: list[str] = []
    if not isinstance(data, dict):
        raise ProfileError(["profile must be a mapping with system, impact_factors and practices"])

    system = data.get("system") or {}
    factors = data.get("impact_factors") or {}
    practices = data.get("practices") or {}
    if not isinstance(system, dict):
        errors.append("system must be a mapping")
        system = {}
    if not isinstance(factors, dict):
        errors.append("impact_factors must be a mapping")
        factors = {}
    if not isinstance(practices, dict):
        errors.append("practices must be a mapping of subcategory ID to status")
        practices = {}

    for key in ("id", "name"):
        if not _text(system.get(key)):
            errors.append(f"system.{key} is required")

    stage = _choice(errors, system, "lifecycle_stage", LIFECYCLE_STAGES, "system")
    source = _choice(errors, system, "model_source", MODEL_SOURCES, "system")
    vendor = _text(system.get("vendor"))
    if source in ("vendor", "foundation_api") and not vendor:
        errors.append("system.vendor is required when model_source is vendor or foundation_api")

    impact = ImpactFactors(
        decision_role=_choice(errors, factors, "decision_role", DECISION_ROLES, "impact_factors"),
        affects_rights_or_safety=_bool(errors, factors, "affects_rights_or_safety", "impact_factors"),
        human_oversight=_choice(errors, factors, "human_oversight", OVERSIGHT, "impact_factors"),
        data_sensitivity=_choice(errors, factors, "data_sensitivity", DATA_SENSITIVITY, "impact_factors"),
        population_scale=_choice(errors, factors, "population_scale", POPULATION_SCALE, "impact_factors"),
        generative=_bool(errors, factors, "generative", "impact_factors"),
        external_facing=_bool(errors, factors, "external_facing", "impact_factors"),
    )

    parsed: dict[str, Practice] = {}
    for pid, entry in practices.items():
        pid = " ".join(str(pid).split()).upper()
        if known_ids is not None and pid not in known_ids:
            errors.append(f"practices: {pid!r} is not an AI RMF 1.0 subcategory")
            continue
        if isinstance(entry, str):
            entry = {"status": entry}
        if not isinstance(entry, dict):
            errors.append(f"practices.{pid} must be a status or a mapping")
            continue
        status = entry.get("status")
        if status not in STATUSES:
            errors.append(f"practices.{pid}.status must be one of {', '.join(STATUSES)} (got {status!r})")
            continue
        due = _text(entry.get("due"))
        if due:
            try:
                dt.date.fromisoformat(due)
            except ValueError:
                errors.append(f"practices.{pid}.due must be a YYYY-MM-DD date (got {due!r})")
                due = ""
        parsed[pid] = Practice(
            id=pid,
            status=status,
            evidence=_text(entry.get("evidence")),
            notes=_text(entry.get("notes")),
            owner=_text(entry.get("owner")),
            due=due,
        )

    if errors:
        raise ProfileError(errors)

    return Profile(
        system_id=_text(system.get("id")),
        name=_text(system.get("name")),
        owner=_text(system.get("owner")),
        description=_text(system.get("description")),
        lifecycle_stage=stage,
        model_source=source,
        vendor=vendor,
        factors=impact,
        practices=parsed,
    )


def load_profile(path: str | Path, known_ids: set[str] | None = None) -> Profile:
    p = Path(path)
    if not p.is_file():
        raise ProfileError([f"profile not found: {p}"])
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ProfileError([f"profile is not valid YAML: {exc}"]) from exc
    return parse_profile(data, known_ids=known_ids)
