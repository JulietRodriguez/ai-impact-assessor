from ai_impact_assessor.assess import assess

HIGH = [{"description": "Deny", "ai_role": "principal_basis", "effect": "legal", "affects_safety": False}]


def test_all_met_with_evidence_is_full_coverage(make, catalog):
    a = assess(make(all_status="met"), catalog)
    assert a.overall == 100.0 and a.gaps == [] and a.warnings == []
    assert [f.function for f in a.functions] == ["GOVERN", "MAP", "MEASURE", "MANAGE"]
    assert sum(f.met for f in a.functions) == 72


def test_nothing_recorded_means_every_outcome_is_missing_and_not_assessed(make, catalog):
    a = assess(make(), catalog)
    assert a.overall == 0.0 and len(a.gaps) == 72
    assert all(g.kind == "missing" and g.score.not_assessed for g in a.gaps)


def test_met_without_evidence_counts_as_partial_with_a_warning(make, catalog):
    a = assess(make(all_status="met", evidence=False), catalog)
    assert a.overall == 50.0
    assert all(g.kind == "partial" for g in a.gaps)
    assert len(a.warnings) == 72 and "no evidence" in a.warnings[0]


def test_partial_and_missing_and_basis(make, catalog):
    p = make(
        assessment={
            "assessed_on": "2026-11-26",
            "assessor": "T",
            "subcategories": {
                "MAP 1.1": {"status": "partial", "notes": "Pilot only.", "evidence": ["Doc A"]},
                "MAP 1.2": {"status": "missing", "notes": "Not started.", "owner": "Lead", "due": "2027-01-31"},
                "MAP 1.3": {"status": "met", "evidence": ["Doc B", "Doc C"]},
            },
        }
    )
    a = assess(p, catalog)
    by = {s.subcategory.id: s for s in a.scores}
    assert by["MAP 1.1"].status == "partial" and by["MAP 1.1"].basis == "Pilot only. Evidence: Doc A"
    assert by["MAP 1.2"].basis == "Not started." and not by["MAP 1.2"].not_assessed
    assert by["MAP 1.3"].basis == "Evidence: Doc B; Doc C" and by["MAP 1.3"].points == 1.0


def test_not_applicable_is_excluded_and_needs_a_reason(make, catalog):
    subs = {sid: {"status": "met", "evidence": ["E"]} for sid in catalog.subcategories}
    subs["MEASURE 2.12"] = {"status": "not_applicable", "notes": "Uses a shared, existing cluster."}
    subs["MEASURE 2.2"] = {"status": "not_applicable"}
    a = assess(make(assessment={"assessed_on": "2026-11-26", "assessor": "T", "subcategories": subs}), catalog)
    measure = next(f for f in a.functions if f.function == "MEASURE")
    assert measure.applicable == 20 and measure.not_applicable == 2 and a.overall == 100.0
    assert a.warnings == ["MEASURE 2.2: not_applicable with no reason in notes."]


def test_govern_cannot_be_not_applicable(make, catalog):
    subs = {sid: {"status": "met", "evidence": ["E"]} for sid in catalog.subcategories}
    subs["GOVERN 1.1"] = {"status": "not_applicable", "notes": "We think not."}
    a = assess(make(assessment={"assessed_on": "2026-11-26", "assessor": "T", "subcategories": subs}), catalog)
    assert [g.subcategory.id for g in a.gaps] == ["GOVERN 1.1"] and a.gaps[0].score.not_assessed
    assert "GOVERN outcomes apply organization-wide" in a.warnings[0]


def test_gap_risk_depends_on_impact_level(make, catalog):
    subs = {"MAP 1.1": {"status": "partial"}}
    for decisions, missing_risk, partial_risk in ((HIGH, "high", "moderate"), ([], "low", "low")):
        p = make(decisions=decisions, assessment={"assessed_on": "2026-11-26", "assessor": "T", "subcategories": subs})
        a = assess(p, catalog)
        risks = {g.subcategory.id: g.risk for g in a.gaps}
        assert risks["MAP 1.1"] == partial_risk and risks["MAP 1.2"] == missing_risk
    moderate = make(
        data_sources=[{"name": "F", "description": "x", "sensitivity": "pii"}],
        assessment={"assessed_on": "2026-11-26", "assessor": "T", "subcategories": subs},
    )
    risks = {g.subcategory.id: g.risk for g in assess(moderate, catalog).gaps}
    assert (risks["MAP 1.1"], risks["MAP 1.2"]) == ("low", "moderate")


def test_gaps_sorted_by_risk_then_function_then_id(make, catalog):
    subs = {sid: {"status": "met", "evidence": ["E"]} for sid in catalog.subcategories}
    for sid in ("MANAGE 4.3", "GOVERN 1.10" if "GOVERN 1.10" in subs else "GOVERN 1.7", "MAP 5.2"):
        subs[sid] = {"status": "missing"}
    subs["GOVERN 1.1"] = {"status": "partial"}
    subs["MAP 1.10" if "MAP 1.10" in subs else "MAP 1.6"] = {"status": "missing"}
    a = assess(
        make(decisions=HIGH, assessment={"assessed_on": "2026-11-26", "assessor": "T", "subcategories": subs}), catalog
    )
    order = [g.subcategory.id for g in a.gaps]
    assert order == ["GOVERN 1.7", "MAP 1.6", "MAP 5.2", "MANAGE 4.3", "GOVERN 1.1"]
    assert a.gap_counts() == {"high": 4, "moderate": 1, "low": 0}


def test_gate_fails_only_for_missing_outcomes_on_high_impact(make, catalog):
    assert [g.subcategory.id for g in assess(make(decisions=HIGH), catalog).gate_failures][:2] == [
        "GOVERN 1.1",
        "GOVERN 1.2",
    ]
    assert assess(make(), catalog).gate_failures == []  # Low impact: gaps, but no gate failure
    partial_only = make(decisions=HIGH, all_status="partial")
    assert assess(partial_only, catalog).gate_failures == []


def test_gaps_carry_the_sp800_53_mapping(make, catalog):
    a = assess(make(), catalog)
    by = {g.subcategory.id: g.mapping for g in a.gaps}
    assert by["MANAGE 1.1"].controls == ("CA-6",)
    assert by["MEASURE 2.11"].controls == ()
