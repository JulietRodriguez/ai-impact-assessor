"""Impact level (High / Moderate / Low): written rules a reviewer can apply by hand.

The level is the highest one whose rule matches. The report lists every rule that matched and the
profile facts that triggered it, so a reviewer can check the result or argue with it.

High
  H1  The AI's output is the principal basis for a decision with a legal, material, binding or
      significant effect on people.
  H2  The AI's output is the principal basis for, or contributes to, a decision that affects
      someone's health or safety.
Moderate
  M1  The AI's output contributes to (but is not the principal basis for) a decision with a
      legal, material, binding or significant effect on people.
  M2  The system uses personal data: a data source is PII or sensitive PII.
  M3  The system is generative and external-facing, or publishes its output without a person
      reviewing each item.
  M4  The system affects the public at large.
Low
  L1  None of the rules above match.

Human oversight never lowers the level. A person in the loop is a control on a high-impact
system, not a reason it isn't one.

Relationship to federal policy: rule H1 follows the structure of "high-impact AI" in OMB
Memorandum M-25-21 (April 3, 2025), Appendix, Section 5: AI whose output "serves as a principal
basis for decisions or actions with legal, material, binding, or significant effect on" rights,
access to programs and services, health and safety, critical infrastructure, or strategic assets.
M-25-21 Section 4(a) also says a high-impact determination is possible "whether there is or is
not human oversight." This tool does not make that federal determination: M-25-21 applies to
federal agencies, lists purposes presumed to be high-impact, and leaves the determination to the
agency. A High result here means "treat it like one and check."
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .profile import Profile

SIGNIFICANT_EFFECTS = ("legal", "material", "binding", "significant")
LEVEL_ORDER = {"High": 0, "Moderate": 1, "Low": 2}

RULES = {
    "H1": (
        "High",
        "AI output is the principal basis for a decision with a legal, material, binding or significant "
        "effect on people.",
    ),
    "H2": (
        "High",
        "AI output is the principal basis for, or contributes to, a decision that affects health or safety.",
    ),
    "M1": (
        "Moderate",
        "AI output contributes to a decision with a legal, material, binding or significant effect on people.",
    ),
    "M2": ("Moderate", "The system uses personal data (PII or sensitive PII)."),
    "M3": ("Moderate", "Generative system that is external-facing or publishes output without per-item review."),
    "M4": ("Moderate", "The system affects the public at large."),
    "L1": ("Low", "None of the High or Moderate rules match."),
}

M25_21 = {
    "citation": (
        "OMB Memorandum M-25-21, Accelerating Federal Use of AI through Innovation, Governance, "
        "and Public Trust (April 3, 2025)"
    ),
    "url": (
        "https://www.whitehouse.gov/wp-content/uploads/2025/02/"
        "M-25-21-Accelerating-Federal-Use-of-AI-through-Innovation-Governance-and-Public-Trust.pdf"
    ),
    "definition_section": "Appendix, Section 5 (definition of high-impact AI)",
    "oversight_section": "Section 4(a): a high-impact determination is possible with or without human oversight",
}


@dataclass(frozen=True)
class RuleMatch:
    rule: str
    level: str
    text: str
    because: str


@dataclass
class ImpactResult:
    level: str
    matches: list[RuleMatch] = field(default_factory=list)

    @property
    def m25_21_shape(self) -> bool:
        """True when rule H1 matched: the facts have the shape of M-25-21's high-impact definition."""
        return any(m.rule == "H1" for m in self.matches)


def _m(rule: str, because: str) -> RuleMatch:
    level, text = RULES[rule]
    return RuleMatch(rule, level, text, because)


def assess_impact(p: Profile) -> ImpactResult:
    matches: list[RuleMatch] = []
    for d in p.decisions:
        if d.ai_role == "principal_basis" and d.effect in SIGNIFICANT_EFFECTS:
            matches.append(_m("H1", f"decision '{d.description}': principal basis, {d.effect} effect"))
        if d.affects_safety and d.ai_role in ("principal_basis", "contributing"):
            matches.append(_m("H2", f"decision '{d.description}': affects safety, AI is {d.ai_role.replace('_', ' ')}"))
        if d.ai_role == "contributing" and d.effect in SIGNIFICANT_EFFECTS:
            matches.append(_m("M1", f"decision '{d.description}': contributing, {d.effect} effect"))
    personal = [s.name for s in p.data_sources if s.sensitivity in ("pii", "sensitive_pii")]
    if personal:
        matches.append(_m("M2", "personal data in: " + ", ".join(personal)))
    if p.is_generative and p.generative and (p.external_facing or p.generative.publishes_output):
        why = [
            w
            for w, on in (("external-facing", p.external_facing), ("publishes output", p.generative.publishes_output))
            if on
        ]
        matches.append(_m("M3", "generative and " + " and ".join(why)))
    public = [g.group for g in p.affected_people if g.scale == "public"]
    if public:
        matches.append(_m("M4", "affects the public: " + ", ".join(public)))
    if not matches:
        matches.append(_m("L1", "no rule above matched"))
    level = min((m.level for m in matches), key=LEVEL_ORDER.__getitem__)
    return ImpactResult(level=level, matches=matches)
