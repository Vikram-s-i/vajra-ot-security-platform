# Implementation Plan: Vajra-OT Demo — Chatbot-Driven Discovery, Identification, Vulnerability Assessment & Recommendations

## Overview

This is the **proof-of-concept slice** of the full Vajra-OT platform (see `tasks.md`), scoped to
demonstrate exactly four company-requested capabilities — OT network discovery, device
identification & functionality, vulnerability assessment, and actionable recommendations — all
delivered through a single chatbot conversation, with no dashboard required.

The demo is a *subset*, not a new build: every agent used here maps directly onto an agent
already designed for the full platform, just built lite and without the production-hardening
layers (governance policy engine, digital-twin exploit validation, full CVSS/MITRE
ATT&CK/FAIR risk model, compliance mapping, dashboard, SIEM/SOAR, RBAC). A single chat
confirmation step stands in for the full Governance Agent.

**Effort vs. risk retired:** ~25–30% of the full 20-week build effort, but retires ~60–70% of
the technical risk, because it forces the team to solve multi-agent orchestration,
protocol-parsing correctness, and AI reasoning quality — the hardest parts of the whole project.

**Tech stack (demo scope):** FastAPI + WebSocket chat backend · LangGraph-style planner
(`planner_demo.py`) · Scapy/PyModbus/python-opcua/pysnmp for scanning/parsing · Conpot honeypot +
OpenPLC emulators for the lab testbed · a minimal text-only chat UI (no auth, no dashboard).

**Demo success criteria:**
- "Scan my OT network" returns the real device list from the lab testbed, entirely in chat
- Every planted device gets a correct functional-role + criticality label
- All 2–3 planted misconfigurations are found and correctly severity-tagged, every run
- The Recommendation Agent produces a priority-ranked, plain-language fix list per finding
- The full 4-step conversation (scan → identify → assess → recommend) runs end-to-end with no
  manual intervention, and survives 3+ dry runs against a freshly reset testbed

---

## Team Roles (same 4 people as the full platform, re-scoped to demo tasks)

- **Person A — Backend & Chat Orchestration**
  FastAPI chat backend, `planner_demo.py` orchestrating all four agents into one conversation,
  session/context memory, confirmation-gate logic standing in for full governance on active
  probes.
- **Person B — OT/Protocol & Agent Builder**
  Lab testbed (3–5 devices with 2–3 planted misconfigs), Discovery Agent, Asset Identification
  Agent, Protocol Detection Agent, Process Intelligence Agent (lite), Vulnerability Assessment
  Agent, Recommendation Agent.
- **Person C — Severity & Prioritisation Logic**
  Findings data model, severity-tagging logic (Critical/High/Medium/Low), risk-reduction-per-
  effort prioritisation feeding the Recommendation Agent.
- **Person D — Chat UI & Rehearsal**
  Minimal chat UI (text input/output, severity-badge formatting), demo rehearsal coordination,
  backup recording, company-facing one-pager.

---

## Demo Agent Scope (5 of the full 12-agent roster)

| Agent | Demo Depth | Full-Platform Equivalent | Owner |
|-------|-----------|--------------------------|-------|
| Planner (`planner_demo.py`) | Chains 4 tool calls into one conversation with session memory; a single y/n confirmation gate stands in for the full Governance Agent | Agent 1 (Planner) + a stand-in for Agent 2 (Governance) | Person A |
| Discovery Agent | Passive listen + a rate-limited active probe, gated by chat confirmation | Agent 3 | Person B |
| Asset Identification + Protocol Detection | Vendor/model/firmware + Modbus/OPC UA/PROFINET classification | Agents 4 + 5 | Person B |
| Process Intelligence (lite) | Functional role + criticality only — **no** Purdue-level or production-line clustering | Agent 6 (lite) | Person B |
| Vulnerability Assessment | Default creds, missing/weak auth, misconfiguration + a small curated CVE list (no live feed) | Agent 7 (lite) | Person B |
| Recommendation Agent | Plain-language, priority-ranked fix list grounded in criticality + effort estimate | Agent 11 (lite) | Person B (build) / Person C (ranking logic) |

**Deliberately deferred** (safe to skip because the demo runs only against the lab testbed, and
findings are informational, not exploited): full Governance/Guardrail Agent (policy engine,
Vault, approval workflow), Digital Twin/Deception Agent, full Risk & Compliance Agent
(CVSS + MITRE ATT&CK ICS + FAIR), Monitoring & Anomaly Agent, Neo4j attack-path graph, What-If
Simulation, PDF reports, compliance evidence, SIEM/SOAR, RBAC/Keycloak, full dashboard. All of
this remains in `tasks.md` for the full build.

