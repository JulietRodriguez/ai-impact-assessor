import json

import yaml
from click.testing import CliRunner

from ai_impact_assessor import __version__
from ai_impact_assessor.cli import cli

from .conftest import EXAMPLE_PROFILE, SYNTHETIC_CATALOG

CAT = ["--catalog", str(SYNTHETIC_CATALOG)]


def _run(*args):
    return CliRunner().invoke(cli, list(args))


def test_version():
    r = _run("--version")
    assert r.exit_code == 0 and __version__ in r.output


def test_assess_writes_three_files(tmp_path):
    out = tmp_path / "out"
    r = _run("assess", str(EXAMPLE_PROFILE), "-o", str(out), *CAT)
    assert r.exit_code == 0, r.output
    assert "Impact tier:  High (9 points)" in r.output
    assert sorted(p.name for p in out.iterdir()) == ["impact-assessment.md", "poam.json", "results.json"]
    assert "plan-of-action-and-milestones" in json.loads((out / "poam.json").read_text())


def test_fail_under_and_fail_on_high(tmp_path):
    r = _run("assess", str(EXAMPLE_PROFILE), "-o", str(tmp_path), *CAT, "--fail-under", "99", "--fail-on-high")
    assert r.exit_code == 1
    assert "below 99.0%" in r.output and "high-risk gap" in r.output


def test_fail_under_passes(tmp_path):
    r = _run("assess", str(EXAMPLE_PROFILE), "-o", str(tmp_path), *CAT, "--fail-under", "1")
    assert r.exit_code == 0


def test_no_gaps_skips_poam(tmp_path, all_implemented):
    prof = tmp_path / "p.yaml"
    prof.write_text(yaml.safe_dump(all_implemented))
    r = _run("assess", str(prof), "-o", str(tmp_path / "o"), *CAT)
    assert r.exit_code == 0
    assert "no POA&M written" in r.output
    assert not (tmp_path / "o" / "poam.json").exists()


def test_profile_errors_listed(tmp_path, base_profile):
    base_profile["practices"] = {"GOVERN 9.1": "implemented", "MAP 1.1": "done"}
    prof = tmp_path / "p.yaml"
    prof.write_text(yaml.safe_dump(base_profile))
    r = _run("assess", str(prof), *CAT)
    assert r.exit_code == 1
    assert "GOVERN 9.1" in r.output and "MAP 1.1.status" in r.output


def test_bad_catalog(tmp_path):
    r = _run("assess", str(EXAMPLE_PROFILE), "--catalog", str(tmp_path / "x.json"))
    assert r.exit_code == 1 and "catalog not found" in r.output


def test_partial_catalog_flag(tmp_path):
    data = json.loads(SYNTHETIC_CATALOG.read_text())
    data["functions"] = data["functions"][:1]
    cat = tmp_path / "govern-only.json"
    cat.write_text(json.dumps(data))
    assert _run("catalog", "--catalog", str(cat)).exit_code == 1
    r = _run("catalog", "--catalog", str(cat), "--allow-partial-catalog")
    assert r.exit_code == 0 and "total    6 categories, 19 subcategories" in r.output


def test_tier_command():
    r = _run("tier", str(EXAMPLE_PROFILE))
    assert r.exit_code == 0
    assert "Benefits Eligibility Assistant: High (9 points)" in r.output


def test_tier_override_shown(tmp_path, base_profile):
    base_profile["impact_factors"].update(decision_role="determinative", affects_rights_or_safety=True)
    prof = tmp_path / "p.yaml"
    prof.write_text(yaml.safe_dump(base_profile))
    assert "always High" in _run("tier", str(prof)).output


def test_assess_with_bundled_catalog(tmp_path):
    r = _run("assess", str(EXAMPLE_PROFILE), "-o", str(tmp_path))
    assert r.exit_code == 0, r.output
    assert "Overall:      50.0%" in r.output


def test_bundled_catalog_command():
    r = _run("catalog")
    assert r.exit_code == 0
    assert "NIST AI 100-1" in r.output and "outcome text: summary" in r.output


def test_catalog_command():
    r = _run("catalog", *CAT)
    assert r.exit_code == 0
    assert "MEASURE  4 categories, 22 subcategories" in r.output
    assert "total    19 categories, 72 subcategories" in r.output
