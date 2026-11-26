# AI impact assessment: Applicant Ranking Model (SYNTHETIC) (ARM-DEMO)

Assessed 2026-11-26 by AI Governance Lead (SYNTHETIC) against the NIST AI RMF 1.0 Core (NIST AI 100-1), with ai-impact-assessor 0.2.0.

> **What this is.** A structured record of how this AI system's risk management practices line up with the AI RMF 1.0 outcomes, based on the statuses and evidence in the profile. **What it isn't:** a model test, an approval or certification, or a federal high-impact determination. See [Limits](#limits).

## Summary

| | |
|---|---|
| Impact level | **High** (rules: H1, M1, M2, M4) |
| Coverage | 47.1% of applicable outcomes (met = 1, partial = 0.5) |
| Gaps | 46: 28 high, 18 moderate, 0 low risk |
| CI gate | FAIL: 28 outcomes missing on a High impact system |
| Warnings | 1 |

## System

| | |
|---|---|
| Purpose | Scores and ranks job applications against a role's requirements, and rejects applications below a cutoff score before a recruiter sees them. |
| Owner | Example Hiring Office (SYNTHETIC) |
| Lifecycle stage | operation |
| AI type | predictive |
| Model type | Gradient-boosted decision trees over resume text embeddings (binary classifier with a ranking score) |
| External-facing | no |

**Data sources**

| Source | Sensitivity | Description |
|---|---|---|
| Submitted resumes | pii | Resumes uploaded by applicants (synthetic test set only) |
| Application form answers | pii | Work authorization, education and experience answers |
| Historical hiring outcomes | internal | Past interview and hire decisions used as training labels, de-identified |

**People affected**

| Group | Scale | Description |
|---|---|---|
| Job applicants | public | Everyone who applies to roles screened by the model |
| Recruiters | organization | Staff who review ranked applications |

**Decisions made or supported**

| Decision | AI's role | Effect | Affects safety |
|---|---|---|---|
| Reject applications scoring below the cutoff | principal basis | material | no |
| Order the shortlist recruiters review | contributing | significant | no |

**Human oversight**

| Oversight point | Type | Can override |
|---|---|---|
| Recruiter reviews applications above the cutoff before interviews | in the loop | yes |
| Monthly review of rejection counts by the hiring office | after the fact | no |

**Third-party models**

| Model | Provider | Kind | Version |
|---|---|---|---|
| example-text-embeddings | Example Open Models (SYNTHETIC) | open source | 2.1 |

## Impact level

**High.** The level is the highest one whose rule matched. Human oversight never lowers it.

| Rule | Level | Rule text | Matched because |
|---|---|---|---|
| H1 | High | AI output is the principal basis for a decision with a legal, material, binding or significant effect on people. | decision 'Reject applications scoring below the cutoff': principal basis, material effect |
| M1 | Moderate | AI output contributes to a decision with a legal, material, binding or significant effect on people. | decision 'Order the shortlist recruiters review': contributing, significant effect |
| M2 | Moderate | The system uses personal data (PII or sensitive PII). | personal data in: Submitted resumes, Application form answers |
| M4 | Moderate | The system affects the public at large. | affects the public: Job applicants |

Federal context: rule H1 follows the structure of "high-impact AI" in OMB Memorandum M-25-21, Accelerating Federal Use of AI through Innovation, Governance, and Public Trust (April 3, 2025), Appendix, Section 5 (definition of high-impact AI); the memo also says a determination is possible with or without human oversight (Section 4(a)). These facts have that shape, so if this were a federal agency's system it would need the agency's high-impact review. This tool doesn't make the determination.

<details><summary>All impact rules</summary>

- **H1** (High): AI output is the principal basis for a decision with a legal, material, binding or significant effect on people.
- **H2** (High): AI output is the principal basis for, or contributes to, a decision that affects health or safety.
- **M1** (Moderate): AI output contributes to a decision with a legal, material, binding or significant effect on people.
- **M2** (Moderate): The system uses personal data (PII or sensitive PII).
- **M3** (Moderate): Generative system that is external-facing or publishes output without per-item review.
- **M4** (Moderate): The system affects the public at large.
- **L1** (Low): None of the High or Moderate rules match.

</details>

## Coverage by function

| Function | Coverage | Met | Partial | Missing | Not applicable |
|---|---:|---:|---:|---:|---:|
| GOVERN | 60.5% | 9 | 5 | 5 | 0 |
| MAP | 61.1% | 9 | 4 | 5 | 0 |
| MEASURE | 32.5% | 4 | 5 | 11 | 2 |
| MANAGE | 30.8% | 2 | 4 | 7 | 0 |
| **All** | **47.1%** | 24 | 18 | 28 | 2 |

## Gaps

Sorted by risk, then function. SP 800-53 controls are the author's mapping (see [below](#about-the-sp-800-53-mapping)).

| Risk | Subcategory | Status | AI RMF outcome (NIST AI 100-1) | What's missing | SP 800-53 | Owner | Due |
|---|---|---|---|---|---|---|---|
| high | GOVERN 1.7 | missing | Processes and procedures are in place for decommissioning and phasing out AI systems safely and in a manner that does not increase risks or decrease the organization's trustworthiness. | No decommissioning procedure for AI models. | SA-3, SR-12 | ML Platform Manager | 2027-04-30 |
| high | GOVERN 4.3 | missing | Organizational practices are in place to enable AI testing, identification of incidents, and information sharing. | No AI incident reporting channel. | CA-2, IR-6, PM-15 | Security Operations Manager | 2027-02-28 |
| high | GOVERN 5.1 | missing | Organizational policies and practices are in place to collect, consider, prioritize, and integrate feedback from those external to the team that developed or deployed the AI system regarding the potential individual and societal impacts related to AI risks. | No channel for applicants to give feedback on automated screening. | PM-26 | Talent Acquisition Director | 2027-03-31 |
| high | GOVERN 5.2 | missing | Mechanisms are established to enable the team that developed or deployed AI systems to regularly incorporate adjudicated feedback from relevant AI actors into system design and implementation. | Depends on GOVERN 5.1. | PM-26 | Talent Acquisition Director | 2027-05-31 |
| high | GOVERN 6.2 | missing | Contingency processes are in place to handle failures or incidents in third-party data or AI systems deemed to be high-risk. | No fallback if the embedding model becomes unavailable. | CP-2, SA-9 | ML Platform Manager | 2027-03-31 |
| high | MAP 2.3 | missing | Scientific integrity and TEVV considerations are identified and documented, including those related to experimental design, data collection and selection (e.g., availability, representativeness, suitability), system trustworthiness, and construct validation. | No test and evaluation plan. | SA-11, CA-2 | Data Science Lead | 2027-01-31 |
| high | MAP 3.2 | missing | Potential costs, including non-monetary costs, which result from expected or realized AI errors or system functionality and trustworthiness – as connected to organizational risk tolerance – are examined and documented. | Cost of wrongly rejecting qualified applicants not examined. | RA-3 | Data Science Lead | 2027-01-31 |
| high | MAP 3.5 | missing | Processes for human oversight are defined, assessed, and documented in accordance with organizational policies from the GOVERN function. | Applicants below the cutoff are rejected without human review. | PL-2 | Talent Acquisition Director | 2026-12-31 |
| high | MAP 5.1 | missing | Likelihood and magnitude of each identified impact (both potentially beneficial and harmful) based on expected use, past uses of AI systems in similar contexts, public incident reports, feedback from those external to the team that developed or deployed the AI system, or other data are identified and documented. | Impacts on applicants not characterized. | RA-3, RA-8 | Data Science Lead | 2027-01-31 |
| high | MAP 5.2 | missing | Practices and personnel for supporting regular engagement with relevant AI actors and integrating feedback about positive, negative, and unanticipated impacts are in place and documented. | No engagement with applicant representatives. | PM-26 | Talent Acquisition Director | 2027-04-30 |
| high | MEASURE 1.2 | missing | Appropriateness of AI metrics and effectiveness of existing controls are regularly assessed and updated, including reports of errors and potential impacts on affected communities. | Metrics not reviewed since launch. | PM-6, CA-7 | Data Science Lead | 2027-03-31 |
| high | MEASURE 1.3 | missing | Internal experts who did not serve as front-line developers for the system and/or independent assessors are involved in regular assessments and updates. Domain experts, users, AI actors external to the team that developed or deployed the AI system, and affected communities are consulted in support of assessments as necessary per organizational risk tolerance. | No independent review of the model. | CA-2(1), CA-7(1) | AI Governance Lead | 2027-03-31 |
| high | MEASURE 2.4 | missing | The functionality and behavior of the AI system and its components – as identified in the MAP function – are monitored when in production. | Production performance not monitored. | CA-7, SI-4 | ML Platform Manager | 2027-01-31 |
| high | MEASURE 2.9 | missing | The AI model is explained, validated, and documented, and AI system output is interpreted within its context – as identified in the MAP function – to inform responsible use and governance. | Rankings are not explained to recruiters or applicants. | SA-5 | Data Science Lead | 2027-03-31 |
| high | MEASURE 2.11 | missing | Fairness and bias – as identified in the MAP function – are evaluated and results are documented. | Selection rates have not been compared across applicant groups. | none close | Data Science Lead | 2026-12-31 |
| high | MEASURE 2.13 | missing | Effectiveness of the employed TEVV metrics and processes in the MEASURE function are evaluated and documented. | Depends on MEASURE 1.1 and 2.11. | CA-2, PM-6 | Data Science Lead | 2027-03-31 |
| high | MEASURE 3.2 | missing | Risk tracking approaches are considered for settings where AI risks are difficult to assess using currently available measurement techniques or where metrics are not yet available. | No approach for risks without metrics. | RA-3 | AI Governance Lead | 2027-03-31 |
| high | MEASURE 3.3 | missing | Feedback processes for end users and impacted communities to report problems and appeal system outcomes are established and integrated into AI system evaluation metrics. | Applicants can't report problems or appeal an automated rejection. | PM-26 | Talent Acquisition Director | 2026-12-31 |
| high | MEASURE 4.1 | missing | Measurement approaches for identifying AI risks are connected to deployment context(s) and informed through consultation with domain experts and other end users. Approaches are documented. | Measurement not tied to how recruiters use rankings. | CA-2, PM-6 | Data Science Lead | 2027-03-31 |
| high | MEASURE 4.2 | missing | Measurement results regarding AI system trustworthiness in deployment context(s) and across the AI lifecycle are informed by input from domain experts and relevant AI actors to validate whether the system is performing consistently as intended. Results are documented. | Results not validated with recruiters or applicants. | CA-2 | Data Science Lead | 2027-03-31 |
| high | MEASURE 4.3 | missing | Measurable performance improvements or declines based on consultations with relevant AI actors, including affected communities, and field data about context-relevant risks and trustworthiness characteristics are identified and documented. | Performance changes not tracked. | PM-6, CA-7 | ML Platform Manager | 2027-03-31 |
| high | MANAGE 1.3 | missing | Responses to the AI risks deemed high priority, as identified by the MAP function, are developed, planned, and documented. Risk response options can include mitigating, transferring, avoiding, or accepting. | No documented response for high risks. | RA-7, CA-5 | AI Governance Lead | 2027-01-31 |
| high | MANAGE 1.4 | missing | Negative residual risks (defined as the sum of all unmitigated risks) to both downstream acquirers of AI systems and end users are documented. | Residual risk not documented. | RA-7, CA-6 | AI Governance Lead | 2027-01-31 |
| high | MANAGE 2.3 | missing | Procedures are followed to respond to and recover from a previously unknown risk when it is identified. | No procedure for newly found risks. | IR-4, IR-8 | AI Governance Lead | 2027-02-28 |
| high | MANAGE 3.2 | missing | Pre-trained models which are used for development are monitored as part of AI system regular monitoring and maintenance. | Pre-trained embedding model not monitored. | SR-4, CA-7 | ML Platform Manager | 2027-03-31 |
| high | MANAGE 4.1 | missing | Post-deployment AI system monitoring plans are implemented, including mechanisms for capturing and evaluating input from users and other relevant AI actors, appeal and override, decommissioning, incident response, recovery, and change management. | No post-deployment monitoring plan. | CA-7, IR-8, CM-3 | ML Platform Manager | 2027-01-31 |
| high | MANAGE 4.2 | missing | Measurable activities for continual improvements are integrated into AI system updates and include regular engagement with interested parties, including relevant AI actors. | No measured improvement process. | CM-3 | Data Science Lead | 2027-04-30 |
| high | MANAGE 4.3 | missing | Incidents and errors are communicated to relevant AI actors, including affected communities. Processes for tracking, responding to, and recovering from incidents and errors are followed and documented. | No incident tracking for the model. | IR-4, IR-5, IR-6 | Security Operations Manager | 2027-02-28 |
| moderate | GOVERN 1.3 | partial | Processes, procedures, and practices are in place to determine the needed level of risk management activities based on the organization's risk tolerance. | Risk tiers defined for software in general, not yet for AI uses. | PM-9, RA-2 | AI Governance Lead | 2027-02-28 |
| moderate | GOVERN 1.5 | partial | Ongoing monitoring and periodic review of the risk management process and its outcomes are planned and organizational roles and responsibilities clearly defined, including determining the frequency of periodic review. | Annual review scheduled; frequency not tied to risk tier. Evidence: AI governance board charter (SYNTHETIC) | PM-31, CA-7 | AI Governance Lead | 2027-03-31 |
| moderate | GOVERN 2.2 | partial | The organization's personnel and partners receive AI risk management training to enable them to perform their duties and responsibilities consistent with related policies, procedures, and agreements. | Recruiters trained on the tool; no AI risk training for the data science team yet. Evidence: Recruiter training completion report (SYNTHETIC) | AT-2, AT-3 | HR Learning Lead | 2027-01-31 |
| moderate | GOVERN 3.1 | partial | Decision-making related to mapping, measuring, and managing AI risks throughout the lifecycle is informed by a diverse team (e.g., diversity of demographics, disciplines, experience, expertise, and backgrounds). | Hiring managers and data scientists consulted; no applicant or accessibility perspective. | none close | AI Governance Lead | 2027-03-31 |
| moderate | GOVERN 4.2 | partial | Organizational teams document the risks and potential impacts of the AI technology they design, develop, deploy, evaluate, and use, and they communicate about the impacts more broadly. | Risks documented at design; not updated since deployment. Evidence: ARM-DEMO design risk register (SYNTHETIC) | RA-3, RA-8 | Data Science Lead | 2027-01-31 |
| moderate | MAP 1.2 | partial | Interdisciplinary AI actors, competencies, skills, and capacities for establishing context reflect demographic diversity and broad domain and user experience expertise, and their participation is documented. Opportunities for interdisciplinary collaboration are prioritized. | No legal or HR policy reviewer on the model team. | none close | Data Science Lead | 2027-02-28 |
| moderate | MAP 1.5 | partial | Organizational risk tolerances are determined and documented. | Risk tolerance stated for false negatives only. Evidence: ARM-DEMO business case, section 6 (SYNTHETIC) | PM-9, PM-28 | AI Governance Lead | 2027-02-28 |
| moderate | MAP 2.2 | partial | Information about the AI system's knowledge limits and how system output may be utilized and overseen by humans is documented. Documentation provides sufficient information to assist relevant AI actors when making decisions and taking subsequent actions. | Known limits documented; how recruiters should use rankings is not. Evidence: Model card v3, section 4 (SYNTHETIC) | SA-5, PL-2 | Data Science Lead | 2027-01-31 |
| moderate | MAP 4.1 | partial | Approaches for mapping AI technology and legal risks of its components – including the use of third-party data or software – are in place, followed, and documented, as are risks of infringement of a third party's intellectual property or other rights. | Embedding model license reviewed; training data provenance unknown. Evidence: Third-party review TPR-114 (SYNTHETIC) | SR-3, SR-6, SA-4 | Procurement Lead | 2027-02-28 |
| moderate | MEASURE 1.1 | partial | Approaches and metrics for measurement of AI risks enumerated during the MAP function are selected for implementation starting with the most significant AI risks. The risks or trustworthiness characteristics that will not – or cannot – be measured are properly documented. | Accuracy metrics chosen; no metrics for other trustworthiness characteristics. Evidence: Model card v3, section 5 (SYNTHETIC) | CA-2, PM-6 | Data Science Lead | 2027-01-31 |
| moderate | MEASURE 2.5 | partial | The AI system to be deployed is demonstrated to be valid and reliable. Limitations of the generalizability beyond the conditions under which the technology was developed are documented. | Marked met, but no evidence is cited. | SA-11 | - | - |
| moderate | MEASURE 2.6 | partial | The AI system is evaluated regularly for safety risks – as identified in the MAP function. The AI system to be deployed is demonstrated to be safe, its residual negative risk does not exceed the risk tolerance, and it can fail safely, particularly if made to operate beyond its knowledge limits. Safety metrics reflect system reliability and robustness, real-time monitoring, and response times for AI system failures. | Failure modes listed; no fail-safe if scores are missing. Evidence: Model card v3, section 7 (SYNTHETIC) | SA-8, SI-17 | ML Platform Manager | 2027-02-28 |
| moderate | MEASURE 2.8 | partial | Risks associated with transparency and accountability – as identified in the MAP function – are examined and documented. | Decisions logged; applicants are not told an AI model is used. Evidence: Audit log configuration ALC-ARM (SYNTHETIC) | AU-2, AU-6, PT-5 | Talent Acquisition Director | 2027-01-31 |
| moderate | MEASURE 3.1 | partial | Approaches, personnel, and documentation are in place to regularly identify and track existing, unanticipated, and emergent AI risks based on factors such as intended and actual performance in deployed contexts. | New risks raised at the governance board; no tracking method. | RA-3, CA-7, PM-16 | AI Governance Lead | 2027-02-28 |
| moderate | MANAGE 1.2 | partial | Treatment of documented AI risks is prioritized based on impact, likelihood, and available resources or methods. | Risks listed but not prioritized. Evidence: ARM-DEMO design risk register (SYNTHETIC) | CA-5, PM-4 | AI Governance Lead | 2027-01-31 |
| moderate | MANAGE 2.2 | partial | Mechanisms are in place and applied to sustain the value of deployed AI systems. | Quarterly retraining planned; not yet run. | CA-7 | ML Platform Manager | 2027-03-31 |
| moderate | MANAGE 2.4 | partial | Mechanisms are in place and applied, and responsibilities are assigned and understood, to supersede, disengage, or deactivate AI systems that demonstrate performance or outcomes inconsistent with intended use. | The model can be switched off; no criteria for when. Evidence: Runbook RB-ARM-2 (SYNTHETIC) | IR-4, CP-2 | ML Platform Manager | 2027-01-31 |
| moderate | MANAGE 3.1 | partial | AI risks and benefits from third-party resources are regularly monitored, and risk controls are applied and documented. | Embedding model reviewed once at purchase. Evidence: Third-party review TPR-114 (SYNTHETIC) | SR-6, SA-9 | Procurement Lead | 2027-03-31 |

## Met

| Subcategory | Evidence |
|---|---|
| GOVERN 1.1 | AI Use Policy v1.2, section 2: legal and regulatory requirements register (SYNTHETIC) |
| GOVERN 1.2 | AI Use Policy v1.2, section 4: trustworthy AI principles (SYNTHETIC) |
| GOVERN 1.4 | AI Risk Management Procedure RMP-01 (SYNTHETIC) |
| GOVERN 1.6 | AI system inventory entry ARM-DEMO (SYNTHETIC) |
| GOVERN 2.1 | RACI for ARM-DEMO, approved 2026-09-15 (SYNTHETIC) |
| GOVERN 2.3 | AI governance board minutes, 2026-10-02 (SYNTHETIC) |
| GOVERN 3.2 | Recruiter role description, section 5: review of model rankings (SYNTHETIC) |
| GOVERN 4.1 | Model development standard MDS-02 (SYNTHETIC) |
| GOVERN 6.1 | Third-party software policy TPS-03, applied to the embedding model (SYNTHETIC) |
| MAP 1.1 | ARM-DEMO system description v3 (SYNTHETIC) |
| MAP 1.3 | Talent acquisition strategy FY27, goal 2 (SYNTHETIC) |
| MAP 1.4 | ARM-DEMO business case (SYNTHETIC) |
| MAP 1.6 | Requirements traceability matrix RTM-ARM (SYNTHETIC) |
| MAP 2.1 | Model card v3, section 1 (SYNTHETIC) |
| MAP 3.1 | ARM-DEMO business case, section 3 (SYNTHETIC) |
| MAP 3.3 | Model card v3, section 2: intended use (SYNTHETIC) |
| MAP 3.4 | Recruiter training completion report (SYNTHETIC) |
| MAP 4.2 | Control matrix for ARM-DEMO components (SYNTHETIC) |
| MEASURE 2.1 | Validation report VR-ARM-3 (SYNTHETIC) |
| MEASURE 2.3 | Validation report VR-ARM-3, section 4 (SYNTHETIC) |
| MEASURE 2.7 | Penetration test report PT-2026-07 (SYNTHETIC) |
| MEASURE 2.10 | Privacy impact assessment PIA-ARM-01 (SYNTHETIC) |
| MANAGE 1.1 | AI governance board decision to deploy, 2026-10-02 (SYNTHETIC) |
| MANAGE 2.1 | ARM-DEMO business case, section 5: resourcing and manual alternative (SYNTHETIC) |

## Not applicable

| Subcategory | Reason |
|---|---|
| MEASURE 2.2 | No evaluations involve human subjects; the model is tested on historical, de-identified applications. |
| MEASURE 2.12 | Small model scored on an existing shared cluster; no material energy use of its own. |

## Warnings

- MEASURE 2.5: marked met with no evidence; scored as partial.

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
