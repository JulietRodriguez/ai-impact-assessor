import pytest

from ai_impact_assessor.impact import assess_impact
from ai_impact_assessor.profile import ImpactFactors


def _f(**kw):
    base = dict(
        decision_role="none",
        affects_rights_or_safety=False,
        human_oversight="in_the_loop",
        data_sensitivity="public",
        population_scale="individual",
        generative=False,
        external_facing=False,
    )
    base.update(kw)
    return ImpactFactors(**base)


def test_lowest_possible():
    r = assess_impact(_f())
    assert (r.tier, r.points) == ("Low", 0)
    assert len(r.factors) == 7


def test_highest_possible():
    r = assess_impact(
        _f(
            decision_role="determinative",
            affects_rights_or_safety=True,
            human_oversight="none",
            data_sensitivity="sensitive_pii",
            population_scale="public",
            generative=True,
            external_facing=True,
        )
    )
    assert (r.tier, r.points) == ("High", 14)
    assert r.override == ""


@pytest.mark.parametrize(
    "kw, points, tier",
    [
        (dict(data_sensitivity="pii", population_scale="organization", generative=True), 3, "Low"),
        (
            dict(data_sensitivity="pii", population_scale="organization", generative=True, external_facing=True),
            4,
            "Moderate",
        ),
        (
            dict(affects_rights_or_safety=True, human_oversight="on_the_loop", data_sensitivity="sensitive_pii"),
            6,
            "Moderate",
        ),
        (
            dict(
                affects_rights_or_safety=True,
                decision_role="assistive",
                human_oversight="on_the_loop",
                data_sensitivity="sensitive_pii",
            ),
            7,
            "High",
        ),
    ],
)
def test_thresholds(kw, points, tier):
    r = assess_impact(_f(**kw))
    assert (r.points, r.tier) == (points, tier)


def test_determinative_rights_override():
    r = assess_impact(_f(decision_role="determinative", affects_rights_or_safety=True))
    assert r.points == 6
    assert r.tier == "High"
    assert "always High" in r.override


def test_factor_rows_explain_points():
    r = assess_impact(_f(generative=True))
    assert ("generative", "true", 1) in r.factors
    assert ("external_facing", "false", 0) in r.factors
