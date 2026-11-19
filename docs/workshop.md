# Workshop: AI Impact Assessments with the NIST AI RMF

**Format:** 2-hour hands-on workshop (a 60-minute talk version is at the end)
**Audience:** GRC, security and risk practitioners
**Prerequisites:** a laptop with Python 3.10+; no AI or coding experience needed

## Learning objectives

By the end, attendees can:

1. Explain the four AI RMF functions and how they differ from SP 800-37 RMF steps
2. Rate an AI system's impact and defend the rating
3. Assess a system against the AI RMF Core and turn the gaps into a prioritized POA&M
4. Explain why a claim without evidence is a finding, and where third-party AI risk shows up

## Agenda (120 minutes)

| Time | Segment | Content |
|---|---|---|
| 0:00–0:10 | Why AI needs its own assessment | How AI risk differs from traditional software risk: data drift, opaque models, generative output, vendor models you can't inspect |
| 0:10–0:30 | The AI RMF Core | GOVERN as the cross-cutting function; MAP, MEASURE, MANAGE per system; 19 categories and 72 subcategories; side-by-side with the SP 800-37 RMF steps |
| 0:30–0:45 | Rating impact | Walk through the rubric: decision role, rights and safety, oversight, data, scale. Group exercise: rate three made-up systems (chatbot, résumé screener, benefits assistant) and compare answers |
| 0:45–1:15 | **Hands-on lab 1** | Install the tool, run it on `examples/benefits-assistant.yaml`, read the impact assessment. Discuss: why is it High when a human approves every decision? |
| 1:15–1:25 | Break | |
| 1:25–1:50 | **Hands-on lab 2** | Change the profile: add evidence, mark an outcome not applicable, make the system determinative. Re-run and watch the tier, coverage and POA&M change |
| 1:50–2:00 | From gaps to action | The OSCAL POA&M, vendor and supply-chain gaps (GOVERN 6, MAP 4, MANAGE 3), using `--fail-on-high` as a deployment gate, Q&A |

## Lab notes for the presenter

- Lab 1 talking points: `GOVERN 3.2` is marked implemented with no evidence, so it scores as partial.
  `MEASURE 2.12` is not applicable with no reason, so it raises a warning. Both are common in real
  self-assessments.
- Lab 2: setting `decision_role: determinative` with `affects_rights_or_safety: true` triggers the
  always-High override. Ask the room whether the rubric is right; disagreement is the point.
- The bundled catalog uses short summaries of each outcome. Have NIST AI 100-1 Tables 1–4 open
  for the official wording when attendees ask what an outcome actually says.

## 60-minute talk version

| Time | Segment |
|---|---|
| 0:00–0:10 | Why AI needs its own assessment |
| 0:10–0:25 | The AI RMF Core and how it maps to RMF |
| 0:25–0:35 | Rating impact |
| 0:35–0:50 | Live demo: assess, change the profile, re-run |
| 0:50–1:00 | Gaps to POA&M, vendor risk, Q&A |
