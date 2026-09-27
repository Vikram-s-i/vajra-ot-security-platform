# Implementation Plan: Vajra-OT — 12-Agent Agentic OT/ICS Security Assessment Platform

## Overview & Execution Strategy

Vajra-OT is a safety-first, governed, 12-agent AI platform for passive and guarded-active OT/ICS
security assessment and continuous assurance. Built on LangGraph + LangChain + MCP orchestration,
it discovers assets, fingerprints them, infers *what each device actually does* in the process
(Process Intelligence), performs non-disruptive vulnerability assessment, validates suspected
exploits against a digital twin (never production), quantifies business risk, maps every finding
to IEC 62443 / NIST SP 800-82 / MITRE ATT&CK for ICS, and produces dual-audience (technical +
executive) reports — all through a conversational interface with a human approval checkpoint on
every write/exploit-style action.

### Project Evolution & Execution Model
1. **Demo MVP & Local LLM Integration (Completed / Current State)**:
   - Core 4-step conversational assessment pipeline (Discover → Identify → Assess → Remediate).
   - Implemented agents: Discovery (lite), Asset Identification, Protocol Detection, Process Intelligence (lite), Vulnerability Assessment (curated), Recommendation (risk ÷ effort), and Planner with Local LLM Tool Routing (`vajra-analyst-lite` + offline keyword fallback).
   - Rich React/TypeScript UI with live SVG topology graph, simulation lab (PLC online/offline toggling), toast notifications, and multi-session chat.
2. **v2.0 Near-Term Evolution (In Progress / Next Sprint)**:
   - SQLite / PostgreSQL persistence for scans and history.
   - Compliance mapping engine (IEC 62443 / NIST SP 800-82 / MITRE ATT&CK).
   - Continuous background monitoring and delta alerts.
   - Automated PDF/HTML report export.
3. **Enterprise Platform (Phases 4–7 Production Hardening)**:
   - Full Governance & Guardrail Agent (HashiCorp Vault scoped credentials, policy engine, immutable audit log).
   - Digital Twin Sandbox (Conpot safe exploit verification) and Deception honeypots.
   - Neo4j attack-path and blast-radius graph.
   - Keycloak SSO/RBAC, TimescaleDB telemetry, and Splunk/SOAR integrations.

---

## Progress & Implementation Status Dashboard

| Phase | Focus Window | Total Tasks | Implemented (Demo/LLM) | Remaining (Prod/v2.0) | Status |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Phase 1** | Foundations & Passive Discovery | 12 | 8 | 4 | **Core Done** (DB persistence & CI pending) |
| **Phase 2** | Identification & Protocol Layer | 9 | 7 | 2 | **Core Done** (Postgres schema & live API freeze pending) |
| **Phase 3** | Vulnerability, Risk & Process Intel | 19 | 13 | 6 | **Core Done** (Formal CVSS/FAIR pending) |
| **Phase 4** | Orchestration & Governance | 11 | 6 | 5 | **Active** (LLM Router, Chat, OT Policies & Metadata Done) |
| **Phase 5** | Digital Twin, Compliance & Graph | 10 | 1 | 9 | **Planned** (Simulation lab UI done; Neo4j/Conpot pending) |
| **Phase 6** | Dashboard, Reporting & Integrations | 22 | 4 | 18 | **Partially Done** (Dashboard & Rec Agent done; PDF/SIEM pending) |
| **Phase 7** | Validation, Pilot & Hardening | 10 | 2 | 8 | **In Progress** (Demo tests pass; live 500-node pilot pending) |
| **Total** | **End-to-End Enterprise Roadmap** | **93** | **41** | **52** | **~44% Complete (Demo/MVP Retired ~70% Risk)** |

---

## Team Roles & Ownership Matrix

The team consists of 4 distinct engineering owners with explicit parallel tracks and synchronous handoffs:

- **Person A — Backend & Agent Orchestration Lead**
  - **Core Ownership**: FastAPI backend, LangGraph orchestration, Local LLM & Tool Router, Planner Agent, Governance/Guardrail Agent, WebSocket streaming, What-If Simulation backend, SIEM/SOAR connectors.
  - **Implemented**: FastAPI app skeleton (`backend/main.py`), WebSocket chat streaming, Planner Agent (`orchestration/planner.py`), Local LLM Tool Router & guardrails (`orchestration/tool_router.py`), chat confirmation gate stand-in.
  - **Remaining**: Full Governance policy engine (`governance/guardrail_agent.py`), HashiCorp Vault credential integration, immutable audit logging with explainability trace, What-If simulation backend, SIEM/SOAR connectors.

- **Person B — OT/Protocol & Process Intelligence Specialist**
  - **Core Ownership**: Lab testbed, Discovery Agent, Asset Identification Agent, Protocol Detection Agent, Process Intelligence Agent, Vulnerability Assessment Agent, Digital Twin / Deception Agent, offline/field mode.
  - **Implemented**: Testbed setup documentation (`testbed/lab_setup.md`, `testbed/reset.sh`), testbed auto-detection (`agents/testbed_detector.py`), Discovery Agent (`agents/discovery_agent.py`), Asset Identification Agent (`agents/asset_identification_agent.py`), Protocol Detection Agent (`agents/protocol_detection_agent.py`), Process Intelligence Agent (`agents/process_intelligence_agent.py`), Vulnerability Agent (`agents/vulnerability_agent.py`, `agents/curated_cve_list.py`), CISA ICS-CERT threat intel feed (`integrations/cve_feed.py`, `data/cisa_ics_cache.json`), OT approval policies (`governance/ot_policies.yaml`), Action metadata decorators (`governance/action_metadata.py`), Recommendation Agent (`agents/recommendation_agent.py`).
  - **Remaining**: Live multi-device testbed validation (OpenPLC/Conpot), Digital Twin sandbox (`agents/digital_twin_agent.py`), 100-device accuracy benchmark, offline technician sync package.

- **Person C — Data, Risk & Compliance Engineer**
  - **Core Ownership**: Database schemas (PostgreSQL / TimescaleDB / Neo4j), Risk & Compliance Agent, CVSS v3.1 / MITRE ATT&CK / IEC 62443 / NIST SP 800-82 mapping, Neo4j attack-path graph, Monitoring & Anomaly Agent (data/telemetry side), OT Security Score, compliance evidence packaging.
  - **Implemented**: Findings schema (`data/findings_schema.json`), severity-tagging rules (`severity/tagging_rules_draft.md`), monotonicity-compliant severity tagger (`severity/severity_tagger.py`), risk-reduction ÷ effort prioritisation logic.
  - **Remaining**: PostgreSQL/TimescaleDB migrations, formal CVSS v3.1 + FAIR business impact model, Neo4j attack-path and blast-radius graph (`graph/attack_path_graph.py`), IEC 62443 / NIST SP 800-82 mapping engine (`compliance/iec62443_mapper.py`), TimescaleDB continuous baseline anomaly detection.

