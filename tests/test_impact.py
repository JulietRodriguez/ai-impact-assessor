from ai_impact_assessor.impact import RULES, assess_impact

from .conftest import GENERATIVE


def rules(result):
    return [m.rule for m in result.matches]


def test_low_when_nothing_matches(make):
    r = assess_impact(make())
    assert r.level == "Low" and rules(r) == ["L1"] and not r.m25_21_shape


def test_principal_basis_with_significant_effect_is_high(make):
    for effect in ("legal", "material", "binding", "significant"):
        p = make(
            decisions=[{"description": "Deny", "ai_role": "principal_basis", "effect": effect, "affects_safety": False}]
        )
        r = assess_impact(p)
        assert r.level == "High" and "H1" in rules(r) and r.m25_21_shape


def test_principal_basis_with_minor_effect_is_not_high(make):
    p = make(
        decisions=[{"description": "Tag", "ai_role": "principal_basis", "effect": "minor", "affects_safety": False}]
    )
    assert assess_impact(p).level == "Low"


def test_safety_is_high_when_ai_contributes(make):
    d = {"description": "Triage", "ai_role": "contributing", "effect": "minor", "affects_safety": True}
    assert rules(assess_impact(make(decisions=[d]))) == ["H2"]
    d["ai_role"] = "informational"
    assert assess_impact(make(decisions=[d])).level == "Low"


def test_moderate_rules(make):
    contributing = {"description": "Rank", "ai_role": "contributing", "effect": "significant", "affects_safety": False}
    assert rules(assess_impact(make(decisions=[contributing]))) == ["M1"]
    pii = [{"name": "Resumes", "description": "x", "sensitivity": "sensitive_pii"}]
    assert rules(assess_impact(make(data_sources=pii))) == ["M2"]
    public = [{"group": "Residents", "description": "x", "scale": "public"}]
    assert rules(assess_impact(make(affected_people=public))) == ["M4"]
    gen = make(generative=dict(GENERATIVE), system={"external_facing": True})
    assert rules(assess_impact(gen)) == ["M3"]
    published = make(generative={**GENERATIVE, "publishes_output": True})
    assert "publishes output" in assess_impact(published).matches[0].because
    internal = make(generative=dict(GENERATIVE))
    assert assess_impact(internal).level == "Low"


def test_oversight_never_lowers_the_level(make):
    d = [{"description": "Deny", "ai_role": "principal_basis", "effect": "legal", "affects_safety": False}]
    strong = [{"point": "Two reviewers", "type": "in_the_loop", "can_override": True}]
    assert assess_impact(make(decisions=d, human_oversight=strong)).level == "High"
    assert assess_impact(make(decisions=d, human_oversight=[])).level == "High"


def test_highest_level_wins_and_all_matches_are_listed(make):
    p = make(
        decisions=[{"description": "Deny", "ai_role": "principal_basis", "effect": "legal", "affects_safety": False}],
        data_sources=[{"name": "Forms", "description": "x", "sensitivity": "pii"}],
    )
    r = assess_impact(p)
    assert r.level == "High" and rules(r) == ["H1", "M2"]
    assert "Forms" in r.matches[1].because


def test_every_rule_has_a_level_and_text():
    assert set(RULES) == {"H1", "H2", "M1", "M2", "M3", "M4", "L1"}
    assert {lvl for lvl, _ in RULES.values()} == {"High", "Moderate", "Low"}
