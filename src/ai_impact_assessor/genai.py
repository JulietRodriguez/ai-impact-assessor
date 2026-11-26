"""Generative AI risks to flag, from NIST AI 600-1 (Generative AI Profile).

The 12 risks and NIST's suggested actions come from ``data/genai_profile.json``, extracted from
the PDF by ``scripts/extract_genai_profile.py``. NIST tags each suggested action with an AI RMF
subcategory and the risks it addresses, so for every flagged risk the report can list the
subcategories NIST points to, and which of them are gaps in this assessment.

Which risks apply is this tool's rule, written out below so a reviewer can check it. Rules use
only facts from the profile. Flagging a risk means "consider it and record how it is managed";
it is not a finding that the risk is present, and this tool doesn't test model outputs.

  GAI-01 CBRN Information or Capabilities     open-ended text or code generation
  GAI-02 Confabulation                        every generative system
  GAI-03 Dangerous, Violent, or Hateful ...   open-ended, or external-facing
  GAI-04 Data Privacy                         personal data in a source, or open-ended and external-facing
  GAI-05 Environmental Impacts                the organization trains or fine-tunes the model
  GAI-06 Harmful Bias and Homogenization      it informs decisions about people, or is external-facing
  GAI-07 Human-AI Configuration               every generative system (people act on its output)
  GAI-08 Information Integrity                external-facing, or publishes output
  GAI-09 Information Security                 every generative system (prompt injection, data leakage)
  GAI-10 Intellectual Property                trains or fine-tunes, or publishes output
  GAI-11 Obscene, Degrading, and/or Abusive   image, audio or video output, or open-ended and external-facing
  GAI-12 Value Chain and Component Integration  a third-party model is used
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from importlib import resources

from .profile import Profile


@lru_cache(maxsize=1)
def genai_profile() -> dict:
    text = resources.files("ai_impact_assessor").joinpath("data", "genai_profile.json").read_text(encoding="utf-8")
    return json.loads(text)


@dataclass
class FlaggedRisk:
    id: str
    name: str
    section: str
    definition: str
    because: str
    subcategories: list[str] = field(default_factory=list)  # subcategories with a NIST action tagged with this risk
    actions: int = 0  # how many NIST suggested actions are tagged with this risk


def _reasons(p: Profile) -> dict[str, str]:
    g = p.generative
    assert g is not None
    text_like = bool({"text", "code"} & set(g.modalities))
    media = sorted({"image", "audio", "video"} & set(g.modalities))
    personal = [s.name for s in p.data_sources if s.sensitivity in ("pii", "sensitive_pii")]
    about_people = [d for d in p.decisions if d.ai_role != "informational"]
    r: dict[str, str] = {}
    if g.open_ended and text_like:
        r["GAI-01"] = "open-ended text or code generation"
    r["GAI-02"] = "every generative system can produce confident but false output"
    if g.open_ended or p.external_facing:
        r["GAI-03"] = " and ".join(
            x for x, on in (("open-ended", g.open_ended), ("external-facing", p.external_facing)) if on
        )
    if personal:
        r["GAI-04"] = "personal data in: " + ", ".join(personal)
    elif g.open_ended and p.external_facing:
        r["GAI-04"] = "open-ended and external-facing: users can enter personal data"
    if g.trains_or_fine_tunes:
        r["GAI-05"] = "the organization trains or fine-tunes the model"
    if about_people or p.external_facing:
        r["GAI-06"] = "informs decisions about people" if about_people else "external-facing"
    r["GAI-07"] = "people read and act on the system's output"
    if p.external_facing or g.publishes_output:
        r["GAI-08"] = " and ".join(
            x for x, on in (("external-facing", p.external_facing), ("publishes output", g.publishes_output)) if on
        )
    r["GAI-09"] = "every generative system is exposed to prompt injection and data leakage"
    if g.trains_or_fine_tunes or g.publishes_output:
        r["GAI-10"] = " and ".join(
            x
            for x, on in (("trains or fine-tunes", g.trains_or_fine_tunes), ("publishes output", g.publishes_output))
            if on
        )
    if media:
        r["GAI-11"] = "generates " + ", ".join(media)
    elif g.open_ended and p.external_facing:
        r["GAI-11"] = "open-ended and external-facing"
    if p.third_party_models:
        r["GAI-12"] = "third-party model: " + ", ".join(f"{m.name} ({m.provider})" for m in p.third_party_models)
    return r


def flag_risks(p: Profile) -> list[FlaggedRisk]:
    """Risks to consider for a generative system; an empty list for predictive systems."""
    if not p.is_generative or p.generative is None:
        return []
    data = genai_profile()
    reasons = _reasons(p)
    out = []
    for risk in data["risks"]:
        if risk["id"] not in reasons:
            continue
        tagged = [a for a in data["actions"] if risk["name"] in a["risks"]]
        subs = sorted({a["subcategory"] for a in tagged}, key=_sub_key)
        out.append(
            FlaggedRisk(
                id=risk["id"],
                name=risk["name"],
                section=risk["section"],
                definition=risk["definition"],
                because=reasons[risk["id"]],
                subcategories=subs,
                actions=len(tagged),
            )
        )
    return out


def _sub_key(sid: str) -> tuple[int, int, int]:
    func, num = sid.split(" ")
    cat, sub = num.split(".")
    return ("GOVERN", "MAP", "MEASURE", "MANAGE").index(func), int(cat), int(sub)