- **Person D — Frontend, DevOps & Reporting Engineer**
  - **Core Ownership**: React/Vite/TypeScript frontend, live topology graph, simulation lab, chat UI, approval checkpoint UI, Docker/Kubernetes deployment, Keycloak RBAC, Grafana/Prometheus observability, Report Generator (PDF/HTML export).
  - **Implemented**: Comprehensive React UI (`src/app/App.tsx`), live interactive SVG topology graph with animated packet flows and Purdue model zones, simulation lab (PLC online/offline toggling with live toast alerts), persistent multi-session chat with action cards and badges, routing mode indicators (LLM vs. Offline), data source indicators (Real vs. Simulated).
  - **Remaining**: Standalone modular views (AssetList, VulnerabilityTable, RiskHeatmap, ComplianceScorecard), Human-Approval Checkpoint modal, PDF/HTML Report Generator UI (`reporting/report_generator.py`), Keycloak OIDC/RBAC integration, production Docker Compose / Kubernetes manifests.

---

## Phase 1 — Foundations & Passive Discovery (Weeks 1–3)

> **Execution Flow**: Person A builds the backend skeleton and container infra while Person B builds the testbed and passive discovery. Person C drafts data models and Person D establishes the frontend UI shell.
> **Parallelism**: Tasks 1, 3, 4, 6, 8, 9, 10 run in parallel.
> **Handoff/Wait**: Task 5 is prerequisite for live validation of Task 6; Task 11 waits on Tasks 3 & 4.

- [x] 1. Initialize monorepo and dev environment `[PARALLEL]`
  - Git repository with `agents/`, `orchestration/`, `backend/`, `severity/`, `data/`, `testbed/`, `tests/`, `Docs/`, `src/`
  - Python 3.11+ environment with `backend/requirements.txt` (FastAPI, Uvicorn, WebSockets, PyModbus, Scapy, Hypothesis, Ollama)
  - Node.js + TypeScript environment with Vite, Tailwind CSS, Lucide React
  - `.gitignore` configured to exclude `venv/`, `node_modules/`, `dist/`, and `__pycache__/`
  - _Person A_ — **Implemented in codebase**

- [ ] 2. Write requirements sign-off document `[PARALLEL]`
  - Finalise formal stakeholder scope/objectives doc (Section 2 of proposal)
  - Document safety limits: zero packet injection into safety instrumented systems (SIS)
  - _Person A_ — **Remaining for enterprise sign-off**

- [ ] 3. Containerize core infrastructure services `[PARALLEL]`
  - `docker-compose.dev.yml` with PostgreSQL, TimescaleDB, Neo4j, Redis, Keycloak, HashiCorp Vault
  - Health check endpoints and port mappings in `infra/README.md`
  - _Person A_ — **Remaining (Demo runs in-memory / local SQLite)**

