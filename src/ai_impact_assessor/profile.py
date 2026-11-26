"""AI system profile: load a YAML file, validate it against the JSON Schema, return typed objects.

The schema is ``data/profile.schema.json`` (JSON Schema 2020-12). Every problem is reported at
once, with the path to the field, so a profile can be fixed in one pass. Subcategory IDs are also
checked against the AI RMF catalog, so a typo like "GOVERN 1.9" is an error, not a silent miss.

See ``samples/`` for complete synthetic profiles.
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker

STATUSES = ("met", "partial", "missing", "not_applicable")


class ProfileError(ValueError):
    """The profile is invalid. ``errors`` lists every problem found."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


@dataclass(frozen=True)
class DataSource:
    name: str
    description: str
    sensitivity: str


@dataclass(frozen=True)
class AffectedGroup:
    group: str
    description: str
    scale: str


@dataclass(frozen=True)
class Decision:
    description: str
    ai_role: str
    effect: str
    affects_safety: bool


@dataclass(frozen=True)
class OversightPoint:
    point: str
    type: str
    can_override: bool


@dataclass(frozen=True)
class ThirdPartyModel:
    name: str
    provider: str
    kind: str
    version: str = ""


@dataclass(frozen=True)
class Generative:
    modalities: tuple[str, ...]
    open_ended: bool
    trains_or_fine_tunes: bool
    publishes_output: bool


@dataclass(frozen=True)
class SubcategoryResult:
    id: str
    status: str
    evidence: tuple[str, ...] = ()
    notes: str = ""
    owner: str = ""
    due: str = ""


@dataclass
class Profile:
    system_id: str
    name: str
    owner: str
    purpose: str
    lifecycle_stage: str
    ai_type: str
    model_type: str
    external_facing: bool
    data_sources: list[DataSource]
    affected_people: list[AffectedGroup]
    decisions: list[Decision]
    human_oversight: list[OversightPoint]
    third_party_models: list[ThirdPartyModel]
    generative: Generative | None
    assessed_on: str
    assessor: str
    subcategories: dict[str, SubcategoryResult] = field(default_factory=dict)

    @property
    def is_generative(self) -> bool:
        return self.ai_type == "generative"


def schema() -> dict:
    text = resources.files("ai_impact_assessor").joinpath("data", "profile.schema.json").read_text(encoding="utf-8")
    return json.loads(text)


def _dates_to_text(value):
    """YAML reads 2026-11-26 as a date; the schema (like JSON) expects a string."""
    if isinstance(value, dict):
        return {k: _dates_to_text(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_dates_to_text(v) for v in value]
    if isinstance(value, (dt.date, dt.datetime)):
        return value.isoformat()[:10]
    return value


def _where(error) -> str:
    path = "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in error.absolute_path)
    return path.lstrip(".") or "(top level)"


def validate(data) -> list[str]:
    """Every schema problem in ``data``, as 'path: message' strings, in document order."""
    validator = Draft202012Validator(schema(), format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(data), key=lambda e: [str(p) for p in e.absolute_path])
    out = []
    for e in errors:
        msg = e.message
        if e.validator == "required" and e.validator_value == ["generative"]:
            msg = "'generative' is required when system.ai_type is generative"
        elif e.validator == "not" and e.absolute_path == type(e.absolute_path)():
            msg = "'generative' is only allowed when system.ai_type is generative"
        out.append(f"{_where(e)}: {msg}")
    return out


def _text(value) -> str:
    return " ".join(str(value).split()) if value is not None else ""


def parse_profile(data, known_ids: set[str] | None = None) -> Profile:
    data = _dates_to_text(data)
    errors = validate(data)
    if not errors and known_ids is not None:
        for sid in data["assessment"]["subcategories"]:
            if sid not in known_ids:
                errors.append(f"assessment.subcategories.{sid}: not a subcategory in the AI RMF 1.0 catalog")
    if not errors:
        for sid, entry in data["assessment"]["subcategories"].items():
            if entry.get("due"):
                try:
                    dt.date.fromisoformat(entry["due"])
                except ValueError:
                    errors.append(f"assessment.subcategories.{sid}.due: {entry['due']!r} is not a real date")
        try:
            dt.date.fromisoformat(data["assessment"]["assessed_on"])
        except ValueError:
            errors.append(f"assessment.assessed_on: {data['assessment']['assessed_on']!r} is not a real date")
    if errors:
        raise ProfileError(errors)

    s = data["system"]
    g = data.get("generative")
    a = data["assessment"]
    return Profile(
        system_id=s["id"],
        name=_text(s["name"]),
        owner=_text(s["owner"]),
        purpose=_text(s["purpose"]),
        lifecycle_stage=s["lifecycle_stage"],
        ai_type=s["ai_type"],
        model_type=_text(s["model_type"]),
        external_facing=s["external_facing"],
        data_sources=[
            DataSource(_text(d["name"]), _text(d["description"]), d["sensitivity"]) for d in data["data_sources"]
        ],
        affected_people=[
            AffectedGroup(_text(p["group"]), _text(p["description"]), p["scale"]) for p in data["affected_people"]
        ],
        decisions=[
            Decision(_text(d["description"]), d["ai_role"], d["effect"], d["affects_safety"]) for d in data["decisions"]
        ],
        human_oversight=[
            OversightPoint(_text(h["point"]), h["type"], h["can_override"]) for h in data["human_oversight"]
        ],
        third_party_models=[
            ThirdPartyModel(_text(m["name"]), _text(m["provider"]), m["kind"], _text(m.get("version")))
            for m in data.get("third_party_models", [])
        ],
        generative=(
            Generative(tuple(g["modalities"]), g["open_ended"], g["trains_or_fine_tunes"], g["publishes_output"])
            if g
            else None
        ),
        assessed_on=a["assessed_on"],
        assessor=_text(a["assessor"]),
        subcategories={
            sid: SubcategoryResult(
                id=sid,
                status=e["status"],
                evidence=tuple(_text(x) for x in e.get("evidence", [])),
                notes=_text(e.get("notes")),
                owner=_text(e.get("owner")),
                due=e.get("due", ""),
            )
            for sid, e in a["subcategories"].items()
        },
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
