"""The bundled NIST data and the author's mapping: structure, sources and internal consistency."""

import json
import os
import re
from pathlib import Path

import pytest

from ai_impact_assessor.catalog import load_catalog
from ai_impact_assessor.genai import genai_profile
from ai_impact_assessor.mapping import control_titles, display, for_subcategory, mapping_source, mappings

from .conftest import ROOT

AI_100_1_SHA256 = "7576edb531d9848825814ee88e28b1795d3a84b435b4b797d3670eafdc4a89f1"
AI_600_1_SHA256 = "6e73620ab6b64e90ef2c04bf0e0d6246185a2f4b1b13cab0df494496cff89b6a"


def test_bundled_catalog_is_verbatim_ai_rmf_1_0():
    c = load_catalog()  # strict: refuses anything but 4 functions, 6/5/4/4 categories, 19/18/22/13 subcategories
    assert len(c.functions) == 4 and c.category_count == 19 and len(c.subcategories) == 72
    assert c.source["text_type"] == "verbatim" and c.source["sha256"] == AI_100_1_SHA256
    assert c.subcategories["GOVERN 1.1"].text.startswith("Legal and regulatory requirements involving AI")
    assert c.subcategories["MEASURE 2.11"].text == (
        "Fairness and bias – as identified in the MAP function – are evaluated and results are documented."
    )
    for s in c.subcategories.values():
        assert not re.search(r"Continued on next page|Page \d+|\w- \w", s.text), s.id
        assert s.text.endswith("."), s.id


def test_line_break_decisions_are_recorded():
    decisions = load_catalog().source["line_break_decisions"]
    assert {d["break"] for d in decisions} == {
        "du-ties",
        "in-fringement",
        "par-ticipation",
        "de-clines",
        "transfer-ring",
        "context-relevant",
    }


def test_genai_profile_has_12_risks_and_211_actions():
    g = genai_profile()
    assert g["source"]["sha256"] == AI_600_1_SHA256 and g["source"]["text_type"] == "verbatim"
    assert [r["id"] for r in g["risks"]] == [f"GAI-{n:02d}" for n in range(1, 13)]
    assert [r["section"] for r in g["risks"]] == [f"2.{n}" for n in range(1, 13)]
    assert len(g["actions"]) == 211 and len({a["id"] for a in g["actions"]}) == 211
    names = {r["name"] for r in g["risks"]}
    subs = set(load_catalog().subcategories)
    for a in g["actions"]:
        assert set(a["risks"]) <= names and a["subcategory"] in subs, a["id"]
    assert g["source"]["name_differences"] == [
        {"number": 6, "list": "Harmful Bias or Homogenization", "heading": "Harmful Bias and Homogenization"}
    ]
    assert g["source"]["other_tags"] == [{"as_written": "Civil Rights violations", "actions": ["GV-1.4-002"]}]


def test_mapping_covers_every_subcategory_and_is_labelled_as_the_authors():
    src = mapping_source()
    assert src["author"] == "Juliet Rodriguez" and src["official"] is False
    assert "has not published a crosswalk" in src["basis"]
    assert set(mappings()) == set(load_catalog().subcategories)
    for m in mappings().values():
        assert m.rationale and (m.controls or m.rationale.startswith("No close 800-53 control")), m.subcategory
        for c in m.controls:
            assert c in control_titles(), c
    empty = sorted(m.subcategory for m in mappings().values() if not m.controls)
    assert empty == ["GOVERN 3.1", "MAP 1.2", "MEASURE 2.11", "MEASURE 2.12", "MEASURE 2.2"]
    assert sum(m.partial for m in mappings().values()) == 11
    assert for_subcategory("NOT 9.9").controls == ()


def test_control_titles_come_from_the_pinned_nist_catalog():
    data = json.loads((ROOT / "src/ai_impact_assessor/data/sp800_53_titles.json").read_text())
    assert data["source"]["commit"] == "f0de6d8d8c059d374f15e0ae07508d82e370fc1d"
    assert control_titles()["CA-6"] == "Authorization" and control_titles()["CA-2.1"] == "Independent Assessors"
    assert display("CA-2.1") == "CA-2(1)" and display("PM-9") == "PM-9"


@pytest.mark.skipif(not os.environ.get("SP800_53_CATALOG"), reason="set SP800_53_CATALOG to NIST's OSCAL catalog JSON")
def test_titles_match_nists_catalog():
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    import build_sp800_53_titles as b

    assert b.main([os.environ["SP800_53_CATALOG"], "--check"]) == 0
    with pytest.raises(SystemExit, match="not the pinned"):
        b.build(Path(__file__))
