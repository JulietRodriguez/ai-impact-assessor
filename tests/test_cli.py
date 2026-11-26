import json
import re
import subprocess
import sys

import yaml
from click.testing import CliRunner

from ai_impact_assessor import __version__
from ai_impact_assessor.cli import cli

from .conftest import BASE, CHATBOT, RESUME, ROOT, SYNTHETIC_CATALOG


def _run(*args):
    return CliRunner().invoke(cli, [str(a) for a in args])


def test_version_matches_pyproject():
    r = _run("--version")
    assert r.exit_code == 0 and __version__ in r.output
    assert f'\nversion = "{__version__}"\n' in (ROOT / "pyproject.toml").read_text()


def test_assess_writes_all_outputs(tmp_path):
    r = _run("assess", CHATBOT, "-o", tmp_path)
    assert r.exit_code == 0, r.output
    assert "Impact level: Moderate (rules M2, M3, M4)" in r.output and "GenAI risks:  8 of 12" in r.output
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "gaps-poam-generator.json",
        "impact-assessment.md",
        "poam.oscal.json",
        "results.json",
    ]
    assert "plan-of-action-and-milestones" in json.loads((tmp_path / "poam.oscal.json").read_text())


def test_gate_fails_on_missing_outcomes_for_high_impact(tmp_path):
    r = _run("assess", RESUME, "-o", tmp_path, "--fail-on-missing")
    assert r.exit_code == 1
    assert "FAIL: 28 outcome(s) missing on a High impact system: GOVERN 1.7" in r.output
    assert _run("assess", RESUME, "-o", tmp_path).exit_code == 0  # without the flag, report only
    assert _run("assess", CHATBOT, "-o", tmp_path, "--fail-on-missing").exit_code == 0  # Moderate: gate passes


def test_fail_under(tmp_path):
    r = _run("assess", CHATBOT, "-o", tmp_path, "--fail-under", "95")
    assert r.exit_code == 1 and "coverage 87.9% is below 95.0%" in r.output
    assert _run("assess", CHATBOT, "-o", tmp_path, "--fail-under", "80").exit_code == 0


def test_no_gaps_writes_no_poam(tmp_path, catalog):
    data = dict(BASE)
    data["assessment"] = {
        "assessed_on": "2026-11-26",
        "assessor": "T",
        "subcategories": {s: {"status": "met", "evidence": ["E"]} for s in catalog.subcategories},
    }
    path = tmp_path / "p.yaml"
    path.write_text(yaml.safe_dump(data))
    out = tmp_path / "out"
    r = _run("assess", path, "-o", out, "--catalog", SYNTHETIC_CATALOG)
    assert r.exit_code == 0 and "no POA&M written" in r.output and not (out / "poam.oscal.json").exists()


def test_invalid_profile_exits_2_with_every_error(tmp_path):
    data = dict(BASE, system={**BASE["system"], "ai_type": "magic"})
    data["assessment"] = {
        "assessed_on": "2026-11-26",
        "assessor": "T",
        "subcategories": {"GOVERN 1.1": {"status": "done"}},
    }
    path = tmp_path / "bad.yaml"
    path.write_text(yaml.safe_dump(data))
    r = _run("assess", path, "-o", tmp_path / "o")
    assert r.exit_code == 2 and "2 error(s)" in r.output
    v = _run("validate", path, RESUME)
    assert v.exit_code == 2 and f"ok: {RESUME}" in v.output and "system.ai_type" in v.output


def test_validate_samples():
    r = _run("validate", RESUME, CHATBOT)
    assert r.exit_code == 0 and r.output.count("ok:") == 2


def test_impact_command():
    r = _run("impact", RESUME)
    assert r.exit_code == 0
    assert r.output.startswith("Applicant Ranking Model (SYNTHETIC): High")
    assert (
        "H1 (High): decision 'Reject applications scoring below the cutoff': principal basis, material effect"
        in r.output
    )


def test_catalog_command_shows_counts_and_source():
    r = _run("catalog")
    assert r.exit_code == 0
    assert "outcome text: verbatim" in r.output and "7576edb5" in r.output
    assert "total    4 functions, 19 categories, 72 subcategories" in r.output
    assert re.search(r"GOVERN\s+6 categories, 19 subcategories", r.output)


def test_bad_catalog_exits_2(tmp_path):
    bad = tmp_path / "c.json"
    bad.write_text("{}")
    r = _run("catalog", "--catalog", bad)
    assert r.exit_code == 2 and "catalog" in r.output


def test_schema_command_prints_the_schema():
    r = _run("schema")
    assert r.exit_code == 0 and json.loads(r.output)["title"].startswith("AI system profile")


def test_module_entry_point(tmp_path):
    out = subprocess.run([sys.executable, "-m", "ai_impact_assessor.cli", "--version"], capture_output=True, text=True)
    assert out.returncode == 0 and __version__ in out.stdout
