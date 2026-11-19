import copy
import json

import pytest

from ai_impact_assessor import catalog as catalog_mod
from ai_impact_assessor.catalog import (
    EXPECTED_COUNTS,
    CatalogError,
    check_counts,
    load_catalog,
    parse_catalog,
)

from .conftest import SYNTHETIC_CATALOG


def _data():
    return json.loads(SYNTHETIC_CATALOG.read_text())


def test_expected_counts_match_published_core():
    assert sum(c for c, _ in EXPECTED_COUNTS.values()) == 19
    assert sum(s for _, s in EXPECTED_COUNTS.values()) == 72


def test_synthetic_catalog_loads_strict(catalog):
    assert len(catalog.subcategories) == 72
    assert catalog.category_count == 19
    assert check_counts(catalog) == []


def test_subcategory_knows_its_function_and_category(catalog):
    sub = catalog.subcategories["MEASURE 2.11"]
    assert sub.function == "MEASURE"
    assert sub.category == "MEASURE 2"
    assert len(catalog.by_function("MANAGE")) == 13


def test_text_whitespace_is_normalized():
    data = _data()
    data["functions"][0]["categories"][0]["subcategories"][0]["text"] = "  two\n  lines  "
    assert parse_catalog(data).subcategories["GOVERN 1.1"].text == "two lines"


def test_strict_rejects_missing_subcategory():
    data = _data()
    data["functions"][1]["categories"][0]["subcategories"].pop()
    with pytest.raises(CatalogError, match="MAP has 17 subcategories, expected 18"):
        parse_catalog(data)
    assert len(parse_catalog(data, strict=False).subcategories) == 71


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda d: d["functions"][0].update(id="GOVERNANCE"), "unknown function"),
        (lambda d: d["functions"][0]["categories"][0].update(id="MAP 1"), "bad category id"),
        (lambda d: d["functions"][0]["categories"][0]["subcategories"][0].update(id="GOVERN 2.1"), "bad subcategory"),
        (lambda d: d["functions"][0]["categories"][0]["subcategories"][0].update(text=" "), "has no text"),
        (lambda d: d["functions"].append(copy.deepcopy(d["functions"][0])), "duplicate function"),
        (
            lambda d: d["functions"][0]["categories"][0]["subcategories"].append(
                copy.deepcopy(d["functions"][0]["categories"][0]["subcategories"][0])
            ),
            "duplicate subcategory",
        ),
    ],
)
def test_malformed_catalogs_are_rejected(mutate, message):
    data = _data()
    mutate(data)
    with pytest.raises(CatalogError, match=message):
        parse_catalog(data, strict=False)


def test_not_an_object():
    with pytest.raises(CatalogError, match="must be an object"):
        parse_catalog([])


def test_load_missing_file(tmp_path):
    with pytest.raises(CatalogError, match="not found"):
        load_catalog(tmp_path / "nope.json")


def test_load_bad_json(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{not json")
    with pytest.raises(CatalogError, match="not valid JSON"):
        load_catalog(p)


def test_bundled_catalog_missing_gives_instructions(monkeypatch, tmp_path):
    monkeypatch.setattr(catalog_mod, "DEFAULT_CATALOG", "does-not-exist.json")
    with pytest.raises(CatalogError, match="extract_ai_rmf.py"):
        load_catalog()


def test_bundled_catalog():
    cat = load_catalog()
    assert cat.source["identifier"] == "NIST AI 100-1"
    assert cat.source["text_type"] in ("summary", "verbatim")
    assert len(cat.subcategories) == 72
    assert cat.category_count == 19


def test_bundled_catalog_has_same_ids_as_fixture(catalog):
    assert list(load_catalog().subcategories) == list(catalog.subcategories)
