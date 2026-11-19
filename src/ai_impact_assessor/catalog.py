"""Load and check the NIST AI RMF 1.0 Core catalog.

The catalog is a JSON file produced by ``scripts/extract_ai_rmf.py`` from NIST AI 100-1
(Tables 1-4). Its shape:

    {
      "source": {"title": ..., "identifier": "NIST AI 100-1", "version": "1.0", "sha256": ...},
      "functions": [
        {"id": "GOVERN", "categories": [
            {"id": "GOVERN 1", "text": ..., "subcategories": [{"id": "GOVERN 1.1", "text": ...}, ...]},
        ]},
      ]
    }

``load_catalog(strict=True)`` also checks the published counts of the AI RMF 1.0 Core
(4 functions, 19 categories, 72 subcategories). Test fixtures load with ``strict=False``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

FUNCTIONS = ("GOVERN", "MAP", "MEASURE", "MANAGE")

# Published structure of the AI RMF 1.0 Core (NIST AI 100-1, Tables 1-4):
# function -> (categories, subcategories)
EXPECTED_COUNTS = {
    "GOVERN": (6, 19),
    "MAP": (5, 18),
    "MEASURE": (4, 22),
    "MANAGE": (4, 13),
}

CATEGORY_RE = re.compile(r"^(GOVERN|MAP|MEASURE|MANAGE) (\d+)$")
SUBCATEGORY_RE = re.compile(r"^(GOVERN|MAP|MEASURE|MANAGE) (\d+)\.(\d+)$")

DEFAULT_CATALOG = "ai_rmf_core.json"


class CatalogError(ValueError):
    """The catalog file is missing or malformed."""


@dataclass(frozen=True)
class Subcategory:
    id: str
    text: str
    function: str
    category: str


@dataclass
class Catalog:
    source: dict
    functions: dict[str, list[dict]] = field(default_factory=dict)
    subcategories: dict[str, Subcategory] = field(default_factory=dict)

    def by_function(self, function: str) -> list[Subcategory]:
        return [s for s in self.subcategories.values() if s.function == function]

    @property
    def category_count(self) -> int:
        return sum(len(cats) for cats in self.functions.values())


def _check_ids(func_id: str, cat: dict) -> None:
    m = CATEGORY_RE.match(cat.get("id", ""))
    if not m or m.group(1) != func_id:
        raise CatalogError(f"bad category id {cat.get('id')!r} under {func_id}")
    for sub in cat.get("subcategories", []):
        sm = SUBCATEGORY_RE.match(sub.get("id", ""))
        if not sm or sm.group(1) != func_id or sm.group(2) != m.group(2):
            raise CatalogError(f"bad subcategory id {sub.get('id')!r} under {cat['id']}")
        if not str(sub.get("text", "")).strip():
            raise CatalogError(f"{sub['id']} has no text")


def parse_catalog(data: dict, strict: bool = True) -> Catalog:
    if not isinstance(data, dict) or "functions" not in data:
        raise CatalogError("catalog must be an object with a 'functions' list")
    cat_obj = Catalog(source=data.get("source", {}))
    for func in data["functions"]:
        fid = func.get("id")
        if fid not in FUNCTIONS:
            raise CatalogError(f"unknown function {fid!r}")
        if fid in cat_obj.functions:
            raise CatalogError(f"duplicate function {fid}")
        cats = func.get("categories", [])
        for cat in cats:
            _check_ids(fid, cat)
            for sub in cat.get("subcategories", []):
                if sub["id"] in cat_obj.subcategories:
                    raise CatalogError(f"duplicate subcategory {sub['id']}")
                cat_obj.subcategories[sub["id"]] = Subcategory(
                    id=sub["id"], text=" ".join(sub["text"].split()), function=fid, category=cat["id"]
                )
        cat_obj.functions[fid] = cats

    if strict:
        problems = check_counts(cat_obj)
        if problems:
            raise CatalogError("catalog does not match the AI RMF 1.0 Core: " + "; ".join(problems))
    return cat_obj


def check_counts(catalog: Catalog) -> list[str]:
    """Compare category/subcategory counts with the published AI RMF 1.0 Core."""
    problems = []
    for fid, (n_cat, n_sub) in EXPECTED_COUNTS.items():
        cats = catalog.functions.get(fid, [])
        subs = sum(len(c.get("subcategories", [])) for c in cats)
        if len(cats) != n_cat:
            problems.append(f"{fid} has {len(cats)} categories, expected {n_cat}")
        if subs != n_sub:
            problems.append(f"{fid} has {subs} subcategories, expected {n_sub}")
    return problems


def load_catalog(path: str | Path | None = None, strict: bool = True) -> Catalog:
    """Load a catalog file, or the bundled one when ``path`` is None."""
    if path is None:
        bundled = resources.files("ai_impact_assessor").joinpath("data", DEFAULT_CATALOG)
        if not bundled.is_file():
            raise CatalogError(
                "no AI RMF catalog bundled yet. Generate it from NIST AI 100-1 with "
                "'python scripts/extract_ai_rmf.py NIST.AI.100-1.pdf', or pass --catalog."
            )
        text = bundled.read_text(encoding="utf-8")
    else:
        p = Path(path)
        if not p.is_file():
            raise CatalogError(f"catalog not found: {p}")
        text = p.read_text(encoding="utf-8")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise CatalogError(f"catalog is not valid JSON: {exc}") from exc
    return parse_catalog(data, strict=strict)
