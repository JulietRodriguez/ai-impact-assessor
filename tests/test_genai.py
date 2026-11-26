from ai_impact_assessor.assess import assess
from ai_impact_assessor.genai import flag_risks, genai_profile

from .conftest import GENERATIVE


def ids(risks):
    return [r.id for r in risks]


def test_predictive_systems_flag_nothing(make):
    assert flag_risks(make()) == []


def test_minimal_internal_generative_system(make):
    # Always flagged for generative: confabulation, human-AI configuration, information security.
    assert ids(flag_risks(make(generative=dict(GENERATIVE)))) == ["GAI-02", "GAI-07", "GAI-09"]


def test_everything_flagged_for_an_open_ended_public_media_model(make):
    p = make(
        generative={
            "modalities": ["text", "image"],
            "open_ended": True,
            "trains_or_fine_tunes": True,
            "publishes_output": True,
        },
        system={"external_facing": True},
        data_sources=[{"name": "Chats", "description": "x", "sensitivity": "pii"}],
        third_party_models=[{"name": "base", "provider": "Vendor", "kind": "open_source"}],
    )
    risks = flag_risks(p)
    assert ids(risks) == [f"GAI-{n:02d}" for n in range(1, 13)]
    because = {r.id: r.because for r in risks}
    assert because["GAI-04"] == "personal data in: Chats"
    assert because["GAI-11"] == "generates image"
    assert because["GAI-12"] == "third-party model: base (Vendor)"
    assert because["GAI-10"] == "trains or fine-tunes and publishes output"


def test_rule_edges(make):
    open_public = make(generative={**GENERATIVE, "open_ended": True}, system={"external_facing": True})
    because = {r.id: r.because for r in flag_risks(open_public)}
    assert because["GAI-04"].startswith("open-ended and external-facing")
    assert because["GAI-11"] == "open-ended and external-facing"
    assert because["GAI-06"] == "external-facing"
    code_only = make(generative={**GENERATIVE, "modalities": ["image"], "open_ended": True})
    assert "GAI-01" not in ids(flag_risks(code_only))  # CBRN rule needs text or code output
    deciding = make(
        generative=dict(GENERATIVE),
        decisions=[
            {"description": "Draft a letter", "ai_role": "contributing", "effect": "minor", "affects_safety": False}
        ],
    )
    assert {r.id: r.because for r in flag_risks(deciding)}["GAI-06"] == "informs decisions about people"


def test_flagged_risks_point_at_nist_tagged_subcategories(make, catalog):
    p = make(generative=dict(GENERATIVE))
    risks = {r.id: r for r in flag_risks(p)}
    actions = [a for a in genai_profile()["actions"] if "Confabulation" in a["risks"]]
    assert risks["GAI-02"].actions == len(actions)
    assert risks["GAI-02"].subcategories == sorted(
        {a["subcategory"] for a in actions},
        key=lambda s: (["GOVERN", "MAP", "MEASURE", "MANAGE"].index(s.split()[0]), *map(int, s.split()[1].split("."))),
    )
    assert set(risks["GAI-02"].subcategories) <= set(catalog.subcategories)
    assert len(assess(p, catalog).genai_risks) == 3