---

## Phase 1 — Foundation & Discovery (Week 1)

- [x] 1. Bootstrap chat backend skeleton
  - `backend/main.py` — FastAPI app + WebSocket channel dedicated to chat
  - `/health` endpoint
  - _Person A_

- [x] 2. Build Planner stub (single hardcoded tool call)
  - `orchestration/planner_stub.py` — user says "scan" → calls Discovery Agent → returns raw
    result directly into the chat stream
  - _Person A_

- [ ] 3. Build the lab testbed
  - `testbed/lab_setup.md` — 3–5 devices on an isolated VLAN: 2 virtual PLCs (OpenPLC), 1 Conpot
    honeypot, 1–2 simulated HMI/engineering workstation
  - Plant 2–3 **guaranteed-to-find** misconfigurations (e.g., default vendor credentials on one
    PLC, no authentication on Modbus write functions on another)
  - Document ground truth (device list + planted findings) for later QA passes
  - _Person B_
  - _Note: testbed must exist before the Discovery Agent can be tested — serial within Person
    B's own track only; does not block A/C/D._

- [x] 4. Implement Discovery Agent (demo scope)
  - `agents/discovery_agent.py` — passive SPAN/mirror-port traffic listening + ARP observation,
    plus a rate-limited active probe (Nmap/Modbus/OPC UA) that only fires after a chat
    confirmation (see Task 10)
  - _Person B_

- [ ]* 5. Write smoke test for Discovery Agent
  - Verify a scan against the testbed returns exactly the planted device count, with zero active
    packets sent unless the confirmation gate was explicitly passed
  - _Person B_
  - ⚠️ **Needs real testbed:** Currently verified only against loopback (127.0.0.1). Full pass
    requires OpenPLC/Conpot instances to be running so the active scan returns the exact
    planted device count (Task 3 must be complete first).
    - [ ] Pending Live Testbed Validation (Currently Mocked in Tests)

- [x] 6. Draft findings data model
  - `data/findings_schema.json` — device, finding type, evidence, severity, recommendation
    fields
  - _Person C_

- [x] 7. Draft severity-tagging rules
  - `severity/tagging_rules_draft.md` — draft Critical/High/Medium/Low rules by finding type
    (default creds → Critical, missing auth on write functions → High, outdated client → Medium)
  - _Person C_

- [x] 8. Build minimal chat UI shell
  - `chat-ui/` — single text input/output pane, no auth, no dashboard
  - Wire to Person A's WebSocket backend skeleton
  - _Person D_

- [x] 9. **SYNC POINT — End of Week 1**
  - "Scan my network" returns a real device list in chat, sourced from B's Discovery Agent via
    A's Planner stub
  - Phase 1 Checkpoint — ask the user if questions arise.

---

## Phase 2 — Identification & Functionality (Week 2)

- [x] 10. Extend Planner to chain Identification after Discovery
  - `orchestration/planner.py` — after Discovery completes, automatically call Identification +
    Protocol Detection + Process Intelligence (lite), and format the combined result into a
    single chat reply
  - _Person A_
  - _Depends on: B's agent interfaces (shape only, not full implementation)._

- [x] 11. Implement Asset Identification Agent
  - `agents/asset_identification_agent.py` — banner grab, Modbus device ID, OPC UA browse, SNMP
    walk → vendor/model/firmware
  - _Person B_
  - _Depends on: Week 1 Discovery output._

- [x] 12. Implement Protocol Detection Agent
  - `agents/protocol_detection_agent.py` — classify Modbus/OPC UA/PROFINET from observed traffic
  - _Person B_

