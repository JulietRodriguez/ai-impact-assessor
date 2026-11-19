import copy
from pathlib import Path

import pytest

from ai_impact_assessor.catalog import load_catalog

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"
SYNTHETIC_CATALOG = FIXTURES / "synthetic_catalog.json"
EXAMPLE_PROFILE = ROOT / "examples" / "benefits-assistant.yaml"

BASE_PROFILE = {
    "system": {
        "id": "TEST-1",
        "name": "Test System",
        "owner": "Test Owner",
        "lifecycle_stage": "development",
        "model_source": "in_house",
    },
    "impact_factors": {
        "decision_role": "none",
        "affects_rights_or_safety": False,
        "human_oversight": "in_the_loop",
        "data_sensitivity": "internal",
        "population_scale": "team",
        "generative": False,
        "external_facing": False,
    },
    "practices": {},
}


@pytest.fixture
def catalog():
    return load_catalog(SYNTHETIC_CATALOG)


@pytest.fixture
def base_profile():
    return copy.deepcopy(BASE_PROFILE)


@pytest.fixture
def all_implemented(catalog, base_profile):
    base_profile["practices"] = {
        sid: {"status": "implemented", "evidence": f"Evidence for {sid}"} for sid in catalog.subcategories
    }
    return base_profile