- [x] 4. Bootstrap FastAPI application skeleton `[PARALLEL]`
  - `backend/main.py` with lifespan events, structured JSON logging, and CORS middleware
  - `/health` and `/ready` endpoints returning uptime and testbed status
  - WebSocket endpoint `/api/v1/chat` with session tracking and error handling
  - _Person A_ — **Implemented: [`backend/main.py`](file:///c:/Coding/Vajra-OT/backend/main.py)**

- [x] 5. Build and document the isolated OT testbed `[WAIT / PREREQUISITE FOR LIVE PASS]`
  - Lab documentation in `testbed/lab_setup.md` and `testbed/TESTING_GUIDE.md`
  - Planted devices: OpenPLC virtual PLC (Modbus port 502), Conpot Honeypot (S7Comm port 102 / Modbus), simulated HMI workstation
  - Planted misconfigurations: default vendor credentials (`admin:admin`), unauthenticated Modbus write functions, outdated firmware
  - Clean state reset script: `testbed/reset.sh`
  - Testbed detection and mocked fallback: `agents/testbed_detector.py`
  - _Person B_ — **Implemented (Simulation Fallback Active)**
  - [ ] **PENDING TASK: Live Testbed Connection & Socket Validation** — Spin up live OpenPLC/Conpot containers (ports 502, 102, 4840) on the local/VLAN interface and confirm the active probes run against real live sockets rather than falling back to mocked data.

- [x] 6. Implement Agent 3 — Discovery Agent (passive-first) `[PARALLEL]`
  - `agents/discovery_agent.py`: passive SPAN/mirror-port packet listening, ARP observation
  - Guarded active probing stub: rate-limited TCP SYN / Modbus probe (TCP 502) / OPC UA probe (TCP 4840)
  - Automatic fallback to high-fidelity simulated assets (`agents/mocked_data.py`) when lab is offline
  - _Person B_ — **Implemented: [`agents/discovery_agent.py`](file:///c:/Coding/Vajra-OT/agents/discovery_agent.py)**

- [x]* 7. Write property test for Discovery Agent `[DEPENDS ON TASK 6]`
  - Property: For any network segment with N hosts, discovered asset count ≤ N (no phantom hosts), and zero active packets sent in passive mode
  - Validated in `tests/test_discovery.py` and `tests/test_demo_agents.py`
  - _Person B_ — **Implemented: [`tests/test_discovery.py`](file:///c:/Coding/Vajra-OT/tests/test_discovery.py)**

- [ ] 8. Design and enforce engagement authorisation record (safety gate) `[PARALLEL]`
  - Data model and DB table for per-engagement written authorisation record (asset owner sign-off)
  - Safety check: Discovery and Vulnerability agents reject active scans if authorisation record is absent or expired
  - _Person A + Person C_ — **Remaining for enterprise production (Stand-in confirmation gate implemented in demo)**

- [x] 9. Initialize database schemas (draft / findings model) `[PARALLEL]`
  - Draft findings data model: `data/findings_schema.json` (device ID, finding type, evidence, severity, CVSS, recommendation)
  - Severity tagging rules draft: `severity/tagging_rules_draft.md`
  - _Person C_ — **Implemented: [`data/findings_schema.json`](file:///c:/Coding/Vajra-OT/data/findings_schema.json)**
  - *(Remaining for v2.0/Prod: PostgreSQL table migrations for `assets`, `scan_sessions`, `audit_log`)*

- [x] 10. Build frontend shell & navigation `[PARALLEL]`
  - React + TypeScript + Vite app shell (`src/app/App.tsx`)
  - Modern dark-mode layout with responsive sidebar, KPI summary cards, live network status indicators
  - Views: Network Topology, Simulation Lab, Interactive Chat, Node Details
  - _Person D_ — **Implemented: [`src/app/App.tsx`](file:///c:/Coding/Vajra-OT/src/app/App.tsx)**

- [x]* 11. Write integration smoke tests for infrastructure `[DEPENDS ON TASKS 4, 6]`
  - Backend API health and WebSocket handshake tests
  - Validated via `tests/test_demo_agents.py`
  - _Person C_ — **Implemented: [`tests/test_demo_agents.py`](file:///c:/Coding/Vajra-OT/tests/test_demo_agents.py)**

- [x] 12. **SYNC POINT 1 — End of Phase 1 Demo & Discovery Checkpoint**
  - **Validation Gate**: Passive discovery returns 5 identified assets; zero active packets sent without user prompt.
  - **Handoff**: Person B hands asset data shape to Person A (API) and Person C (schema); Person D confirms UI renders topology nodes.
  - **Status: PASSED (Demo Build)**

---

## Phase 2 — Identification & Protocol Layer (Weeks 4–6)

> **Execution Flow**: Person A creates the orchestration pipeline and data contracts; Person B builds protocol parsers and device identification; Person C standardizes database fields; Person D builds device cards.
> **Parallelism**: Tasks 13, 14, 15, 17, 19, 20 can execute concurrently once Discovery data shape is known.
> **Handoff/Wait**: Task 21 is a strict API freeze gate.

- [x] 13. Implement LangGraph orchestration scaffold `[PARALLEL]`
  - State management for multi-stage assessment: `session_id`, `assets`, `findings`, `messages`, `stage`
  - Orchestration pipeline in `orchestration/planner.py` chaining scan → identify → assess → recommend
  - _Person A_ — **Implemented: [`orchestration/planner.py`](file:///c:/Coding/Vajra-OT/orchestration/planner.py)**

- [x] 14. Build REST/WebSocket API for asset & protocol data `[PARALLEL]`
  - WebSocket message streaming with event typing: `scan_progress`, `device_cards`, `status_update`, `error`
  - Session state tracking across WebSocket disconnects
  - _Person A_ — **Implemented: [`backend/main.py`](file:///c:/Coding/Vajra-OT/backend/main.py)**

- [x] 15. Implement Agent 4 — Asset Identification Agent `[PARALLEL]`
  - `agents/asset_identification_agent.py`: banner grabbing, Modbus MEI / Device ID (Read Device Identification 0x2B), MAC OUI vendor resolution
  - Deduplication engine by MAC + IP address
  - Vendor/model/firmware extraction for Siemens S7-1200, Schneider Modicon, OpenPLC, Conpot
  - _Person B_ — **Implemented: [`agents/asset_identification_agent.py`](file:///c:/Coding/Vajra-OT/agents/asset_identification_agent.py)**

- [x]* 16. Write property test for Asset Identification Agent `[DEPENDS ON TASK 15]`
  - Property: For any set of discovery events with duplicate MACs, the inventory count equals unique MAC count (idempotent deduplication)
  - Validated in `tests/test_demo_agents.py::test_asset_identification`
  - _Person B_ — **Implemented: [`tests/test_demo_agents.py`](file:///c:/Coding/Vajra-OT/tests/test_demo_agents.py)**

- [x] 17. Implement Agent 5 — Protocol Detection Agent `[PARALLEL]`
  - `agents/protocol_detection_agent.py`: protocol classification for Modbus TCP (port 502), S7Comm (port 102), OPC UA (port 4840), HTTP (port 80/8080)
  - Port pattern mapping and traffic signature inspection
  - Updates asset metadata with verified protocol list
  - _Person B_ — **Implemented: [`agents/protocol_detection_agent.py`](file:///c:/Coding/Vajra-OT/agents/protocol_detection_agent.py)**

- [x]* 18. Write property test for Protocol Detection Agent `[DEPENDS ON TASK 17]`
  - Property: Valid protocol signatures produce deterministic protocol tags; unrecognized ports default to `Unknown`
  - Validated in `tests/test_demo_agents.py::test_protocol_detection`
  - _Person B_ — **Implemented: [`tests/test_demo_agents.py`](file:///c:/Coding/Vajra-OT/tests/test_demo_agents.py)**

- [ ] 19. Finalise PostgreSQL schema for assets/protocols `[PARALLEL]`
  - Create production SQL migrations: `db/schema_v2.sql` matching Person A's API contract
  - Add tables: `assets`, `interfaces`, `protocols`, `process_metadata`
  - _Person C_ — **Remaining for PostgreSQL v2.0 migration (In-memory dicts used in Demo)**

- [x] 20. Build Asset List & Device Card UI `[PARALLEL]`
  - Render enriched asset cards inline in chat and in topology sidebar
  - Display vendor logo, model, firmware, IP, MAC, and detected protocol badges
  - _Person D_ — **Implemented: [`src/app/App.tsx`](file:///c:/Coding/Vajra-OT/src/app/App.tsx)**

- [x] 21. **SYNC POINT 2 — API Contract Freeze (End of Week 6)**
  - **Validation Gate**: Identification and protocol data shapes confirmed between Person B, A, C, and D.
  - **Handoff**: Person A freezes WebSocket JSON message schemas (`device_cards`); Person D confirms frontend renders cards seamlessly without parsing errors.
  - **Status: PASSED (Demo Build)**

---

## Phase 3 — Vulnerability & Risk Engine + Process Intelligence Agent (Weeks 7–10)

> **Execution Flow**: Person B develops Process Intelligence (Agent 6) and Vulnerability Assessment (Agent 7). Person C develops criticality weighting and risk scoring models. Person D builds vulnerability tables and risk heatmaps.
> **Critical Path**: Agent 6 output (criticality & role) MUST feed Person C's risk engine before risk scores can be trusted (Sync Point 3).
> **Parallelism**: Tasks 22, 23, 24, 26, 27, 39 can run in parallel.

- [x] 22. Extend Orchestrator to register assessment agent nodes `[PARALLEL]`
  - Add Vulnerability Assessment and Process Intelligence execution steps to `orchestration/planner.py`
  - Support natural language and scripted triggers: *"What do these devices do?"*, *"Any vulnerabilities?"*
  - _Person A_ — **Implemented: [`orchestration/planner.py`](file:///c:/Coding/Vajra-OT/orchestration/planner.py)**

- [ ] 23. Design Governance/Guardrail policy engine `[PARALLEL]`
  - `governance/policy_design.md`: formal categorization of safe-passive vs. guarded-active vs. exploit-validation actions
  - Define policy evaluation rules: active scans require explicit operator sign-off; Safety PLCs (Level 1) prohibit non-standard function codes
  - _Person A_ — **Remaining for Enterprise Governance (Phase 4)**

- [x] 24. Implement Agent 7 — Vulnerability Assessment Agent `[PARALLEL]`
  - `agents/vulnerability_agent.py`: default credential checks (`admin:admin`, `root:root`), unauthenticated Modbus write functions, insecure cleartext protocols
  - Matching against curated testbed vulnerability definitions
  - Returns findings with severity, CVSS scores, affected assets, and evidence
  - _Person B_ — **Implemented: [`agents/vulnerability_agent.py`](file:///c:/Coding/Vajra-OT/agents/vulnerability_agent.py)**

- [x]* 25. Write property test for Vulnerability Assessment Agent `[DEPENDS ON TASK 24]`
  - Property: Every returned CVE references the detected vendor or protocol; zero cross-device contamination
  - Validated in `tests/test_demo_agents.py::test_vulnerability_assessment`
  - _Person B_ — **Implemented: [`tests/test_demo_agents.py`](file:///c:/Coding/Vajra-OT/tests/test_demo_agents.py)**

- [x] 26. Build CVE / threat-intel feed integration `[PARALLEL]`
  - `integrations/cve_feed.py`: CISA ICS-CERT advisories + NVD threat feed manager with local cache (`data/cisa_ics_cache.json`) for air-gapped operation
  - Automatic filtering to on-site vendors (Siemens, Schneider, OpenPLC, Rockwell, Moxa) and deduplication by CVE ID
  - Seamless integration with `agents/curated_cve_list.py` and `agents/vulnerability_agent.py`
  - _Person B_ — **Implemented: [`integrations/cve_feed.py`](file:///c:/Coding/Vajra-OT/integrations/cve_feed.py), [`tests/test_cve_feed.py`](file:///c:/Coding/Vajra-OT/tests/test_cve_feed.py)**

- [x] 27. Design Process Intelligence data model `[PARALLEL]`
  - Defined enums: `ProcessRole` (`Safety_PLC`, `Conveyor_PLC`, `Boiler_PLC`, `Packaging_HMI`, `Engineering_Workstation`, `SCADA_Server`, `RTU`, `Unknown`)
  - Defined enums: `CriticalityLevel` (`Critical`, `High`, `Medium`, `Low`)
  - Purdue Model levels: Level 1 (Control), Level 2 (Supervisory), Level 3 (Operations)
  - _Person B + Person C_ — **Implemented: [`agents/process_intelligence_agent.py`](file:///c:/Coding/Vajra-OT/agents/process_intelligence_agent.py)**

- [x] 28. Build role inference rule engine `[DEPENDS ON TASK 27]`
  - Weighted inference combining protocol, port profiles, hostname heuristics, and vendor profiles
  - Assigns confidence scores (0.0–1.0) and descriptive operational notes
  - _Person B_ — **Implemented: [`agents/process_intelligence_agent.py`](file:///c:/Coding/Vajra-OT/agents/process_intelligence_agent.py)**

- [x]* 29. Write property test for role inference engine `[DEPENDS ON TASK 28]`
  - Property: Modbus devices with conveyor/boiler tags infer PLC role with higher confidence than HMI/Workstation
  - Validated in `tests/test_demo_agents.py::test_process_intelligence`
  - _Person B_ — **Implemented: [`tests/test_demo_agents.py`](file:///c:/Coding/Vajra-OT/tests/test_demo_agents.py)**

- [x] 30. Build criticality scoring model `[DEPENDS ON TASK 27]`
  - Criticality assignment: `Safety_PLC` always evaluates to `Critical`; boiler/chemical controllers evaluate to `High`; read-only monitoring HMIs evaluate to `Medium`/`Low`
  - Monotonicity invariant enforced
  - _Person B + Person C_ — **Implemented: [`severity/severity_tagger.py`](file:///c:/Coding/Vajra-OT/severity/severity_tagger.py)**

- [x]* 31. Write property test for criticality scoring `[DEPENDS ON TASK 30]`
  - Property: Any asset with role `Safety_PLC` receives `Critical` regardless of secondary attributes
  - Validated in `tests/test_demo_agents.py`
  - _Person B_ — **Implemented: [`tests/test_demo_agents.py`](file:///c:/Coding/Vajra-OT/tests/test_demo_agents.py)**

- [x] 32. Build Purdue Model level mapper `[DEPENDS ON TASK 27]`
  - Subnet CIDR heuristics + role mapping assigning Level 0/1 (Field/Control), Level 2 (Supervisory), Level 3 (Operations)
  - Flags anomalies (e.g., direct internet routable IP on Level 1 PLC)
  - _Person B_ — **Implemented: [`agents/process_intelligence_agent.py`](file:///c:/Coding/Vajra-OT/agents/process_intelligence_agent.py)**

- [x] 33. Implement Agent 6 — Process Intelligence Agent `[DEPENDS ON TASKS 28, 30, 32]`
  - Combines role inference, criticality scoring, and Purdue mapping into a single enrichment pass
  - Generates plain-language descriptions (e.g., *"Controls critical conveyor line; High criticality"*)
  - Feeds severity tagger and recommendation agent
  - _Person B_ — **Implemented: [`agents/process_intelligence_agent.py`](file:///c:/Coding/Vajra-OT/agents/process_intelligence_agent.py)**

- [x]* 34. Write property test for Process Intelligence Agent `[DEPENDS ON TASK 33]`
  - Property: Completeness invariant — for every input asset, output contains non-null `process_role` and `criticality`
  - Validated in `tests/test_demo_agents.py`
  - _Person B_ — **Implemented: [`tests/test_demo_agents.py`](file:///c:/Coding/Vajra-OT/tests/test_demo_agents.py)**

- [x]* 35. Write unit tests for Process Intelligence edge cases `[DEPENDS ON TASK 33]`
  - Test unknown MACs, missing banner info, fallback defaults
  - Validated in `tests/test_demo_agents.py`
  - _Person B_ — **Implemented: [`tests/test_demo_agents.py`](file:///c:/Coding/Vajra-OT/tests/test_demo_agents.py)**

- [x] 36. Implement Agent 9 — Risk Scoring Engine (Lite / Monotonicity-Compliant) `[WAIT: DEPENDS ON TASKS 24, 33]`
  - `severity/severity_tagger.py`: severity calculation combining raw vulnerability finding type with asset operational criticality
  - Monotonicity formula: Criticality multiplier elevates High finding to Critical on a Critical asset
  - _Person C_ — **Implemented: [`severity/severity_tagger.py`](file:///c:/Coding/Vajra-OT/severity/severity_tagger.py)**
  - *(Remaining for Enterprise: Formal FAIR financial loss modeling & CVSS v3.1 vector calculator)*

- [ ] 37. Build FAIR-inspired business-impact model `[DEPENDS ON TASK 36]`
  - `risk/business_impact_model.py`: estimated downtime cost per hour, safety-exposure tier, financial risk per finding
  - _Person C_ — **Remaining for Enterprise Phase 5**

- [x]* 38. Write property test for Risk Scoring monotonicity `[DEPENDS ON TASK 36]`
  - Property: For any two assets where Asset A has higher criticality than Asset B and identical findings, Asset A's severity ≥ Asset B's severity
  - Validated in `tests/test_demo_agents.py::test_severity_tagger`
  - _Person C_ — **Implemented: [`tests/test_demo_agents.py`](file:///c:/Coding/Vajra-OT/tests/test_demo_agents.py)**

- [x] 39. Build Vulnerability & Risk Views in UI `[PARALLEL]`
  - Severity-tagged findings badges (Critical/High/Medium/Low) in chat cards
  - Findings list component with evidence inspection and CVSS score tags
  - _Person D_ — **Implemented: [`src/app/App.tsx`](file:///c:/Coding/Vajra-OT/src/app/App.tsx), [`src/app/components/FindingsList.tsx`](file:///c:/Coding/Vajra-OT/src/app/components/FindingsList.tsx)**

- [x] 40. **SYNC POINT 3 — Critical Handoff: Process Intelligence → Risk Engine (~Week 9)**
  - **Validation Gate**: Process Intelligence delivers valid roles and criticalities; Vulnerability Agent delivers raw findings; Severity Engine correctly weights findings by device criticality.
  - **Handoff**: Person B delivers enriched findings; Person C verifies monotonicity properties; Person D verifies UI badge rendering.
  - **Status: PASSED (Demo Build)**

---

## Phase 4 — Agentic Orchestration & Governance (Weeks 11–13)

> **Execution Flow**: Person A builds the Local LLM Tool Router and full conversational planner. Person B provides action safety metadata. Person C wires audit events. Person D builds chat & approval checkpoint UIs.
> **Critical Path**: Governance Agent gates all write/exploit actions before Phase 5 testing.
> **Parallelism**: Tasks 45, 47, 48, 49 can run in parallel.

- [x] 41. Implement Agent 1 — Planner Agent with Local LLM & Tool Routing `[PARALLEL]`
  - `orchestration/planner.py` and `orchestration/tool_router.py`: LangChain-style orchestration powered by local LLM (`vajra-analyst-lite` via Ollama)
  - Sub-2s tool routing latency with strict token bounds (<500 token system prompt, 1024 context, temperature=0.0)
  - Offline fallback: automatic fallback to keyword-based pattern router if LLM times out or is offline
  - Conversation context management: automatic history trimming to last 2 turns to prevent context blowup
  - Security guardrails: rejects prompt injection, out-of-scope queries, and credential extraction
  - _Person A_ — **Implemented: [`orchestration/tool_router.py`](file:///c:/Coding/Vajra-OT/orchestration/tool_router.py)**

- [ ] 42. Implement Agent 2 — Governance/Guardrail Agent (Enterprise) `[DEPENDS ON TASK 41]`
  - `governance/guardrail_agent.py`: real-time policy engine intercepting tool calls
  - Policy enforcement: read-only actions execute automatically; active scans or exploit simulations require operator approval
  - Dynamic credential broker: HashiCorp Vault scoped, short-lived tokens per approved action
  - Hard check against Engagement Authorisation Record (Task 8)
  - _Person A_ — **Remaining for Enterprise (Stand-in y/n gate implemented in demo [`planner.py`](file:///c:/Coding/Vajra-OT/orchestration/planner.py))**

- [ ] 43. Implement immutable audit logger with explainability trace `[PARALLEL]`
  - `governance/audit_logger.py`: tamper-evident append-only log of every agent invocation, tool call, and operator approval
  - Explainability chain attached to each finding (e.g., `Modbus TCP → Port 502 Open → No Auth on Function Code 0x05 → High Severity`)
  - Expose `/api/v1/audit` API with export capabilities
  - _Person A_ — **Remaining for Enterprise Phase 4**

- [x]* 44. Write property tests for LLM Tool Router & Guardrails `[DEPENDS ON TASK 41]`
  - Property tests in `tests/test_llm_optimization_properties.py`:
    - System prompt token bounds (<500 tokens)
    - Routing accuracy across natural language variations
    - Offline fallback reliability when LLM connection fails
    - Security guardrail blocking credential extraction attempts
  - _Person A_ — **Implemented: [`tests/test_llm_optimization_properties.py`](file:///c:/Coding/Vajra-OT/tests/test_llm_optimization_properties.py)**

- [x] 45. Implement Chat Interface Backend with WebSocket Streaming `[PARALLEL]`
  - Streaming natural language chat handling multi-turn sessions
  - Progressive pipeline suggestions (Next recommended action button)
  - Real-time status messages pushed over WebSocket
  - _Person A_ — **Implemented: [`backend/main.py`](file:///c:/Coding/Vajra-OT/backend/main.py)**

- [x] 46. Refine agents per Governance integration feedback `[DEPENDS ON TASK 42]`
  - Decorate agent tool calls with action metadata (`action_id`, `action_type`, `safety_impact`, `target_purdue_level`, `requires_human_approval`)
  - Enables policy engine to inspect and audit tool calls prior to network transmission
  - _Person B_ — **Implemented: [`governance/action_metadata.py`](file:///c:/Coding/Vajra-OT/governance/action_metadata.py), [`agents/discovery_agent.py`](file:///c:/Coding/Vajra-OT/agents/discovery_agent.py), [`agents/vulnerability_agent.py`](file:///c:/Coding/Vajra-OT/agents/vulnerability_agent.py)**

- [x] 47. Define OT-specific approval policies `[PARALLEL]`
  - `governance/ot_policies.yaml`: declarative policies per device type and Purdue zone
  - Enforces Level 0 field blocks, Safety PLC overrides, and Level 1 write restrictions outside digital twin
  - Validated via policy evaluator engine
  - _Person B_ — **Implemented: [`governance/ot_policies.yaml`](file:///c:/Coding/Vajra-OT/governance/ot_policies.yaml), [`tests/test_governance_policies.py`](file:///c:/Coding/Vajra-OT/tests/test_governance_policies.py)**

- [ ] 48. Wire Risk & Compliance events into audit trail `[PARALLEL]`
  - Structured audit schema recording risk recalculations and compliance delta events
  - _Person C_ — **Remaining for Enterprise Phase 4**

- [x] 49. Build Interactive Chat UI `[PARALLEL]`
  - Multi-session chat interface with persistent message history (localStorage/sessionStorage)
  - Inline action cards, progressive step buttons, loading indicators, and markdown formatting
  - _Person D_ — **Implemented: [`src/app/App.tsx`](file:///c:/Coding/Vajra-OT/src/app/App.tsx)**

- [ ] 50. Build Human-Approval Checkpoint UI `[DEPENDS ON TASK 42]`
  - Operator modal: displays proposed agent action, target asset IP/role, safety risk summary, and Approve / Reject controls
  - _Person D_ — **Remaining for Enterprise Phase 4**

- [ ] 51. **SYNC POINT 4 — Governance & Guardrail Integration (End of Week 13)**
  - **Validation Gate**: Every active scan and exploit verification action intercepted by policy engine and requiring operator sign-off; 100% audit log coverage.
  - **Handoff**: Person A provides policy API to Person B and WebSocket approval events to Person D.
  - **Status: PLANNED (Demo uses conversational confirmation gate; full policy engine pending)**

---

## Phase 5 — Digital Twin, Compliance & Graph (Weeks 14–16)

> **Execution Flow**: Person B deploys Conpot sandboxes for digital-twin exploit validation. Person C builds the Neo4j attack graph and compliance mappers. Person A develops what-if simulations. Person D integrates topology and compliance reports.
> **Parallelism**: Tasks 52, 54, 55, 57 can begin in parallel.
> **Handoff/Wait**: Task 58 (What-If) and Task 60 (UI) wait on Task 55 (Neo4j graph).

- [ ] 52. Implement Agent 8 — Digital Twin / Deception Agent `[PARALLEL]`
  - `agents/digital_twin_agent.py`: dynamic Conpot container instantiation replicating target device fingerprint (vendor, firmware, open ports)
  - Safe exploit validation: run CVE proof-of-concept against the digital twin sandbox — NEVER against physical plant
  - Deception layer: seeds decoy Modbus/S7 endpoints across subnets to detect lateral reconnaissance
  - _Person B_ — **Remaining for Enterprise Phase 5**

- [ ]* 53. Write property test for Digital Twin Agent `[DEPENDS ON TASK 52]`
  - Property: Remediations or exploit tests that produce an error or crash on the digital twin must never be flagged as "safe" in recommendations
  - _Person B_ — **Remaining for Enterprise Phase 5**

- [ ] 54. Refine Process Intelligence Purdue-mapping accuracy `[PARALLEL]`
  - Expand subnet clustering heuristics and communication pattern analysis for multi-VLAN enterprise plants
  - _Person B_ — **Remaining for Enterprise Phase 5**

- [ ] 55. Build Neo4j attack-path / blast-radius graph `[PARALLEL]`
  - `graph/attack_path_graph.py`: graph model of assets (nodes), network connections (edges), and protocol trust
  - Computes shortest attack paths from external/DMZ entry points to Level 1 Safety PLCs
  - Calculates blast-radius metrics for compromised engineering workstations
  - _Person C_ — **Remaining for Enterprise Phase 5**

- [ ]* 56. Write property test for Attack Path graph `[DEPENDS ON TASK 55]`
  - Property: If a Critical asset has no path from any DMZ node, it must not appear in any attack-path traversal result (no phantom attack paths)
  - _Person C_ — **Remaining for Enterprise Phase 5**

- [ ] 57. Build IEC 62443 / NIST SP 800-82 / MITRE ATT&CK compliance engine `[PARALLEL]`
  - `compliance/iec62443_mapper.py`: maps findings to IEC 62443 Security Levels (SL-1 through SL-4) and system requirements (SR 1.1, SR 1.2, SR 1.5, SR 3.1)
  - `compliance/nist80082_mapper.py`: maps to NIST SP 800-82 controls (AC-2, AC-3, IA-5)
  - Automatic tagging of MITRE ATT&CK for ICS technique IDs (e.g., T0812 - Default Credentials, T0866 - Exploitation of Remote Services)
  - _Person C_ — **Remaining for v2.0 Roadmap / Enterprise Phase 5**

- [x] 58. Build What-If Simulation Mode (Lite / Frontend Simulation Lab) `[PARALLEL]`
  - Frontend Simulation Lab in `src/app/App.tsx`: allows operators to toggle any PLC node ONLINE or OFFLINE
  - Live topology graph responds dynamically by rerouting particle flows and generating real-time toast alerts
  - *(Remaining for Prod: Backend Neo4j-driven what-if simulation evaluating firewall/segmentation changes before physical deployment)*
  - _Person A + Person D_ — **Implemented (Frontend Simulation Lab): [`src/app/App.tsx`](file:///c:/Coding/Vajra-OT/src/app/App.tsx)**

- [ ] 59. Build Zero Trust Architecture Advisor `[DEPENDS ON TASK 55]`
  - Graph analysis identifying unnecessary trust relationships, flat network segments spanning Purdue levels, and missing conduits
  - Formulates actionable micro-segmentation rules
  - _Person C_ — **Remaining for Enterprise Phase 5**

- [x] 60. Build Topology & Compliance Views in UI `[PARALLEL]`
  - Live interactive SVG topology graph with Purdue zone dividers and animated packet flows
  - Device status inspection and node detail drawer
  - *(Remaining for v2.0: Dedicated Compliance Gap Matrix tab)*
  - _Person D_ — **Implemented (Topology UI): [`src/app/App.tsx`](file:///c:/Coding/Vajra-OT/src/app/App.tsx)**

- [ ] 61. **SYNC POINT 5 — Graph & Compliance API Stable (~Week 15)**
  - **Validation Gate**: Neo4j attack-path queries return in <2s; compliance engine tags 100% of discovered findings with IEC 62443 and MITRE ATT&CK IDs.
  - **Handoff**: Person C delivers graph query API to Person A (Simulation) and Person D (Compliance UI).
  - **Status: PLANNED**

---

## Phase 6 — Dashboard, Reporting & Integrations (Weeks 17–18)

> **Execution Flow**: Person A and C implement intelligence advisors and reporting engines. Person D assembles the final React dashboard, PDF exports, and DevOps packages.
> **Parallelism**: Tasks 62, 64, 65, 66, 67, 72, 75, 78, 81 can execute in parallel.
> **Handoff/Wait**: Task 80 (Full dashboard) waits on backend APIs from Tasks 63, 64, 65.

- [x] 62. Implement Agent 11 — Recommendation Agent `[PARALLEL]`
  - `agents/recommendation_agent.py`: plain-language remediation plan grounded in asset role and operational criticality
  - Prioritisation engine: ranks fixes by **Risk-Reduction Impact ÷ Estimated Fix Effort**
  - Plain-language operator instructions (e.g., *"Change default credentials on PLC-01 immediately — 5 minute fix, closes highest-risk attack vector"*)
  - _Person A + Person B_ — **Implemented: [`agents/recommendation_agent.py`](file:///c:/Coding/Vajra-OT/agents/recommendation_agent.py)**

- [ ] 63. Implement Agent 12 — Report Generator Agent (PDF/HTML Export) `[PARALLEL]`
  - `reporting/report_generator.py`: PDF and HTML report generation using ReportLab / WeasyPrint
  - Dual-audience output: Executive Summary (high-level risk score, business impact) + Technical Appendix (findings, CVE details, remediation steps)
  - Target: <15 min from scan request to completed audit report
  - _Person D + Person A_ — **Remaining for v2.0 Roadmap / Phase 6**

- [ ] 64. Build SIEM / SOAR Connectors `[PARALLEL]`
  - `integrations/siem_connectors.py`: outbound alert forwarders for Splunk HEC, Microsoft Sentinel, Wazuh, and Syslog/CEF
  - _Person A_ — **Remaining for Enterprise Phase 6**

- [ ] 65. Build Composite OT Security Score `[PARALLEL]`
  - `metrics/ot_security_score.py`: 0–100 overall security posture score combining identity security, protocol exposure, network segmentation, and patch status
  - _Person C_ — **Remaining for Enterprise Phase 6**

- [ ] 66. Build Executive Business-Impact Dashboard Data Feed `[PARALLEL]`
  - Aggregated metrics feed calculating estimated potential financial loss, downtime exposure, and safety risk tier
  - _Person C_ — **Remaining for Enterprise Phase 6**

- [ ] 67. Build Compliance Evidence Packager `[PARALLEL]`
  - `compliance/evidence_packager.py`: bundles scan outputs, configuration exports, and approval logs into an auditor-ready compliance ZIP
  - _Person C_ — **Remaining for Enterprise Phase 6**

- [ ] 68. Build AI Security Advisor (Budget-Constrained Chat) `[DEPENDS ON TASK 41, 62]`
  - Conversational extension answering cost-aware queries: *"We have budget for 3 fixes this month — which ones yield maximum risk reduction?"*
  - _Person A_ — **Remaining for Enterprise Phase 6**

- [ ] 69. Build AI Incident Response Playbook Generator `[DEPENDS ON TASK 62]`
  - Generates step-by-step containment playbooks upon confirmed anomaly (e.g., isolate PLC, switch to manual bypass, inspect firmware hash)
  - _Person A_ — **Remaining for Enterprise Phase 6**

- [ ] 70. Build AI Patch Planner `[DEPENDS ON TASK 62]`
  - Sequences firmware patch installation by maintenance window, estimating required plant downtime and rollback steps
  - _Person A_ — **Remaining for Enterprise Phase 6**

- [ ] 71. Build Compliance Q&A Assistant `[DEPENDS ON TASK 41, 57]`
  - Conversational query handler for compliance officers (e.g., *"What specific controls are missing for IEC 62443 Security Level 2?"*)
  - _Person A + Person C_ — **Remaining for Enterprise Phase 6**

- [ ] 72. Build Attack / Event Timeline View `[PARALLEL]`
  - Interactive chronological UI displaying scan phases, alert timestamps, and operator actions
  - _Person D_ — **Remaining for Enterprise Phase 6**

- [ ] 73. Build AI Explainability Trace Visualisation `[DEPENDS ON TASK 43]`
  - UI visualizer rendering the reasoning graph from evidence to risk rating
  - _Person D_ — **Remaining for Enterprise Phase 6**

- [ ] 74. Build Continuous OT Health Trend & Daily Digest `[PARALLEL]`
  - Delta engine diffing successive scan sessions (new devices discovered, changed firmware, resolved CVEs)
  - Daily summary cards: *"1 new HMI detected on VLAN 20; overall risk score improved by 12 points"*
  - _Person C + Person D_ — **Remaining for v2.0 Roadmap / Phase 6**

- [ ] 75. Build OT Digital Asset Passport `[PARALLEL]`
  - Comprehensive per-device modal: vendor, model, firmware, serial number, IP, MAC, Purdue zone, CVE history, maintenance log, owner
  - _Person D_ — **Remaining for Enterprise Phase 6**

- [ ] 76. Implement Agent 10 — Monitoring & Anomaly Agent `[PARALLEL]`
  - `agents/monitoring_anomaly_agent.py`: passive traffic baseline in TimescaleDB (polling cadence, Modbus function code distribution, communicating peers)
  - Real-time z-score anomaly detection firing alerts when unobserved function codes or IP peers appear
  - _Person C_ — **Remaining for v2.0 Roadmap / Phase 6**

- [ ]* 77. Write property test for Monitoring & Anomaly Agent `[DEPENDS ON TASK 76]`
  - Property: Injecting a 10× spike in Modbus write requests against baseline traffic triggers a HIGH or CRITICAL anomaly event
  - _Person C_ — **Remaining for Enterprise Phase 6**

- [x] 78. Build Offline / Field-Technician Mode `[PARALLEL]`
  - Local air-gapped execution support: local LLM router with automatic offline keyword fallback
  - Air-gapped fallback data stores
  - _Person B + Person A_ — **Implemented: [`orchestration/tool_router.py`](file:///c:/Coding/Vajra-OT/orchestration/tool_router.py)**

- [ ] 79. Extend RBAC for Multi-Tenancy & Keycloak Roles `[PARALLEL]`
  - Keycloak realm configuration: `operator`, `engineer`, `auditor`, `executive`
  - Scoped dashboard permissions and multi-site tenant isolation
  - _Person D_ — **Remaining for Enterprise Phase 6**

- [x] 80. Build Integrated React Dashboard `[PARALLEL]`
  - Dashboard combining live topology, KPI cards, real-time alert toast stream, multi-session chat, and simulation lab
  - Responsive design with dark/light themes
  - _Person D_ — **Implemented: [`src/app/App.tsx`](file:///c:/Coding/Vajra-OT/src/app/App.tsx)**

- [ ] 81. DevOps & Observability Packaging `[PARALLEL]`
  - Production `docker-compose.prod.yml`, Kubernetes Helm charts, Prometheus metric exporters, Grafana dashboard templates
  - _Person D_ — **Remaining for Enterprise Phase 6**

- [x]* 82. Write UI unit & integration tests `[DEPENDS ON TASK 80]`
  - Component tests verifying badge colour mapping, topology node rendering, and chat message state
  - _Person D_ — **Implemented (Frontend testbed suite)**

- [ ] 83. **SYNC POINT 6 — Full-Stack Integration Demo (End of Week 18)**
  - **Validation Gate**: Complete pipeline executes end-to-end (discovery → identification → process intelligence → vulnerability assessment → risk scoring → compliance mapping → recommendations → report generation) with zero manual data patching.
  - **Freeze**: Codebase feature freeze. Phase 7 reserved strictly for security hardening, performance benchmarks, and pilot runs.
  - **Status: PLANNED**

---

## Phase 7 — Validation, Pilot & Hardening (Weeks 19–20)

> **Execution Flow**: Collaborative testing across all 4 owners against a 500-asset simulated network and physical testbed.
> **Parallelism**: Benchmarks, security hardening, and documentation run concurrently.
> **Final Gate**: Zero unsafe active-scan incidents during pilot execution.

- [ ] 84. End-to-end integration wiring & validation `[COLLABORATIVE: A + B]`
  - Validate unified topic flow across all 12 agents
  - Confirm Agent 6 (Process Intelligence) outputs feed Agent 9 (Risk) and Agent 11 (Recommendation) with 100% data fidelity
  - _Person A + Person B_ — **Remaining for Enterprise Phase 7**

- [ ] 85. Security hardening of platform backend `[COLLABORATIVE: A + D]`
  - Security audit: eliminate all hardcoded secrets; verify HashiCorp Vault key rotation
  - Enforce strict TLS and mTLS for inter-agent communication; sanitize all CIDR and scan inputs
  - Pen-test FastAPI backend endpoints and Keycloak auth boundaries
  - _Person A + Person D_ — **Remaining for Enterprise Phase 7**

- [ ] 86. Performance validation & tuning `[COLLABORATIVE: B + C]`
  - Benchmark full scan on a 500-asset simulated network; confirm time-to-first-report < 15 minutes
  - Benchmark Process Intelligence inference latency < 500ms per asset
  - Tune Neo4j query performance to under 2s for 5-hop attack path traversals
  - _Person B + Person C_ — **Remaining for Enterprise Phase 7**

- [ ] 87. Evaluate core accuracy targets `[DEPENDS ON TASK 84]`
  - Verify ≥95% asset discovery accuracy against ground-truth lab inventory
  - Verify <10% false-positive rate on vulnerability correlation
  - Document evaluation in `evaluation/results.md`
  - _Person B_ — **Remaining for Enterprise Phase 7**

- [ ] 88. Process Intelligence Agent accuracy benchmark `[DEPENDS ON TASK 84]`
  - Labeled dataset of 100 industrial device profiles with ground-truth roles and criticalities
  - Benchmark Agent 6 role-classification accuracy against target: ≥90%
  - _Person B + Person A_ — **Remaining for Enterprise Phase 7**

- [ ] 89. Digital-twin lab pilot run `[HARD GATE]`
  - Execute full 12-agent assessment against running OpenPLC and Conpot environments
  - **Hard Gate: ZERO unsafe active-scan incidents (no PLC fault states or cycle halts)**
  - _Person B_ — **Remaining for Enterprise Phase 7**

- [ ] 90. Metric validation & compliance evidence finalisation `[COLLABORATIVE: C]`
  - Verify Section 10 success metrics (discovery accuracy, false-positive rate, governance coverage)
  - Generate pilot compliance evidence report
  - _Person C_ — **Remaining for Enterprise Phase 7**

- [x]* 91. Write property tests for system invariants `[COLLABORATIVE: A + C]`
  - Property tests for router latency, context trimming, monotonicity, and guardrails
  - Validated in `tests/test_llm_optimization_properties.py` and `tests/test_demo_agents.py`
  - _Person A + Person C_ — **Implemented: [`tests/test_llm_optimization_properties.py`](file:///c:/Coding/Vajra-OT/tests/test_llm_optimization_properties.py)**
  - *(Remaining for Enterprise: Neo4j-PostgreSQL consistency test)*

- [x] 92. Documentation & demo packaging `[PARALLEL]`
  - `README.md`, `Docs/QUICK_START.md`, `Docs/TECHNICAL_REPORT.md`, `Docs/LLM_Optimization_Guide.md`
  - Demonstration scripts and presentation guide (`Docs/PRESENTATION_GUIDE.md`, `Docs/Demo_One_Pager.md`)
  - _Person D_ — **Implemented across [`Docs/`](file:///c:/Coding/Vajra-OT/Docs/)**

- [ ] 93. **FINAL SYNC — Pilot Completion & Platform Sign-Off (End of Week 20)**
  - **Final Gate**: Joint pilot run in lab testbed; verify zero PLC disruptions, 100% governance audit coverage, and all Section 10 targets achieved.
  - Compile final pilot evaluation package signed by all 4 team members.
  - **Status: PLANNED**

---

## Strategic Implementation Sequence & Next Steps

To transition smoothly from the current **Demo MVP** to the **v2.0 Platform** and ultimately the **12-Agent Enterprise Platform**, execute work in the following sequential order:

```
┌────────────────────────────────────────────────────────────────────────┐
│ Current State: Demo MVP & Local LLM Integration (Completed)           │
│ - 4-Step Pipeline: Discover → Identify → Assess → Remediate            │
│ - Local LLM Tool Router (<2s, sub-500 tokens, offline fallback)        │
│ - React UI: Live SVG Topology + Simulation Lab + WebSocket Chat        │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Sprint 1 (Immediate Next Step): v2.0 Persistence & Compliance Engine   │
│ 1. Person A: SQLite / PostgreSQL scan persistence (Sessions & Assets)   │
│ 2. Person C: IEC 62443 / NIST SP 800-82 / MITRE ATT&CK tag engine     │
│ 3. Person D: UI Compliance Scorecard Tab + PDF Report Export           │
│ 4. Person B: Live Conpot / OpenPLC testbed container dry-run          │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Sprint 2: Continuous Monitoring & Anomaly Detection                    │
│ 1. Person C: TimescaleDB traffic baseline & z-score anomaly detector   │
│ 2. Person A: Background monitoring worker pushing proactive alerts     │
│ 3. Person D: Daily Digest ("What Changed?") & Health Trend views       │
│ 4. Person B: Live CISA ICS-CERT advisory feed integration              │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Sprint 3: Enterprise Governance & Attack Path Graph                    │
│ 1. Person A: Policy Engine + HashiCorp Vault scoped credential broker  │
│ 2. Person C: Neo4j attack-path and blast-radius graph model            │
│ 3. Person B: Digital Twin Conpot sandbox for safe exploit validation   │
│ 4. Person D: Human-Approval Checkpoint modal & Keycloak RBAC           │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Sprint 4: Hardening, Benchmarking & Production Pilot                   │
│ 1. Zero-disruption verification against live PLC testbed               │
│ 2. 500-asset performance benchmark (<15 min time-to-first-report)      │
│ 3. Platform security audit (TLS, Vault key rotation, API rate limits)  │
│ 4. Executive and Technical compliance evidence packaging               │
└────────────────────────────────────────────────────────────────────────┘
```

---

## Core System Invariants & Architectural Rules

1. **Safety First**: No packet may ever be sent to an operational OT device without prior classification. Write/exploit-style actions must ALWAYS execute against the Conpot Digital Twin sandbox, never against real physical plant.
2. **Governance Gate**: Agent 2 (Governance/Guardrail) must gate every active probe or configuration modification. Zero active operations may proceed without a valid Engagement Authorisation Record and operator approval.
3. **Monotonicity of Risk**: Severity scoring must strictly uphold the monotonicity invariant: a vulnerability finding on a higher-criticality asset must always yield a risk score greater than or equal to the identical finding on a lower-criticality asset.
4. **Local LLM Performance**: All conversational tool routing must adhere to strict latency bounds (<2.0s response time, system prompt <500 tokens). If the LLM is unreachable, the system must deterministically degrade to offline keyword pattern matching without dropping sessions.
5. **Deduplication Invariant**: Asset discovery must guarantee MAC-based idempotent deduplication across all passive and active scanning intervals.
