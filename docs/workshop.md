# Workshop: AI impact assessments with the NIST AI RMF

**Format:** 2-hour hands-on workshop (a 60-minute talk version is at the end)
**Audience:** GRC, security and risk practitioners
**Prerequisites:** a laptop with Python 3.10+; no AI or coding experience needed

## Learning objectives

By the end, attendees can:

1. Explain the four AI RMF functions and how they relate to the SP 800-37 RMF steps
2. Classify an AI system's impact with written rules and defend the result
3. Assess a system against the 72 AI RMF outcomes and turn the gaps into POA&M items
4. Explain why a claim without evidence is a finding, and where third-party and generative AI risks show up

## Agenda (120 minutes)

| Time | Segment | Content |
|---|---|---|
| 0:00–0:10 | Why AI needs its own assessment | How AI risk differs from traditional software risk: drift, opaque models, generative output, vendor models you can't inspect |
| 0:10–0:30 | The AI RMF Core | GOVERN as the cross-cutting function; MAP, MEASURE, MANAGE per system; 19 categories and 72 subcategories; how outcomes differ from 800-53 controls |
| 0:30–0:45 | Classifying impact | The H/M/L rules and how rule H1 mirrors OMB M-25-21's high-impact definition. Group exercise: classify the two samples before running the tool |
| 0:45–1:15 | **Lab 1** | Install, run `assess` on `samples/resume-screener`, read the report. Discuss: why High when a recruiter reviews the shortlist? (Rejections below the cutoff are never reviewed, and oversight doesn't lower the level.) |
| 1:15–1:25 | Break | |
| 1:25–1:50 | **Lab 2** | Run `samples/genai-chatbot`. Read the NIST AI 600-1 section. Change the profile: make it open-ended, add image output, give it a decision role. Re-run and watch the level, flags and gaps change |
| 1:50–2:00 | From gaps to action | The 800-53 mapping (and why five outcomes have none), poam-generator findings, the OSCAL POA&M, `--fail-on-missing` as a deployment gate, Q&A |

## Presenter notes

- Lab 1: `MEASURE 2.5` is marked met with no evidence, so it scores as partial with a warning. This
  is common in real self-assessments.
- Lab 1: ask why MEASURE 2.11 (fairness and bias) has no 800-53 control. The answer: 800-53 doesn't
  cover it, and saying so is more honest than stretching a control.
- Lab 2: changing `decisions[0].ai_role` to `principal_basis` with `effect: significant` makes the
  chatbot High (rule H1). Ask the room whether the rules are right; disagreement is the point.
- Remind attendees that the tool records evidence; it doesn't test the model.

## 60-minute talk version

| Time | Segment |
|---|---|
| 0:00–0:10 | Why AI needs its own assessment |
| 0:10–0:25 | The AI RMF Core and how it maps to RMF and 800-53 |
| 0:25–0:35 | Classifying impact, and the federal high-impact definition |
| 0:35–0:50 | Live demo: assess both samples, change a profile, re-run |
| 0:50–1:00 | Gaps to POA&M, generative AI risks, Q&A |
