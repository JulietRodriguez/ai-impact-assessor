import copy
import datetime as dt

import pytest
import yaml

from ai_impact_assessor.profile import ProfileError, load_profile, parse_profile, schema, validate

from .conftest import BASE, CHATBOT, GENERATIVE, RESUME


def test_base_profile_is_valid(base, catalog):
    p = parse_profile(base, known_ids=set(catalog.subcategories))
    assert p.system_id == "TEST-1" and p.ai_type == "predictive" and p.generative is None
    assert p.human_oversight[0].can_override is True


def test_samples_are_valid(real_catalog):
    for path in (RESUME, CHATBOT):
        p = load_profile(path, known_ids=set(real_catalog.subcategories))
        assert len(p.subcategories) == 72
        assert "SYNTHETIC" in p.name


def test_every_error_is_reported_at_once(base):
    base["system"]["ai_type"] = "agentic"
    base["system"].pop("owner")
    base["data_sources"][0]["sensitivity"] = "secret"
    base["decisions"] = [{"description": "x", "ai_role": "sole", "effect": "minor", "affects_safety": "no"}]
    base["assessment"]["subcategories"] = {"GOVERN 1.1": {"status": "implemented"}}
    base["extra"] = 1
    with pytest.raises(ProfileError) as exc:
        parse_profile(base)
    errors = exc.value.errors
    assert len(errors) >= 6
    joined = "\n".join(errors)
    for where in (
        "system.ai_type",
        "system: 'owner'",
        "data_sources[0].sensitivity",
        "decisions[0].ai_role",
        "decisions[0].affects_safety",
        "assessment.subcategories.GOVERN 1.1.status",
        "'extra'",
    ):
        assert where in joined, where


def test_unknown_subcategory_id_is_rejected(base, catalog):
    base["assessment"]["subcategories"] = {"GOVERN 1.9": {"status": "met"}, "MAP 1.1": {"status": "met"}}
    with pytest.raises(ProfileError, match="GOVERN 1.9: not a subcategory"):
        parse_profile(base, known_ids=set(catalog.subcategories))


def test_badly_formed_subcategory_id_fails_the_schema(base):
    base["assessment"]["subcategories"] = {"govern 1.1": {"status": "met"}}
    errors = validate(base)
    assert any("does not match" in e for e in errors)


def test_generative_section_required_only_for_generative(base):
    g = copy.deepcopy(base)
    g["system"]["ai_type"] = "generative"
    assert any("'generative' is required" in e for e in validate(g))
    g["generative"] = dict(GENERATIVE)
    assert validate(g) == []
    p = copy.deepcopy(base)
    p["generative"] = dict(GENERATIVE)
    assert any("only allowed when system.ai_type is generative" in e for e in validate(p))


def test_yaml_dates_and_impossible_dates(tmp_path, base, catalog):
    base["assessment"]["assessed_on"] = dt.date(2026, 11, 26)
    base["assessment"]["subcategories"] = {"MAP 1.1": {"status": "partial", "due": dt.date(2027, 1, 31)}}
    path = tmp_path / "p.yaml"
    path.write_text(yaml.safe_dump(base))
    p = load_profile(path, known_ids=set(catalog.subcategories))
    assert p.assessed_on == "2026-11-26" and p.subcategories["MAP 1.1"].due == "2027-01-31"
    base["assessment"]["subcategories"]["MAP 1.1"]["due"] = "2027-02-30"
    base["assessment"]["assessed_on"] = "2026-13-01"
    with pytest.raises(ProfileError) as exc:
        parse_profile(base, known_ids=set(catalog.subcategories))
    assert len(exc.value.errors) == 2


def test_missing_and_malformed_files(tmp_path):
    with pytest.raises(ProfileError, match="not found"):
        load_profile(tmp_path / "nope.yaml")
    bad = tmp_path / "bad.yaml"
    bad.write_text("system: [unclosed")
    with pytest.raises(ProfileError, match="not valid YAML"):
        load_profile(bad)
    assert validate("just a string")[0].startswith("(top level)")


def test_schema_is_draft_2020_12():
    s = schema()
    assert s["$schema"].endswith("2020-12/schema")
    assert set(BASE) <= set(s["properties"])
