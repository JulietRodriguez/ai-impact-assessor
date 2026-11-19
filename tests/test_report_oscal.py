import json
import os
import sys
import uuid
from datetime import date
from pathlib import Path

import pytest

from ai_impact_assessor.assess import assess
from ai_impact_assessor.catalog import load_catalog
from ai_impact_assessor.oscal import NoGapsError, to_poam, to_poam_json
from ai_impact_assessor.profile import load_profile, parse_profile
from ai_impact_assessor.report import DISCLAIMER, SUMMARY_NOTE, to_dict, to_json, to_markdown

from .conftest import EXAMPLE_PROFILE, ROOT

SCHEMA_DIR = Path(os.environ.get("OSCAL_SCHEMA_DIR", ROOT / "schemas"))
POAM_SCHEMA = SCHEMA_DIR / "oscal_poam_schema.json"


@pytest.fixture
def example(catalog):
    return assess(load_profile(EXAMPLE_PROFILE, known_ids=set(catalog.subcategories)), catalog)


def test_markdown_sections(example):
    md = to_markdown(example, today=date(2026, 11, 19))
    for heading in (
        "# AI Impact Assessment: Benefits Eligibility Assistant",
        "## Impact tier",
        "## Coverage by function",
        "## Gaps",
        "## Not applicable",
        "## Warnings",
    ):
        assert heading in md
    assert "**Date:** 2026-11-19" in md
    assert "(ExampleAI Inc.)" in md
    assert "**Total: 9 → High**" in md
    assert DISCLAIMER in md
    assert "| MEASURE 2.12 | **None given** |" in md


def test_summary_note_only_for_summary_catalog(example):
    assert SUMMARY_NOTE not in to_markdown(example)
    bundled = load_catalog()
    a = assess(load_profile(EXAMPLE_PROFILE, known_ids=set(bundled.subcategories)), bundled)
    md = to_markdown(a)
    assert SUMMARY_NOTE in md
    assert "NIST AI 100-1 1.0" in md


def test_markdown_escapes_pipes(all_implemented, catalog):
    all_implemented["practices"]["MAP 1.1"] = {"status": "partial", "notes": "a | b"}
    md = to_markdown(assess(parse_profile(all_implemented), catalog))
    assert "a \\| b" in md


def test_markdown_no_gaps_and_override(all_implemented, catalog):
    all_implemented["impact_factors"].update(decision_role="determinative", affects_rights_or_safety=True)
    md = to_markdown(assess(parse_profile(all_implemented), catalog))
    assert "No gaps" in md
    assert "> Determinative decisions" in md
    assert "## Warnings" not in md


def test_json_results(example):
    d = json.loads(to_json(example))
    assert d["impact"]["tier"] == "High"
    assert d["coverage"]["overall_percent"] == example.overall
    assert len(d["gaps"]) == len(example.gaps)
    assert d["gap_counts"] == example.gap_counts()
    assert d["catalog"]["identifier"] == "SYNTHETIC-TEST"
    assert to_dict(example)["system"]["vendor"] == "ExampleAI Inc."


def test_poam_structure(example):
    doc = to_poam(example, now="2026-11-19T00:00:00Z")["plan-of-action-and-milestones"]
    n = len(example.gaps)
    assert len(doc["poam-items"]) == len(doc["risks"]) == len(doc["observations"]) == n
    assert doc["metadata"]["oscal-version"] == "1.1.2"
    risk_ids = {r["uuid"] for r in doc["risks"]}
    obs_ids = {o["uuid"] for o in doc["observations"]}
    for item in doc["poam-items"]:
        assert item["related-risks"][0]["risk-uuid"] in risk_ids
        assert item["related-observations"][0]["observation-uuid"] in obs_ids
    deadlines = {r["title"]: r.get("deadline") for r in doc["risks"]}
    assert deadlines["GOVERN 1.7 outcome not met"] == "2027-06-30T23:59:59Z"


def test_poam_item_uuids_stable_document_uuid_fresh(example):
    a = to_poam(example, now="2026-11-19T00:00:00Z")["plan-of-action-and-milestones"]
    b = to_poam(example, now="2026-11-19T00:00:00Z")["plan-of-action-and-milestones"]
    assert [i["uuid"] for i in a["poam-items"]] == [i["uuid"] for i in b["poam-items"]]
    assert a["uuid"] != b["uuid"]
    uuid.UUID(a["uuid"])


def test_poam_requires_gaps(all_implemented, catalog):
    with pytest.raises(NoGapsError):
        to_poam(assess(parse_profile(all_implemented), catalog))


def test_poam_text_has_no_line_breaks(example):
    doc = json.loads(to_poam_json(example))["plan-of-action-and-milestones"]
    for r in doc["risks"]:
        for key in ("title", "description", "statement"):
            assert "\n" not in r[key] and r[key] == r[key].strip()


@pytest.mark.skipif(not POAM_SCHEMA.is_file(), reason="OSCAL POA&M schema not downloaded")
def test_poam_valid_against_official_schema(example, tmp_path):
    sys.path.insert(0, str(ROOT / "tools"))
    from validate_oscal import validate

    out = tmp_path / "poam.json"
    out.write_text(to_poam_json(example))
    assert validate(POAM_SCHEMA, out) == []
