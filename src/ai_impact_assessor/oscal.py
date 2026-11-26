"""OSCAL 1.1.2 POA&M (JSON) from the assessment's gaps, standard library only.

Each gap becomes:

    observation  what the assessment saw (status, evidence, notes), method EXAMINE
    risk         the unmet AI RMF outcome, status "open", deadline from the profile's due date
    poam-item    the POA&M line, linking the risk and the observation

Item UUIDs are UUIDv5 values derived from the system ID and subcategory, so the
same gap keeps the same UUID across runs and POA&M diffs stay readable. The
document UUID is derived from the system and the assessment date, and timestamps
come from the assessment date, so the same profile always gives the same file.

AI RMF subcategories are not NIST SP 800-53 controls, so they are recorded as
properties in this tool's namespace rather than as control targets. The SP 800-53
controls the author maps each gap to are properties too ("mapped-sp800-53-control"),
with a remark that the mapping is the author's, not NIST's.
Validated against NIST's published OSCAL 1.1.2 POA&M JSON Schema in CI.
"""

from __future__ import annotations

import json
import uuid

from . import __version__
from .assess import Assessment, Gap
from .mapping import display

OSCAL_VERSION = "1.1.2"
PROP_NS = "https://github.com/JulietRodriguez/ai-impact-assessor/ns/oscal"
_UUID_NS = uuid.UUID("6f1c0d2e-3b7a-5c4e-9a1f-2d8e4b6c7a90")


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
    rec = g.score.recorded
    status = "not assessed" if g.score.not_assessed else g.score.status

    observation = {
        "uuid": obs_uuid,
        "title": _clean(f"{sub.id} assessed as {status}"),
        "description": _clean(f"Recorded status: {status}. {g.score.basis}"),
        "props": [_prop("ai-rmf-subcategory", sub.id)],
        "methods": ["EXAMINE"],
        "collected": collected,
    }

    props = [
        _prop("ai-rmf-subcategory", sub.id),
        _prop("ai-rmf-function", sub.function),
        _prop("gap-risk", g.risk),
        _prop("impact-level", a.impact.level),
    ]
    controls = [_prop("mapped-sp800-53-control", display(c)) for c in g.mapping.controls]
    if rec and rec.owner:
        props.append(_prop("point-of-contact", rec.owner))

    risk = {
        "uuid": risk_uuid,
        "title": _clean(f"{sub.id} outcome not met"),
        "description": _clean(f"AI RMF 1.0 outcome {sub.id}: {sub.text}"),
        "statement": _clean(f"{g.score.basis} On a {a.impact.level} impact AI system this gap is rated {g.risk} risk."),
        "props": props + controls,
        "status": "open",
        "related-observations": [{"observation-uuid": obs_uuid}],
    }
    if rec and rec.due:
        risk["deadline"] = f"{rec.due}T23:59:59Z"

    item = {
        "uuid": _uid(sid, sub.id, "poam-item"),
        "title": _clean(f"{sub.id}: {status} ({g.risk} risk)"),
        "description": _clean(f"Put in place and evidence AI RMF 1.0 outcome {sub.id}: {sub.text}"),
        "props": props[:3] + controls,
        "related-observations": [{"observation-uuid": obs_uuid}],
        "related-risks": [{"risk-uuid": risk_uuid}],
    }
    if controls:
        item["remarks"] = "mapped-sp800-53-control values are the author's mapping, not a NIST crosswalk."
    return observation, risk, item


class NoGapsError(ValueError):
    """OSCAL requires at least one poam-item, so a POA&M with no gaps can't be written."""


def to_poam(a: Assessment, now: str | None = None) -> dict:
    if not a.gaps:
        raise NoGapsError("no gaps to put in a POA&M")
    now = now or f"{a.profile.assessed_on}T00:00:00Z"
    observations, risks, items = [], [], []
    for g in a.gaps:
        o, r, i = _gap_entries(a, g, now)
        observations.append(o)
        risks.append(r)
        items.append(i)

    src = a.catalog.source or {}
    poam: dict = {
        "uuid": _uid(a.profile.system_id, "poam", a.profile.assessed_on),
        "metadata": {
            "title": _clean(f"AI RMF POA&M: {a.profile.name}"),
            "last-modified": now,
            "version": __version__,
            "oscal-version": OSCAL_VERSION,
            "props": [
                _prop("generator", f"ai-impact-assessor {__version__}"),
                _prop("catalog", f"{src.get('identifier', 'AI RMF')} {src.get('version', '')}"),
                _prop("impact-level", a.impact.level),
            ],
            "remarks": (
                "Gaps against the NIST AI RMF 1.0 Core. The impact level uses this tool's own rules and is not a "
                "federal high-impact determination. SP 800-53 controls are the author's mapping, not NIST's."
            ),
        },
        "system-id": {"identifier-type": "http://ietf.org/rfc/rfc4122", "id": _uid(a.profile.system_id, "system")},
        "observations": observations,
        "risks": risks,
        "poam-items": items,
    }
    return {"plan-of-action-and-milestones": poam}


def to_poam_json(a: Assessment, now: str | None = None) -> str:
    return json.dumps(to_poam(a, now=now), indent=2) + "\n"
