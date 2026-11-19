from ai_impact_assessor.assess import assess
from ai_impact_assessor.profile import load_profile, parse_profile

from .conftest import EXAMPLE_PROFILE


def _run(profile_dict, catalog):
    return assess(parse_profile(profile_dict, known_ids=set(catalog.subcategories)), catalog)


def test_everything_implemented(all_implemented, catalog):
    a = _run(all_implemented, catalog)
    assert a.overall == 100.0
    assert a.gaps == []
    assert [s.function for s in a.scores] == ["GOVERN", "MAP", "MEASURE", "MANAGE"]
    assert all(s.percent == 100.0 for s in a.scores)


def test_nothing_assessed_is_all_gaps(base_profile, catalog):
    a = _run(base_profile, catalog)
    assert a.overall == 0.0
    assert len(a.gaps) == 72
    assert {g.status for g in a.gaps} == {"not_assessed"}
    assert a.impact.tier == "Low"
    assert a.gap_counts() == {"high": 0, "moderate": 0, "low": 72}


def test_implemented_without_evidence_scores_partial(all_implemented, catalog):
    all_implemented["practices"]["MAP 1.1"] = {"status": "implemented"}
    a = _run(all_implemented, catalog)
    (gap,) = a.gaps
    assert gap.status == "partial"
    assert "no evidence" in gap.reason
    assert any("MAP 1.1" in w and "no evidence" in w for w in a.warnings)
    map_score = next(s for s in a.scores if s.function == "MAP")
    assert map_score.percent == round(100 * 17.5 / 18, 1)


def test_not_applicable_excluded_and_needs_reason(all_implemented, catalog):
    all_implemented["practices"]["MEASURE 2.2"] = {"status": "not_applicable", "notes": "No human subjects"}
    all_implemented["practices"]["MEASURE 2.12"] = {"status": "not_applicable"}
    a = _run(all_implemented, catalog)
    measure = next(s for s in a.scores if s.function == "MEASURE")
    assert measure.applicable == 20
    assert measure.percent == 100.0
    assert [p.id for p in a.not_applicable] == ["MEASURE 2.2", "MEASURE 2.12"]
    assert any("MEASURE 2.12" in w and "justification" in w for w in a.warnings)
    assert not any("MEASURE 2.2" in w for w in a.warnings)


def test_govern_cannot_be_not_applicable(all_implemented, catalog):
    all_implemented["practices"]["GOVERN 6.1"] = {"status": "not_applicable", "notes": "No vendors"}
    a = _run(all_implemented, catalog)
    (gap,) = a.gaps
    assert gap.subcategory.id == "GOVERN 6.1"
    assert gap.status == "not_assessed"
    assert any("organization-wide" in w for w in a.warnings)


def test_risk_matrix_follows_impact_tier(all_implemented, catalog):
    all_implemented["practices"]["MAP 2.1"] = "partial"
    all_implemented["practices"]["MAP 2.2"] = "not_implemented"
    low = _run(all_implemented, catalog)
    assert {g.subcategory.id: g.risk for g in low.gaps} == {"MAP 2.1": "low", "MAP 2.2": "low"}

    all_implemented["impact_factors"].update(decision_role="determinative", affects_rights_or_safety=True)
    high = _run(all_implemented, catalog)
    assert high.impact.tier == "High"
    assert {g.subcategory.id: g.risk for g in high.gaps} == {"MAP 2.1": "moderate", "MAP 2.2": "high"}

    all_implemented["impact_factors"].update(
        decision_role="none",
        affects_rights_or_safety=False,
        data_sensitivity="sensitive_pii",
        population_scale="public",
    )
    mod = _run(all_implemented, catalog)
    assert mod.impact.tier == "Moderate"
    assert {g.subcategory.id: g.risk for g in mod.gaps} == {"MAP 2.1": "low", "MAP 2.2": "moderate"}


def test_gaps_sorted_by_risk_then_function_then_number(all_implemented, catalog):
    all_implemented["impact_factors"].update(decision_role="determinative", affects_rights_or_safety=True)
    for sid, st in {
        "MANAGE 1.1": "not_implemented",
        "MEASURE 2.10": "planned",
        "MEASURE 2.2": "planned",
        "GOVERN 2.1": "partial",
    }.items():
        all_implemented["practices"][sid] = st
    a = _run(all_implemented, catalog)
    assert [g.subcategory.id for g in a.gaps] == ["MEASURE 2.2", "MEASURE 2.10", "MANAGE 1.1", "GOVERN 2.1"]


def test_status_reasons_use_notes(all_implemented, catalog):
    all_implemented["practices"]["MAP 3.2"] = {"status": "planned", "notes": "Budget request filed"}
    all_implemented["practices"]["MAP 3.3"] = "not_implemented"
    a = _run(all_implemented, catalog)
    reasons = {g.subcategory.id: g.reason for g in a.gaps}
    assert reasons == {"MAP 3.2": "Budget request filed", "MAP 3.3": "Not implemented."}


def test_example_profile_end_to_end(catalog):
    a = assess(load_profile(EXAMPLE_PROFILE, known_ids=set(catalog.subcategories)), catalog)
    assert a.impact.tier == "High"
    assert a.impact.points == 9
    assert 0 < a.overall < 100
    assert len(a.not_applicable) == 2
    assert a.gap_counts()["high"] > 0
    assert any("GOVERN 3.2" in w for w in a.warnings)
