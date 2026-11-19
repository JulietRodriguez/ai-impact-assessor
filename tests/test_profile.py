import datetime as dt

import pytest
import yaml

from ai_impact_assessor.profile import ProfileError, load_profile, parse_profile

from .conftest import EXAMPLE_PROFILE


def test_minimal_profile(base_profile):
    p = parse_profile(base_profile)
    assert p.system_id == "TEST-1"
    assert p.factors.decision_role == "none"
    assert p.practices == {}


def test_example_profile_is_valid(catalog):
    p = load_profile(EXAMPLE_PROFILE, known_ids=set(catalog.subcategories))
    assert p.vendor == "ExampleAI Inc."
    assert len(p.practices) == 72


def test_shorthand_status_and_id_normalization(base_profile):
    base_profile["practices"] = {"govern  1.1": "partial"}
    p = parse_profile(base_profile)
    assert p.practices["GOVERN 1.1"].status == "partial"


def test_yaml_date_is_accepted(base_profile):
    base_profile["practices"] = {"MAP 1.1": {"status": "planned", "due": dt.date(2027, 1, 31)}}
    assert parse_profile(base_profile).practices["MAP 1.1"].due == "2027-01-31"


def test_all_errors_reported_together(base_profile):
    base_profile["system"]["lifecycle_stage"] = "beta"
    base_profile["impact_factors"]["generative"] = "yes"
    del base_profile["system"]["name"]
    with pytest.raises(ProfileError) as exc:
        parse_profile(base_profile)
    errs = exc.value.errors
    assert any("lifecycle_stage" in e for e in errs)
    assert any("generative must be true or false" in e for e in errs)
    assert any("system.name is required" in e for e in errs)


def test_vendor_required_for_vendor_models(base_profile):
    base_profile["system"]["model_source"] = "foundation_api"
    with pytest.raises(ProfileError, match="vendor is required"):
        parse_profile(base_profile)


def test_unknown_subcategory_with_catalog(base_profile, catalog):
    base_profile["practices"] = {"GOVERN 9.9": "implemented"}
    with pytest.raises(ProfileError, match="not an AI RMF 1.0 subcategory"):
        parse_profile(base_profile, known_ids=set(catalog.subcategories))


@pytest.mark.parametrize(
    "entry, message",
    [
        ({"status": "done"}, "status must be one of"),
        ({"status": "planned", "due": "next year"}, "due must be a YYYY-MM-DD date"),
        (42, "must be a status or a mapping"),
    ],
)
def test_bad_practice_entries(base_profile, entry, message):
    base_profile["practices"] = {"MAP 1.1": entry}
    with pytest.raises(ProfileError, match=message):
        parse_profile(base_profile)


def test_not_a_mapping():
    with pytest.raises(ProfileError, match="must be a mapping"):
        parse_profile([])


def test_wrong_section_shapes():
    with pytest.raises(ProfileError) as exc:
        parse_profile({"system": ["x"], "impact_factors": ["y"], "practices": ["z"]})
    errs = exc.value.errors
    assert "system must be a mapping" in errs
    assert "impact_factors must be a mapping" in errs
    assert "practices must be a mapping of subcategory ID to status" in errs


def test_load_missing_and_bad_yaml(tmp_path):
    with pytest.raises(ProfileError, match="not found"):
        load_profile(tmp_path / "missing.yaml")
    bad = tmp_path / "bad.yaml"
    bad.write_text("system: [unclosed")
    with pytest.raises(ProfileError, match="not valid YAML"):
        load_profile(bad)


def test_load_roundtrip(tmp_path, base_profile):
    f = tmp_path / "p.yaml"
    f.write_text(yaml.safe_dump(base_profile))
    assert load_profile(f).name == "Test System"
