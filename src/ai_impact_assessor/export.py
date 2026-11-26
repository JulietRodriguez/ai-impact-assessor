"""Gap items in the JSON findings format that poam-generator reads.

poam-generator (https://github.com/JulietRodriguez/poam-generator) takes a list of findings with
14 required fields and fixed values for severity, status and source. Each AI RMF gap becomes one
finding:

    weakness_name          "AI RMF <subcategory>: <status>"
    security_control       the first mapped SP 800-53 control, or "AI RMF <subcategory>" when
                           no 800-53 control is a close fit (the mapping is the author's)
    severity               gap risk: high -> High, moderate -> Medium, low -> Low
    source                 "Audit" (poam-generator's closest source for an assessment review)
    scheduled_completion   the profile's due date, or the assessment date plus 30 / 90 / 180
                           days for High / Medium / Low (this tool's default, like common
                           remediation timelines)
    status                 "Open"

Check the output with ``poam validate -i <file>``; CI does.
"""

from __future__ import annotations

import datetime as dt
import json

from .assess import Assessment
from .mapping import display

SEVERITY = {"high": "High", "moderate": "Medium", "low": "Low"}
DEFAULT_DAYS = {"High": 30, "Medium": 90, "Low": 180}


def to_findings(a: Assessment) -> list[dict]:
    p = a.profile
    assessed = dt.date.fromisoformat(p.assessed_on)
    findings = []
    for g in a.gaps:
        sub = g.subcategory
        rec = g.score.recorded
        severity = SEVERITY[g.risk]
        due = rec.due if rec and rec.due else (assessed + dt.timedelta(days=DEFAULT_DAYS[severity])).isoformat()
        status = "not assessed" if g.score.not_assessed else g.kind
        controls = [display(c) for c in g.mapping.controls]
        findings.append(
            {
                "weakness_name": f"AI RMF {sub.id}: {status}",
                "weakness_description": (
                    f"AI RMF 1.0 outcome {sub.id} is {status} for {p.name}: {sub.text} {g.score.basis}"
                ),
                "security_control": controls[0] if controls else f"AI RMF {sub.id}",
                "severity": severity,
                "source": "Audit",
                "detection_date": p.assessed_on,
                "scheduled_completion": due,
                "office_org": p.owner,
                "point_of_contact": (rec.owner if rec and rec.owner else p.owner),
                "resources_required": "To be estimated",
                "remediation_plan": f"Put AI RMF 1.0 outcome {sub.id} in place and record the evidence.",
                "milestones": [f"{due}: {sub.id} in place with evidence recorded in the profile"],
                "status": "Open",
                "comments": (
                    f"From an AI impact assessment ({p.system_id}, {a.impact.level} impact, {g.risk} risk gap). "
                    + (
                        f"Mapped SP 800-53 controls: {', '.join(controls)} (author's mapping, not NIST's)."
                        if controls
                        else "No SP 800-53 control is a close fit for this outcome."
                    )
                ),
            }
        )
    return findings


def to_findings_json(a: Assessment) -> str:
    return json.dumps(to_findings(a), indent=2, ensure_ascii=False) + "\n"
