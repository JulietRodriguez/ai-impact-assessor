"""OSCAL 1.1.2 POA&M (JSON) from the assessment's gaps, standard library only.

Each gap becomes:

    observation  what the assessment saw (status, evidence, notes), method EXAMINE
    risk         the unmet AI RMF outcome, status "open", deadline from the profile's due date
    poam-item    the POA&M line, linking the risk and the observation

Item UUIDs are UUIDv5 values derived from the system ID and subcategory, so the
same gap keeps the same UUID across runs and POA&M diffs stay readable. The
document UUID is new on every run, as OSCAL expects for a new revision.

AI RMF subcategories are not NIST SP 800-53 controls, so they are recorded as
properties in this tool's namespace rather than as control targets.
Validated against NIST's published OSCAL 1.1.2 POA&M JSON Schema in CI.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from . import __version__
from .assess import Assessment, Gap

OSCAL_VERSION = "1.1.2"
PROP_NS = "https://github.com/JulietRodriguez/ai-impact-assessor/ns/oscal"
_UUID_NS = uuid.UUID("6f1c0d2e-3b7a-5c4e-9a1f-2d8e4b6c7a90")


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _clean(text: str) -> str:
    return " ".join((text or "").split())


def _uid(system_id: str, *parts: str) -> str:
    return str(uuid.uuid5(_UUID_NS, "|".join((system_id, *parts))))


def _prop(name: str, value: str) -> dict:
    return {"name": name, "ns": PROP_NS, "value": _clean(value)}


def _gap_entries(a: Assessment, g: Gap, collected: str) -> tuple[dict, dict, dict]:
    sid = a.profile.system_id
    sub = g.subcategory
    obs_uuid = _uid(sid, sub.id, "observation")
    risk_uuid = _uid(sid, sub.id, "risk")
    pr = g.practice

    detail = [f"Recorded status: {g.status}."]
    if pr and pr.evidence:
        detail.append(f"Evidence cited: {pr.evidence}.")
    if pr and pr.notes:
        detail.append(f"Notes: {pr.notes}.")
    observation = {
        "uuid": obs_uuid,
        "title": _clean(f"{sub.id} assessed as {g.status}"),
        "description": " ".join(detail),
        "props": [_prop("ai-rmf-subcategory", sub.id)],
        "methods": ["EXAMINE"],
        "collected": collected,
    }

    props = [
        _prop("ai-rmf-subcategory", sub.id),
        _prop("ai-rmf-function", sub.function),
        _prop("gap-risk", g.risk),
        _prop("impact-tier", a.impact.tier),
    ]
    if pr and pr.owner:
        props.append(_prop("point-of-contact", pr.owner))

    risk = {
        "uuid": risk_uuid,
        "title": _clean(f"{sub.id} outcome not met"),
        "description": _clean(f"AI RMF 1.0 outcome {sub.id}: {sub.text}"),
        "statement": _clean(f"{g.reason} On a {a.impact.tier} impact AI system this gap is rated {g.risk} risk."),
        "props": props,
        "status": "open",
        "related-observations": [{"observation-uuid": obs_uuid}],
    }
    if pr and pr.due:
        risk["deadline"] = f"{pr.due}T23:59:59Z"

    item = {
        "uuid": _uid(sid, sub.id, "poam-item"),
        "title": _clean(f"{sub.id}: {g.status.replace('_', ' ')} ({g.risk} risk)"),
        "description": _clean(f"Implement and evidence AI RMF 1.0 outcome {sub.id}: {sub.text}"),
        "props": props[:3],
        "related-observations": [{"observation-uuid": obs_uuid}],
        "related-risks": [{"risk-uuid": risk_uuid}],
    }
    return observation, risk, item


class NoGapsError(ValueError):
    """OSCAL requires at least one poam-item, so a POA&M with no gaps can't be written."""


def to_poam(a: Assessment, now: str | None = None) -> dict:
    if not a.gaps:
        raise NoGapsError("no gaps to put in a POA&M")
    now = now or _now_iso()
    observations, risks, items = [], [], []
    for g in a.gaps:
        o, r, i = _gap_entries(a, g, now)
        observations.append(o)
        risks.append(r)
        items.append(i)

    src = a.catalog.source or {}
    poam: dict = {
        "uuid": str(uuid.uuid4()),
        "metadata": {
            "title": _clean(f"AI RMF POA&M: {a.profile.name}"),
            "last-modified": now,
            "version": __version__,
            "oscal-version": OSCAL_VERSION,
            "props": [
                _prop("generator", f"ai-impact-assessor {__version__}"),
                _prop("catalog", f"{src.get('identifier', 'AI RMF')} {src.get('version', '')}"),
                _prop("impact-tier", a.impact.tier),
            ],
            "remarks": "Gaps against the NIST AI RMF 1.0 Core. The impact tier uses the tool's own rubric.",
        },
        "system-id": {"identifier-type": "http://ietf.org/rfc/rfc4122", "id": _uid(a.profile.system_id, "system")},
        "observations": observations,
        "risks": risks,
        "poam-items": items,
    }
    return {"plan-of-action-and-milestones": poam}


def to_poam_json(a: Assessment, now: str | None = None) -> str:
    return json.dumps(to_poam(a, now=now), indent=2) + "\n"
