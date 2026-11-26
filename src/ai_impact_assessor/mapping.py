"""AI RMF subcategory -> NIST SP 800-53 Rev. 5 controls.

The mapping in ``data/ai_rmf_to_sp800_53.json`` is the author's own, not NIST's: NIST has not
published an AI RMF to SP 800-53 crosswalk. Every row has a one-line reason, "Partial only" rows
say what the control doesn't cover, and rows with no close control are left empty rather than
stretched. Control titles in ``data/sp800_53_titles.json`` come from NIST's OSCAL catalog
(release 5.2.0), and CI checks every mapped control exists there and isn't withdrawn.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources


@dataclass(frozen=True)
class Mapping:
    subcategory: str
    controls: tuple[str, ...]
    rationale: str

    @property
    def partial(self) -> bool:
        return self.rationale.startswith("Partial only")


def _data(name: str) -> dict:
    return json.loads(resources.files("ai_impact_assessor").joinpath("data", name).read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def mapping_source() -> dict:
    return _data("ai_rmf_to_sp800_53.json")["source"]


@lru_cache(maxsize=1)
def mappings() -> dict[str, Mapping]:
    rows = _data("ai_rmf_to_sp800_53.json")["mappings"]
    return {r["subcategory"]: Mapping(r["subcategory"], tuple(r["controls"]), r["rationale"]) for r in rows}


@lru_cache(maxsize=1)
def control_titles() -> dict[str, str]:
    return _data("sp800_53_titles.json")["titles"]


def display(control: str) -> str:
    """'CA-2.1' -> 'CA-2(1)', the way SP 800-53 writes enhancements."""
    base, _, enh = control.partition(".")
    return f"{base}({enh})" if enh else base


def for_subcategory(sid: str) -> Mapping:
    return mappings().get(sid, Mapping(sid, (), "Not mapped."))
