import copy
from pathlib import Path

import pytest

from ai_impact_assessor.catalog import load_catalog
from ai_impact_assessor.profile import parse_profile

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"
SYNTHETIC_CATALOG = FIXTURES / "synthetic_catalog.json"
SAMPLES = ROOT / "samples"
RESUME = SAMPLES / "resume-screener" / "profile.yaml"
CHATBOT = SAMPLES / "genai-chatbot" / "profile.yaml"

# A minimal valid predictive profile (SYNTHETIC). Tests copy and change it.
BASE = {
    "schema_version": 2,
    "system": {
        "id": "TEST-1",
        "name": "Test System",
        "owner": "Test Owner",
        "purpose": "Sorts internal tickets by topic.",
        "lifecycle_stage": "development",
        "ai_type": "predictive",
        "model_type": "logistic regression",
        "external_facing": False,
    },
    "data_sources": [{"name": "Tickets", "description": "Internal tickets", "sensitivity": "internal"}],
    "affected_people": [],
    "decisions": [],
    "human_oversight": [{"point": "Agent reviews the topic", "type": "in_the_loop", "can_override": True}],
    "assessment": {"assessed_on": "2026-11-26", "assessor": "Tester", "subcategories": {}},
}

GENERATIVE = {"modalities": ["text"], "open_ended": False, "trains_or_fine_tunes": False, "publishes_output": False}


@pytest.fixture
def catalog():
    return load_catalog(SYNTHETIC_CATALOG)


@pytest.fixture
def real_catalog():
    return load_catalog()


@pytest.fixture
def base():
    return copy.deepcopy(BASE)


@pytest.fixture
def make(catalog):
    """Build a Profile from BASE plus overrides: make(system={...}, decisions=[...], all_status='met')."""

    def _make(all_status: str | None = None, evidence: bool = True, generative: dict | None = None, **sections):
        data = copy.deepcopy(BASE)
        for key, value in sections.items():
            if isinstance(value, dict) and isinstance(data.get(key), dict):
                data[key].update(value)
            else:
                data[key] = value
        if generative is not None:
            data["system"]["ai_type"] = "generative"
            data["generative"] = generative
        if all_status:
            subs = {}
            for sid in catalog.subcategories:
                entry = {"status": all_status}
                if evidence:
                    entry["evidence"] = [f"Evidence for {sid}"]
                subs[sid] = entry
            data["assessment"]["subcategories"] = subs
        return parse_profile(data, known_ids=set(catalog.subcategories))

    return _make
