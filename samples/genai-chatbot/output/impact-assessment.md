# AI impact assessment: Benefits Help Chat (SYNTHETIC) (CHAT-DEMO)

Assessed 2026-11-26 by Digital Services Manager (SYNTHETIC) against the NIST AI RMF 1.0 Core (NIST AI 100-1), with ai-impact-assessor 0.2.0.

> **What this is.** A structured record of how this AI system's risk management practices line up with the AI RMF 1.0 outcomes, based on the statuses and evidence in the profile. **What it isn't:** a model test, an approval or certification, or a federal high-impact determination. See [Limits](#limits).

## Summary

| | |
|---|---|
| Impact level | **Moderate** (rules: M2, M3, M4) |
| Coverage | 87.9% of applicable outcomes (met = 1, partial = 0.5) |
| Gaps | 14: 0 high, 3 moderate, 11 low risk |
| Generative AI risks to consider | 8 of 12 (NIST AI 600-1) |
| CI gate | pass (no missing outcomes on a High impact system) |
| Warnings | 1 |

## System

| | |
|---|---|
| Purpose | Answers the public's questions about a fictional benefits program using the program's published pages. It does not decide eligibility. |
| Owner | Example Digital Services Office (SYNTHETIC) |
| Lifecycle stage | deployment |
| AI type | generative |
| Model type | Large language model behind a vendor API, with retrieval over the program's public web pages |
| External-facing | yes |

**Data sources**

| Source | Sensitivity | Description |
|---|---|---|
| Program web pages | public | Published program guidance used for retrieval |
| Chat transcripts | pii | Questions and answers, kept 30 days for quality review |

**People affected**

| Group | Scale | Description |
|---|---|---|
| Members of the public | public | Anyone using the program's website |

**Decisions made or supported**

| Decision | AI's role | Effect | Affects safety |
|---|---|---|---|
| Explain eligibility rules and point to the application | informational | minor | no |

**Human oversight**

| Oversight point | Type | Can override |
|---|---|---|
| Weekly review of a sample of transcripts by program staff | after the fact | no |
| Hand-off to a live agent on request | on the loop | yes |

**Third-party models**

| Model | Provider | Kind | Version |
|---|---|---|---|
| example-chat-model | Example AI Vendor (SYNTHETIC) | foundation api | 2026-09 |

## Impact level

**Moderate.** The level is the highest one whose rule matched. Human oversight never lowers it.

| Rule | Level | Rule text | Matched because |
|---|---|---|---|
| M2 | Moderate | The system uses personal data (PII or sensitive PII). | personal data in: Chat transcripts |
| M3 | Moderate | Generative system that is external-facing or publishes output without per-item review. | generative and external-facing |
| M4 | Moderate | The system affects the public at large. | affects the public: Members of the public |

Federal context: rule H1 follows the structure of "high-impact AI" in OMB Memorandum M-25-21, Accelerating Federal Use of AI through Innovation, Governance, and Public Trust (April 3, 2025), Appendix, Section 5 (definition of high-impact AI); the memo also says a determination is possible with or without human oversight (Section 4(a)). This tool doesn't make the determination.

<details><summary>All impact rules</summary>

- **H1** (High): AI output is the principal basis for a decision with a legal, material, binding or significant effect on people.
- **H2** (High): AI output is the principal basis for, or contributes to, a decision that affects health or safety.
- **M1** (Moderate): AI output contributes to a decision with a legal, material, binding or significant effect on people.
- **M2** (Moderate): The system uses personal data (PII or sensitive PII).
- **M3** (Moderate): Generative system that is external-facing or publishes output without per-item review.
- **M4** (Moderate): The system affects the public at large.
- **L1** (Low): None of the High or Moderate rules match.

</details>

## Generative AI risks (NIST AI 600-1)

Risks to consider for this system under this tool's flagging rules, with the AI RMF subcategories NIST AI 600-1 tags with suggested actions for each risk. Flagged means "consider and record how it is managed", not "found present": this tool doesn't test outputs.

| Risk | Why flagged | NIST-tagged subcategories that are gaps here |
|---|---|---|
| GAI-02 Confabulation (§2.2) | every generative system can produce confident but false output | 4 of 14: MEASURE 2.5, MEASURE 3.2, MEASURE 4.2, MANAGE 3.2 |
| GAI-03 Dangerous, Violent, or Hateful Content (§2.3) | external-facing | 6 of 18: MAP 4.1, MEASURE 2.5, MEASURE 2.7, MEASURE 2.11, MANAGE 3.2, MANAGE 4.2 |
| GAI-04 Data Privacy (§2.4) | personal data in: Chat transcripts | 6 of 19: GOVERN 6.2, MAP 4.1, MEASURE 1.3, MEASURE 2.7, MANAGE 3.1, MANAGE 3.2 |
| GAI-06 Harmful Bias and Homogenization (§2.6) | external-facing | 10 of 32: GOVERN 6.2, MAP 1.2, MAP 4.1, MEASURE 1.3, MEASURE 2.7, MEASURE 2.11, MEASURE 4.2, MANAGE 3.1, MANAGE 3.2, MANAGE 4.2 |
| GAI-07 Human-AI Configuration (§2.7) | people read and act on the system's output | 10 of 32: GOVERN 1.7, GOVERN 6.2, MAP 1.2, MEASURE 1.3, MEASURE 2.5, MEASURE 2.7, MEASURE 3.2, MEASURE 4.2, MANAGE 3.2, MANAGE 4.2 |
| GAI-08 Information Integrity (§2.8) | external-facing | 6 of 29: GOVERN 6.2, MEASURE 2.5, MEASURE 2.7, MEASURE 4.2, MANAGE 3.1, MANAGE 3.2 |
| GAI-09 Information Security (§2.9) | every generative system is exposed to prompt injection and data leakage | 7 of 25: GOVERN 1.7, GOVERN 6.2, MAP 4.1, MEASURE 2.5, MEASURE 2.7, MEASURE 4.2, MANAGE 3.1 |
| GAI-12 Value Chain and Component Integration (§2.12) | third-party model: example-chat-model (Example AI Vendor (SYNTHETIC)) | 6 of 16: GOVERN 1.7, GOVERN 6.2, MAP 4.1, MEASURE 2.7, MANAGE 3.1, MANAGE 3.2 |

Not flagged: GAI-01 CBRN Information or Capabilities; GAI-05 Environmental Impacts; GAI-10 Intellectual Property; GAI-11 Obscene, Degrading, and/or Abusive Content.

## Coverage by function

| Function | Coverage | Met | Partial | Missing | Not applicable |
|---|---:|---:|---:|---:|---:|
| GOVERN | 92.1% | 16 | 3 | 0 | 0 |
| MAP | 94.4% | 16 | 2 | 0 | 0 |
| MEASURE | 80.0% | 14 | 4 | 2 | 2 |
| MANAGE | 84.6% | 10 | 2 | 1 | 0 |
| **All** | **87.9%** | 56 | 11 | 3 | 2 |

## Gaps

Sorted by risk, then function. SP 800-53 controls are the author's mapping (see [below](#about-the-sp-800-53-mapping)).

| Risk | Subcategory | Status | AI RMF outcome (NIST AI 100-1) | What's missing | SP 800-53 | Owner | Due |
|---|---|---|---|---|---|---|---|
| moderate | MEASURE 1.3 | missing | Internal experts who did not serve as front-line developers for the system and/or independent assessors are involved in regular assessments and updates. Domain experts, users, AI actors external to the team that developed or deployed the AI system, and affected communities are consulted in support of assessments as necessary per organizational risk tolerance. | No independent red team. | CA-2(1), CA-7(1) | Security Operations Manager | 2027-03-31 |
| moderate | MEASURE 2.11 | missing | Fairness and bias – as identified in the MAP function – are evaluated and results are documented. | Answer quality not compared across languages offered. | none close | Digital Services Manager | 2027-02-28 |
| moderate | MANAGE 3.2 | missing | Pre-trained models which are used for development are monitored as part of AI system regular monitoring and maintenance. | Vendor model updates go live without regression testing. | SR-4, CA-7 | Digital Services Manager | 2027-01-31 |
| low | GOVERN 1.7 | partial | Processes and procedures are in place for decommissioning and phasing out AI systems safely and in a manner that does not increase risks or decrease the organization's trustworthiness. | Retirement steps exist for the web app, not for the model prompt and retrieval index. Evidence: Web app retirement checklist (SYNTHETIC) | SA-3, SR-12 | Digital Services Manager | 2027-03-31 |
| low | GOVERN 3.1 | partial | Decision-making related to mapping, measuring, and managing AI risks throughout the lifecycle is informed by a diverse team (e.g., diversity of demographics, disciplines, experience, expertise, and backgrounds). | Program staff and engineers involved; no plain-language or accessibility reviewer. | none close | Digital Services Manager | 2027-02-28 |
| low | GOVERN 6.2 | partial | Contingency processes are in place to handle failures or incidents in third-party data or AI systems deemed to be high-risk. | Static FAQ page shown if the model API is down; no tested failover. Evidence: Runbook RB-CHAT-1 (SYNTHETIC) | CP-2, SA-9 | Digital Services Manager | 2027-02-28 |
| low | MAP 1.2 | partial | Interdisciplinary AI actors, competencies, skills, and capacities for establishing context reflect demographic diversity and broad domain and user experience expertise, and their participation is documented. Opportunities for interdisciplinary collaboration are prioritized. | No program-policy expert reviews answers. | none close | Program Policy Lead | 2027-01-31 |
| low | MAP 4.1 | partial | Approaches for mapping AI technology and legal risks of its components – including the use of third-party data or software – are in place, followed, and documented, as are risks of infringement of a third party's intellectual property or other rights. | Vendor terms reviewed; vendor training data and filtering not disclosed. Evidence: Vendor review VR-881 (SYNTHETIC) | SR-3, SR-6, SA-4 | Procurement Lead | 2027-03-31 |
| low | MEASURE 2.5 | partial | The AI system to be deployed is demonstrated to be valid and reliable. Limitations of the generalizability beyond the conditions under which the technology was developed are documented. | Answer accuracy checked on a fixed question set; no check of retrieval grounding. Evidence: Evaluation results ER-CHAT-3 (SYNTHETIC) | SA-11 | Digital Services Manager | 2027-01-31 |
| low | MEASURE 2.7 | partial | AI system security and resilience – as identified in the MAP function – are evaluated and documented. | Web app pen-tested; prompt injection not tested. Evidence: Penetration test report PT-2026-11 (SYNTHETIC) | CA-8, RA-5, CA-2 | Security Operations Manager | 2027-01-31 |
| low | MEASURE 3.2 | partial | Risk tracking approaches are considered for settings where AI risks are difficult to assess using currently available measurement techniques or where metrics are not yet available. | Hard-to-measure risks discussed at review; not tracked. | RA-3 | Digital Services Manager | 2027-03-31 |
| low | MEASURE 4.2 | partial | Measurement results regarding AI system trustworthiness in deployment context(s) and across the AI lifecycle are informed by input from domain experts and relevant AI actors to validate whether the system is performing consistently as intended. Results are documented. | Marked met, but no evidence is cited. | CA-2 | - | - |
| low | MANAGE 3.1 | partial | AI risks and benefits from third-party resources are regularly monitored, and risk controls are applied and documented. | Vendor model version changes not monitored. Evidence: Vendor review VR-881 (SYNTHETIC) | SR-6, SA-9 | Procurement Lead | 2027-02-28 |
| low | MANAGE 4.2 | partial | Measurable activities for continual improvements are integrated into AI system updates and include regular engagement with interested parties, including relevant AI actors. | Improvements made from feedback; not measured. | CM-3 | Digital Services Manager | 2027-03-31 |

## Met

| Subcategory | Evidence |
|---|---|
| GOVERN 1.1 | AI Use Policy v1.2 (SYNTHETIC) |
| GOVERN 1.2 | AI Use Policy v1.2 (SYNTHETIC) |
| GOVERN 1.3 | AI risk tiering standard ARTS-01 (SYNTHETIC) |
| GOVERN 1.4 | AI Use Policy v1.2 (SYNTHETIC) |
| GOVERN 1.5 | AI Use Policy v1.2 (SYNTHETIC) |
| GOVERN 1.6 | AI Use Policy v1.2 (SYNTHETIC) |
| GOVERN 2.1 | AI Use Policy v1.2 (SYNTHETIC) |
| GOVERN 2.2 | AI Use Policy v1.2 (SYNTHETIC) |
| GOVERN 2.3 | AI Use Policy v1.2 (SYNTHETIC) |
| GOVERN 3.2 | AI Use Policy v1.2 (SYNTHETIC) |
| GOVERN 4.1 | AI Use Policy v1.2 (SYNTHETIC) |
| GOVERN 4.2 | AI Use Policy v1.2 (SYNTHETIC) |
| GOVERN 4.3 | AI Use Policy v1.2 (SYNTHETIC) |
| GOVERN 5.1 | Feedback form on every chat response (SYNTHETIC) |
| GOVERN 5.2 | AI Use Policy v1.2 (SYNTHETIC) |
| GOVERN 6.1 | AI Use Policy v1.2 (SYNTHETIC) |
| MAP 1.1 | MAP-1.1 record (SYNTHETIC) |
| MAP 1.3 | MAP-1.3 record (SYNTHETIC) |
| MAP 1.4 | MAP-1.4 record (SYNTHETIC) |
| MAP 1.5 | MAP-1.5 record (SYNTHETIC) |
| MAP 1.6 | MAP-1.6 record (SYNTHETIC) |
| MAP 2.1 | MAP-2.1 record (SYNTHETIC) |
| MAP 2.2 | MAP-2.2 record (SYNTHETIC) |
| MAP 2.3 | Evaluation plan EP-CHAT-2 (SYNTHETIC) |
| MAP 3.1 | MAP-3.1 record (SYNTHETIC) |
| MAP 3.2 | Cost of wrong answers analysed in the design review (SYNTHETIC) |
| MAP 3.3 | MAP-3.3 record (SYNTHETIC) |
| MAP 3.4 | MAP-3.4 record (SYNTHETIC) |
| MAP 3.5 | MAP-3.5 record (SYNTHETIC) |
| MAP 4.2 | MAP-4.2 record (SYNTHETIC) |
| MAP 5.1 | Impact assessment worksheet IAW-CHAT (SYNTHETIC) |
| MAP 5.2 | MAP-5.2 record (SYNTHETIC) |
| MEASURE 1.1 | MEASURE-1.1 record (SYNTHETIC) |
| MEASURE 1.2 | MEASURE-1.2 record (SYNTHETIC) |
| MEASURE 2.1 | MEASURE-2.1 record (SYNTHETIC) |
| MEASURE 2.3 | MEASURE-2.3 record (SYNTHETIC) |
| MEASURE 2.4 | MEASURE-2.4 record (SYNTHETIC) |
| MEASURE 2.6 | MEASURE-2.6 record (SYNTHETIC) |
| MEASURE 2.8 | MEASURE-2.8 record (SYNTHETIC) |
| MEASURE 2.9 | Every answer links the source page it was drawn from (SYNTHETIC) |
| MEASURE 2.10 | MEASURE-2.10 record (SYNTHETIC) |
| MEASURE 2.13 | MEASURE-2.13 record (SYNTHETIC) |
| MEASURE 3.1 | MEASURE-3.1 record (SYNTHETIC) |
| MEASURE 3.3 | MEASURE-3.3 record (SYNTHETIC) |
| MEASURE 4.1 | MEASURE-4.1 record (SYNTHETIC) |
| MEASURE 4.3 | MEASURE-4.3 record (SYNTHETIC) |
| MANAGE 1.1 | MANAGE-1.1 record (SYNTHETIC) |
| MANAGE 1.2 | MANAGE-1.2 record (SYNTHETIC) |
| MANAGE 1.3 | MANAGE-1.3 record (SYNTHETIC) |
| MANAGE 1.4 | MANAGE-1.4 record (SYNTHETIC) |
| MANAGE 2.1 | MANAGE-2.1 record (SYNTHETIC) |
| MANAGE 2.2 | MANAGE-2.2 record (SYNTHETIC) |
| MANAGE 2.3 | Incident response plan IRP-04, AI annex (SYNTHETIC) |
| MANAGE 2.4 | MANAGE-2.4 record (SYNTHETIC) |
| MANAGE 4.1 | MANAGE-4.1 record (SYNTHETIC) |
| MANAGE 4.3 | MANAGE-4.3 record (SYNTHETIC) |

## Not applicable

| Subcategory | Reason |
|---|---|
| MEASURE 2.2 | No human-subject evaluations; testing uses synthetic questions. |
| MEASURE 2.12 | Uses a vendor API; no training or fine-tuning by the organization. |

## Warnings

- MEASURE 4.2: marked met with no evidence; scored as partial.

## About the SP 800-53 mapping

The gap-to-control mapping is **Juliet Rodriguez's own**, not NIST's. The author's judgment, recorded with a one-line reason for each subcategory. NIST has not published a crosswalk between the AI RMF and SP 800-53: none appears on NIST's list of AI RMF crosswalks (https://airc.nist.gov/airmf-resources/crosswalks/), checked 2026-11-26. Control IDs and titles are checked against NIST SP 800-53 Rev. 5, release 5.2.0 (OSCAL catalog from usnistgov/oscal-content at commit f0de6d8d8c059d374f15e0ae07508d82e370fc1d). Each listed control supports the subcategory's outcome. 'Partial only' means the control covers part of it. An empty list means no 800-53 control is a close fit.

## Sources

- Artificial Intelligence Risk Management Framework (AI RMF 1.0) (NIST AI 100-1), Tables 1-4, text extracted from the PDF (SHA-256 `7576edb531d9848825814ee88e28b1795d3a84b435b4b797d3670eafdc4a89f1`). https://doi.org/10.6028/NIST.AI.100-1
- Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile (NIST AI 600-1, July 2024), risks and suggested-action tags extracted from the PDF (SHA-256 `6e73620ab6b64e90ef2c04bf0e0d6246185a2f4b1b13cab0df494496cff89b6a`). https://doi.org/10.6028/NIST.AI.600-1
- OMB Memorandum M-25-21, Accelerating Federal Use of AI through Innovation, Governance, and Public Trust (April 3, 2025). https://www.whitehouse.gov/wp-content/uploads/2025/02/M-25-21-Accelerating-Federal-Use-of-AI-through-Innovation-Governance-and-Public-Trust.pdf

## Limits

- It does not test models. It doesn't measure bias, accuracy, robustness or any other property of a model's output; it records what the assessor says is in place and the evidence they cite.
- It does not approve, certify or authorize an AI system, and a result doesn't show conformity with the AI RMF, which is voluntary guidance.
- The impact level is this tool's own rules. It is not a determination of high-impact AI under OMB M-25-21 or any other law or policy; that determination belongs to the responsible agency or organization.
- It does not apply NIST's SP 800-53 control overlays for AI. That NIST project (renamed COSIS in October 2026) has published only a draft outline; see docs/design-notes.md.
- The SP 800-53 mapping is the author's own judgment, not a NIST crosswalk.
