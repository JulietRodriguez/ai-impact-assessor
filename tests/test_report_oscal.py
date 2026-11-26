import json
import os
import sys
from pathlib import Path

import pytest

from ai_impact_assessor.assess import assess
from ai_impact_assessor.export import to_findings
from ai_impact_assessor.oscal import NoGapsError, to_poam, to_poam_json
from ai_impact_assessor.profile import load_profile
from ai_impact_assessor.report import LIMITS, to_dict, to_json, to_markdown

from .conftest import CHATBOT, RESUME, ROOT

# The 14 fields and allowed values poam-generator's validator checks (poam-generator v0.6.1,
# src/poam_generator/models.py). CI also runs poam-generator's own `poam validate`.
POAM_GENERATOR_FIELDS = [
    "weakness_name",
    "weakness_description",
    "security_control",
    "severity",
    "source",
    "detection_date",
    "scheduled_completion",
    "office_org",
    "point_of_contact",
    "resources_required",
    "remediation_plan",
    "milestones",
    "status",
    "comments",
]

POAM_SCHEMA = os.environ.get("OSCAL_POAM_SCHEMA", str(ROOT / "schemas" / "oscal_poam_schema.json"))


@pytest.fixture(scope="module")
def resume(real_catalog_module):
    return assess(load_profile(RESUME, known_ids=set(real_catalog_module.subcategories)), real_catalog_module)


@pytest.fixture(scope="module")
def chatbot(real_catalog_module):
    return assess(load_profile(CHATBOT, known_ids=set(real_catalog_module.subcategories)), real_catalog_module)


@pytest.fixture(scope="module")
def real_catalog_module():
    from ai_impact_assessor.catalog import load_catalog

    return load_catalog()


def test_resume_sample_results(resume):
    assert resume.impact.level == "High" and resume.impact.m25_21_shape
    assert resume.genai_risks == []
    assert len(resume.gaps) == 46 and resume.gap_counts() == {"high": 28, "moderate": 18, "low": 0}
    assert len(resume.gate_failures) == 28 and resume.overall == 47.1
    assert resume.warnings == ["MEASURE 2.5: marked met with no evidence; scored as partial."]


def test_chatbot_sample_results(chatbot):
    assert chatbot.impact.level == "Moderate" and not chatbot.impact.m25_21_shape
    assert [r.id for r in chatbot.genai_risks] == [
        "GAI-02",
        "GAI-03",
        "GAI-04",
        "GAI-06",
        "GAI-07",
        "GAI-08",
        "GAI-09",
        "GAI-12",
    ]
    assert chatbot.gate_failures == [] and chatbot.gap_counts() == {"high": 0, "moderate": 3, "low": 11}


def test_markdown_report_sections_and_disclaimers(resume, chatbot):
    md = to_markdown(resume)
    for heading in (
        "## Summary",
        "## System",
        "## Impact level",
        "## Coverage by function",
        "## Gaps",
        "## Met",
        "## Not applicable",
        "## Warnings",
        "## About the SP 800-53 mapping",
        "## Sources",
        "## Limits",
    ):
        assert heading in md
    assert "## Generative AI risks" not in md
    assert "CI gate | FAIL: 28 outcomes missing" in md
    assert "M-25-21" in md and "This tool doesn't make the determination." in md
    assert "Juliet Rodriguez's own" in md and "7576edb5" in md
    assert "| high | GOVERN 1.7 | missing |" in md and "SA-3, SR-12" in md
    for limit in LIMITS:
        assert limit in md
    gen = to_markdown(chatbot)
    assert "## Generative AI risks (NIST AI 600-1)" in gen and "Not flagged: GAI-01" in gen
    assert "| GAI-02 Confabulation (§2.2) |" in gen


def test_json_results(resume):
    d = json.loads(to_json(resume))
    assert d["impact"]["level"] == "High" and d["gate"]["failures"][0] == "GOVERN 1.7"
    assert len(d["subcategories"]) == 72 and d["coverage"]["overall_percent"] == 47.1
    gap = next(g for g in d["gaps"] if g["subcategory"] == "MANAGE 1.3")
    assert gap["sp800_53"] == [
        {"id": "RA-7", "title": "Risk Response"},
        {"id": "CA-5", "title": "Plan of Action and Milestones"},
    ]
    assert d["sp800_53_mapping"]["official"] is False
    assert to_dict(resume)["catalog"]["text_type"] == "verbatim"


def test_findings_for_poam_generator(resume):
    findings = to_findings(resume)
    assert len(findings) == 46
    for f in findings:
        assert set(f) == set(POAM_GENERATOR_FIELDS) and all(f[k] not in ("", None, []) for k in f)
        assert f["severity"] in {"High", "Medium", "Low"} and f["status"] == "Open" and f["source"] == "Audit"
    by = {f["weakness_name"]: f for f in findings}
    g17 = by["AI RMF GOVERN 1.7: missing"]
    assert g17["security_control"] == "SA-3" and g17["scheduled_completion"] == "2027-04-30"
    assert g17["point_of_contact"] == "ML Platform Manager" and "author's mapping" in g17["comments"]
    m211 = by["AI RMF MEASURE 2.11: missing"]
    assert m211["security_control"] == "AI RMF MEASURE 2.11" and "No SP 800-53 control" in m211["comments"]
    partial = by["AI RMF MEASURE 2.5: partial"]  # no due date: assessed_on + 90 days for Medium
    assert partial["severity"] == "Medium" and partial["scheduled_completion"] == "2027-02-24"


def test_poam_structure_and_stable_uuids(resume):
    doc = to_poam(resume)["plan-of-action-and-milestones"]
    assert doc["metadata"]["oscal-version"] == "1.1.2"
    assert len(doc["poam-items"]) == len(doc["risks"]) == len(doc["observations"]) == 46
    item = next(i for i in doc["poam-items"] if i["title"].startswith("GOVERN 1.7"))
    props = {(p["name"], p["value"]) for p in item["props"]}
    assert ("ai-rmf-subcategory", "GOVERN 1.7") in props and ("mapped-sp800-53-control", "SR-12") in props
    assert "author's mapping" in item["remarks"]
    assert to_poam_json(resume) == to_poam_json(resume)  # same profile, same file


def test_no_gaps_no_poam(make, catalog):
    with pytest.raises(NoGapsError):
        to_poam(assess(make(all_status="met"), catalog))


@pytest.mark.skipif(not Path(POAM_SCHEMA).is_file(), reason="NIST OSCAL POA&M schema not downloaded (CI downloads it)")
def test_poam_validates_against_nists_schema(resume, chatbot, tmp_path):
    sys.path.insert(0, str(ROOT / "tools"))
    import validate_oscal

    for a in (resume, chatbot):
        path = tmp_path / f"{a.profile.system_id}.json"
        path.write_text(to_poam_json(a))
        assert validate_oscal.main(["--schema", POAM_SCHEMA, str(path)]) == 0