- [x] 13. Implement Process Intelligence Agent (lite)
  - `agents/process_intelligence_agent.py` — functional role + criticality only (e.g., "PLC-01
    controls the conveyor belt, High criticality"); **no** Purdue-level or production-line
    clustering (deferred to the full platform)
  - _Person B_

- [x]* 14. Write property test for Process Intelligence (lite)
  - **Property: For every discovered asset, the agent must always return a non-null
    `functional_role` and `criticality` (completeness invariant), even for unrecognised devices
    (fallback to "Unknown"/"Low")**
  - _Person B_

- [x] 15. Map criticality field into the findings data model
  - `data/criticality_mapping.py` — map B's Process Intelligence criticality field into C's
    findings schema so severity tagging (Phase 3) can weight by device criticality
  - _Person C_
  - _Runs parallel to B; syncs at the schema-freeze checkpoint below._

- [x] 16. Render device list + functional-role cards in chat
  - `chat-ui/DeviceCards.jsx` (text-based) — render the device list and functional-role
    descriptions cleanly inline in the chat thread
  - _Person D_
  - _Depends on: A's identification tool contract._

- [x] 17. **SYNC POINT — End of Week 2**
  - "What do these devices do?" returns correct functional roles & criticality for every planted
    device
  - Phase 2 Checkpoint — ask the user if questions arise.

---

## Phase 3 — Vulnerability Assessment (Week 3)

> **Critical sync phase.** Every planted misconfiguration must surface as a correctly
> severity-tagged finding before Recommendations (Phase 4) can be built.

- [x] 18. Add Vulnerability Assessment as a Planner tool call
  - `orchestration/planner.py` — register "check vulnerabilities" as the third chained tool call
  - _Person A_
  - _Can start independent of B/C completion._

- [x] 19. Build the confirmation-gate stand-in for governance
  - `orchestration/confirm_gate.py` — simple y/n confirmation prompt in chat before any active
    probe fires (e.g., "OK to actively scan PLC-03? (y/n)") — this is the demo's stand-in for
    the full platform's Governance/Guardrail Agent
  - _Person A_

- [x] 20. Implement Vulnerability Assessment Agent (demo scope)
  - `agents/vulnerability_agent.py` — default-credential checks, missing/weak authentication,
    misconfiguration rules against every identified asset
  - _Person B_
  - _Depends on: Week 2 identification output._

- [x] 21. Build curated CVE match list
  - `agents/curated_cve_list.py` — a small, hardcoded CVE match set relevant specifically to the
    testbed devices (no live NVD/CISA feed — that's deferred to the full platform)
  - _Person B_

- [ ]* 22. Write test confirming all planted misconfigs are detected
  - Run the Vulnerability Assessment Agent against the testbed and assert every planted
    misconfiguration (Task 3) appears in the findings output, with zero false negatives
  - _Person B_
  - ⚠️ **Needs real testbed:** `test_demo_agents.py` currently verifies against
    `PLANTED_VULNERABILITIES` (mocked data). A genuine pass requires running the agent
    against live Conpot/OpenPLC targets and asserting zero false negatives from real traffic.
    - [ ] Pending Live Testbed Validation (Currently Mocked in Tests)

- [x] 23. Implement severity tagger
  - `severity/severity_tagger.py` — apply Critical/High/Medium/Low to B's real findings,
    weighted by the device criticality field from Process Intelligence (a Critical finding on a
    High-criticality asset should outrank the same finding type on a Low-criticality asset)
  - _Person C_
  - _Hard dependency: cannot finalise tagging without B's real Week 3 vulnerability findings —
    see Sync Point below._

- [x]* 24. Write property test for severity tagging
  - **Property: For any two identical finding types on assets of different criticality, the
    higher-criticality asset's tagged severity must be ≥ the lower-criticality asset's
    (monotonicity)**
  - _Person C_

- [x] 25. Render vulnerability findings with severity badges in chat
  - `chat-ui/SeverityBadges.jsx` — colour-coded severity badges (Critical/High/Medium/Low)
    rendered inline in the chat response
  - _Person D_
  - _Depends on: C's tagged output._

- [x] 26. **SYNC POINT — End of Week 3 (critical)**
  - B delivers raw vulnerability findings for every device → C applies severity tagging using
    real findings + real criticality
  - Integration check: every planted misconfiguration must appear as a correctly
    severity-tagged finding before Phase 4 begins
  - Phase 3 Checkpoint — ask the user if questions arise.

---

## Phase 4 — Recommendations + Full Chat Orchestration (Week 4)

> **Critical path phase for Person A.** The full 4-step conversational chain must be stable
> before Phase 5 rehearsal can begin.

- [x] 27. Wire the full Planner flow end-to-end
  - `orchestration/planner.py` — chain scan → identify → assess → recommend into a single
    natural conversation, with session/context memory so follow-up questions ("What do these
    devices do?", "Any vulnerabilities?", "How do I fix these?") resolve correctly without the
    user repeating context
  - _Person A_

- [ ]* 28. Write integration test for the full conversational chain
  - Simulate the 4-turn demo script (Task 33) end-to-end against the testbed and assert each
    chat response matches the expected stage output with no manual intervention
  - _Person A_
  - ⚠️ **Needs WebSocket integration test:** `test_demo_agents.py` tests each agent in
    isolation with mocked data. A genuine integration test must drive the full
    WebSocket chat protocol (connect → send "scan" → send "y" → assert device_cards → …)
    against a running backend, ideally with a live testbed behind it.
    - [ ] Pending Live Testbed Validation (Currently Mocked in Tests)

- [x] 29. Build risk-reduction-per-effort prioritisation logic
  - `severity/prioritisation.py` — rank findings by risk-reduction ÷ estimated fix effort,
    feeding the Recommendation Agent's ordering
  - _Person C_
  - _Runs parallel to B; syncs into `recommendation_agent.py`._

- [x] 30. Implement Recommendation Agent
  - `agents/recommendation_agent.py` — plain-language fix per finding, grounded in criticality +
    estimated fix effort, ordered by C's prioritisation logic (e.g., "Change PLC-01's default
    credentials immediately — 5 min fix, closes the highest-risk path")
  - _Person B_
  - _Depends on: Week 3 findings + severity tags._

- [x] 31. Chat UI polish
  - `chat-ui/` — priority-ranked fix list formatting, loading/typing indicator while agents run
  - _Person D_
  - _Depends on: A's full Planner flow being stable._

- [x] 32. **SYNC POINT — End of Week 4**
  - A exposes a stable chat API/WebSocket contract to D for final UI formatting
  - Integration check: the full 4-step conversation (scan → identify → assess → recommend) runs
    end-to-end with no manual intervention
  - Phase 4 Checkpoint — ask the user if questions arise.

---

## Phase 5 — Rehearsal & Packaging (Week 5)

- [ ] 33. Validate the demo script end-to-end
  - Confirm the exact 4-turn conversation works verbatim:
    1. "Scan my OT network" → device list
    2. "What do these devices do?" → functional roles + criticality
    3. "Any vulnerabilities?" → severity-tagged findings
    4. "How do I fix these?" → priority-ranked recommendations
  - _All 4 (collaborative)_

- [ ] 34. Stability pass on Planner + confirmation flow
  - Handle edge cases gracefully in chat: no devices found, scan timeout, repeated/out-of-order
    questions, user declining the active-probe confirmation
  - _Person A_

- [ ] 35. Verify planted misconfigurations are found on every run
  - Re-run the full scan against a freshly reset testbed multiple times; confirm all planted
    findings are detected consistently (no flaky detection)
  - _Person B_

- [ ] 36. Build one-command testbed reset script
  - `testbed/reset.sh` — restores the lab testbed to its known-good planted-misconfiguration
    state so the demo can be run repeatedly
  - _Person B_

- [ ] 37. QA pass on severity + recommendation correctness
  - Manually verify every planted misconfiguration produces the correct severity tag and a
    sensible, correctly prioritised recommendation
  - _Person C_

- [ ] 38. Record backup demo video
  - Full run-through of the demo script, recorded as a fallback in case of live-demo issues
  - _Person D_

- [ ] 39. Draft company-facing one-pager
  - Summarise the four demonstrated capabilities, what's deferred and why, and the path from
    demo to full platform (references `tasks.md`)
  - _Person D_

- [ ] 40. **FINAL SYNC — Demo-Ready**
  - Dry-run the full demo script 3+ times against a freshly reset testbed
  - Hard gate: all 4 capabilities (discovery, identification, vulnerability assessment,
    recommendations) must work in a single, uninterrupted chat conversation before sign-off
  - Final Checkpoint — ask the user if questions arise.

---

## Notes

- Tasks marked with `*` are optional test tasks; recommended given the demo will be run live in
  front of the company.
- **Hard dependency chain:** Discovery (Wk1) → Identification/Process Intelligence lite (Wk2) →
  Vulnerability Assessment + Severity Tagging (Wk3, critical sync) → Recommendations + full
  Planner chain (Wk4) → Rehearsal (Wk5). Each week's sync point is a hard gate for the next.
- The single chat confirmation gate (Task 19) is a deliberate, explicitly-scoped stand-in for
  the full Governance/Guardrail Agent — it is **not** sufficient for production use and must be
  replaced by the full policy engine (see `tasks.md`, Phase 4) before any non-lab deployment.
- No live production OT network is ever scanned in the demo — the lab testbed is the only target.
- This document only covers the demo scope. Once the demo is delivered, resume the full build
  from `tasks.md`, Phase 1 — most demo artifacts (Discovery, Asset ID, Protocol Detection,
  Vulnerability Agent) are direct starting points for their full-platform equivalents, not
  throwaway code.
