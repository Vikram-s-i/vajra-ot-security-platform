# Implementation Plan: Vajra-OT — 12-Agent Agentic OT/ICS Security Assessment Platform

## Overview

Vajra-OT is a safety-first, governed, 12-agent AI platform for passive and guarded-active OT/ICS
security assessment and continuous assurance. Built on LangGraph + LangChain + MCP orchestration,
it discovers assets, fingerprints them, infers *what each device actually does* in the process
(Process Intelligence), performs non-disruptive vulnerability assessment, validates suspected
exploits against a digital twin (never production), quantifies business risk, maps every finding
to IEC 62443 / NIST SP 800-82 / MITRE ATT&CK for ICS, and produces dual-audience (technical +
executive) reports — all through a conversational interface with a human approval checkpoint on
every write/exploit-style action.

This plan corrects and supersedes the previous draft: it aligns agent numbering/names, phase
boundaries, and team ownership to the three source documents (Detailed Proposal, System
Architecture, Team Execution Plan), and adds several agents/features that were designed but
missing from the previous task breakdown (explicit Planner Agent, real approval-gated Governance
Agent, chat interface + approval-checkpoint UI, SIEM/SOAR connectors, What-If Simulation, and the
full "Additional Core-Scope Intelligence Features" set).

**Tech Stack:** FastAPI · LangGraph · LangChain · MCP tool-calling · Neo4j · PostgreSQL ·
TimescaleDB/InfluxDB · Kafka/Redis Streams · React/Next.js/Tailwind/Recharts-D3 · Conpot (digital
twin) · Nmap/Masscan/Scapy/PyModbus/python-opcua/pysnmp/Suricata · Keycloak (RBAC/SSO) ·
HashiCorp Vault (scoped credentials) · Grafana/Prometheus · ReportLab/WeasyPrint · Ollama (local
LLM, air-gapped default) with optional cloud model for executive summarisation.

**Success Targets (Section 10 of the proposal):**
- ≥95% asset discovery accuracy (testbed)
- <10% false-positive rate on vulnerability findings
- <15 min mean time from scan request to first report (50-device testbed)
- 0 unsafe active-scan incidents (PLC/RTU disruptions) during testing
- 100% governance coverage — every write/exploit-style action logged and human-approval-gated
- Every finding mapped to at least one of IEC 62443 / NIST SP 800-82 / MITRE ATT&CK for ICS
- ≥90% Process Intelligence role-classification accuracy on a labeled test set

---

## Team Roles (matches the official 4-Person Team Execution Plan)

- **Person A — Backend & Agent Orchestration Lead**
  FastAPI backend, LangGraph/LangChain orchestration, MCP tool-calling, **Planner Agent**,
  **Governance/Guardrail Agent**, WebSocket streaming, chat interface backend, SIEM/SOAR backend
  connectors, What-If Simulation backend, Report Generator backend.
- **Person B — OT/Protocol & Process Intelligence Specialist**
  Testbed/lab setup, Discovery Agent, Asset Identification Agent, Protocol Detection Agent,
  Vulnerability Assessment Agent, Digital Twin/Deception Agent, **Process Intelligence Agent**
  (Agent 12), offline/field-technician mode.
- **Person C — Data, Risk & Compliance Engineer**
  PostgreSQL/Neo4j/TimescaleDB schema design, Risk & Compliance Agent, CVSS/MITRE ATT&CK
  ICS/IEC 62443/NIST 800-82 mapping, Monitoring & Anomaly Agent (data side), CVE/threat-intel
  feed, attack-path graph, OT Security Score, compliance evidence packaging.
- **Person D — Frontend, DevOps & Reporting Engineer**
  React/Next.js dashboard, topology/risk visualisations, chat UI, approval-checkpoint UI,
  Docker/Kubernetes packaging, Keycloak/Vault setup, Grafana/Prometheus observability,
  report/export UI, multi-tenant RBAC views.

---

## Corrected 12-Agent Roster

> The previous task list numbered agents up to "Agent 13" and treated Governance as an
> afterthought bolted onto an "Audit Trail Agent." Per the System Architecture doc, Vajra-OT has
> exactly **12 agents**, and Governance/Guardrail is a first-class agent that gates every other
> agent's write/exploit-style actions — not just a logger.

| # | Agent | Responsibility | Owner |
|---|-------|-----------------|-------|
| 1 | Planner Agent | Decomposes a natural-language request into an ordered task graph; hands each step to the Governance Agent before execution. | Person A |
| 2 | Governance / Guardrail Agent | Policy engine, scoped short-lived credentials (Vault), human-approval checkpoints, immutable audit logging, explainability trace. | Person A |
| 3 | Discovery Agent | Passive traffic listening (SPAN/ARP) + optional rate-limited guarded-active discovery (Nmap/ICMP/SNMP). | Person B |
| 4 | Asset Identification Agent | Banner grabbing, Modbus device ID, OPC UA browse, SNMP walk → vendor/model/firmware. | Person B |
| 5 | Protocol Detection Agent | Classifies Modbus TCP, PROFINET, EtherNet/IP, OPC UA, MQTT, DNP3, BACnet traffic. | Person B |
| 6 | Process Intelligence Agent (NEW) | Infers functional role (Conveyor PLC, Boiler PLC, Safety PLC, Packaging HMI, Historian, Engineering WS, SCADA, RTU, etc.), operational criticality, and Purdue Model level / production-line mapping from topology, tags, and comms patterns. | Person B |
| 7 | Vulnerability Assessment Agent | CVE matching, default credentials, weak/missing auth, insecure protocol usage, misconfiguration. | Person B |
| 8 | Digital Twin / Deception Agent | Conpot-based sandbox mirroring a suspect device's fingerprint to validate hypotheses safely; also seeds decoy endpoints for the deception layer. | Person B |
| 9 | Risk & Compliance Agent | CVSS + MITRE ATT&CK for ICS + FAIR-inspired business-impact scoring; maps findings to IEC 62443 / NIST SP 800-82 / NERC CIP. | Person C |
| 10 | Monitoring & Anomaly Agent | Continuous passive behavioural baseline, deviation detection, decoy-triggered alerts, graph-delta ("what changed") computation. | Person C |
| 11 | Recommendation Agent | Prioritised technical remediation plans + plain-language executive summaries; powers the AI Security Advisor, Patch Planner, and Incident Response Playbook Generator. | Person A / Person D (reporting layer) |
| 12 | Report Generator Agent | PDF/HTML/CSV exports, compliance-ready evidence packages. | Person D |

**Hard dependency:** Agent 6 (Process Intelligence) output — role, criticality, Purdue level —
must feed Agent 9 (Risk & Compliance) before risk scores can be trusted. This is Sync Point 2
below and is a hard gate, not a suggestion.

---

## Phase 1 — Foundations & Passive Discovery (Weeks 1–3)

- [ ] 1. Initialize monorepo and dev environment
  - Set up Git monorepo with `agents/`, `orchestration/`, `governance/`, `api/`, `graph/`,
    `compliance/`, `risk/`, `integrations/`, `reporting/`, `dashboard/`, `devops/`,
    `observability/`, `testbed/`, `tests/` directories (per the Repository Structure in the
    System Architecture doc)
  - Configure Python 3.11+ virtual environment with `pyproject.toml`
  - Add `.env.example` with all required secrets placeholders
  - GitHub Actions CI + pre-commit hooks (lint/format/test gates)
  - _Person A_

- [ ] 2. Write requirements sign-off document
  - Finalise scope/objectives doc with stakeholders (Section 2 of the proposal)
  - _Person A_

- [ ] 3. Containerize core infrastructure services
  - `docker-compose.dev.yml` with placeholder services for PostgreSQL, Neo4j, TimescaleDB,
    Redis/Kafka, Keycloak, Vault
  - Add health-check endpoints for each service
  - Document port mappings and volume mounts in `infra/README.md`
  - _Person A_

- [ ] 4. Bootstrap FastAPI application skeleton
  - `backend/main.py` with lifespan hooks for DB/broker connections
  - `/health` and `/ready` endpoints, API versioning (`/api/v1`)
  - Structured JSON logging with correlation IDs
  - _Person A_

- [ ] 5. Build and document the isolated OT testbed
  - Deploy virtual PLCs (OpenPLC / Siemens S7-1200 emulator), Conpot honeypots, and a simulated
    SCADA/HMI on an isolated VLAN
  - Document topology and planted-device ground truth for later accuracy evaluation
  - _Person B_
  - _Note: this must exist before the Discovery Agent can be tested — serial within Person B's
    own track only; does not block A/C/D._

- [ ] 6. Implement Agent 3 — Discovery Agent (passive-first)
  - SPAN/mirror-port traffic listening, ARP/mDNS observation, zero-risk fingerprinting
  - Guarded-active mode stub: rate-limited Nmap/Modbus/OPC UA queries, per-device-class safety
    profiles, automatic back-off on error responses — **opt-in only, disabled by default**
  - Publishes discovered hosts to `assets.discovered` topic
  - _Person B_
  - _Requirements: ≥95% asset discovery accuracy; zero unsafe active-scan incidents_

- [ ]* 7. Write property test for Discovery Agent
  - **Property: For any network segment with N hosts, the discovered asset count ≤ N (no
    phantom hosts), and zero active packets are sent while in passive mode**
  - **Validates: Asset discovery accuracy + passive-safety requirement**
  - _Person B_

- [ ] 8. Design and enforce the engagement authorisation record (safety gate)
  - Data model + PostgreSQL table for a per-engagement, scoped, written authorisation record
    (asset owner sign-off)
  - Discovery/Vulnerability/Digital-Twin agents must check for a valid authorisation record
    before any guarded-active or exploit-validation action is permitted
  - _Person A + Person C_
  - _Requirements: Section 8 (Safety, Legal & Ethical Considerations) — active scans blocked
    without authorisation_

- [ ] 9. Initialize database schemas (draft)
  - PostgreSQL: `assets`, `findings`, `scan_sessions`, `reports`, `audit_log`,
    `authorisation_records` tables (draft)
  - TimescaleDB: `telemetry_events` hypertable with retention policy
  - Neo4j: draft node/edge types for the asset & attack-path graph
  - _Person C_

- [ ] 10. Build Next.js frontend shell
  - Next.js App Router project under `dashboard/` with Tailwind
  - Placeholder Keycloak OIDC auth screens
  - Basic layout/navigation shell (Dashboard, Assets, Vulnerabilities, Compliance, Reports, Chat,
    Audit)
  - _Person D_

- [ ]* 11. Write integration smoke tests for infrastructure
  - Verify connectivity to all services from the FastAPI app; assert health checks return 200
  - _Person C_

- [ ] 12. **SYNC POINT — End of Phase 1 demo**
  - Basic asset inventory (from Discovery Agent, Person B) loads into Person C's schema and
    renders in Person D's frontend shell
  - Confirm passive capture against the testbed lists all planted devices with zero active
    packets sent
  - Phase 1 Checkpoint — ask the user if questions arise.

---

## Phase 2 — Identification & Protocol Layer (Weeks 4–6)

- [ ] 13. Implement LangGraph orchestration scaffold (no governance yet)
  - `orchestration/planner_stub.py` — early LangGraph `StateGraph` with a mock task graph across
    Discovery/Identification/Protocol nodes
  - Define `AgentState` TypedDict: `session_id`, `assets`, `findings`, `messages`, `next_agent`
  - _Person A_
  - _Depends on: Discovery Agent output shape (Phase 1) for endpoint/state design_

- [ ] 14. Build REST/WebSocket API for asset & protocol data
  - `api/assets.py`, `api/protocols.py` — pagination, filters, response schemas
  - `api/ws_progress.py` — WebSocket channel stub for streaming scan progress to the dashboard
  - _Person A_

- [ ] 15. Implement Agent 4 — Asset Identification Agent
  - Banner grabbing, Modbus device ID, OPC UA browse, SNMP walk → vendor/model/firmware
  - Consumes `assets.discovered`, deduplicates by MAC + IP, persists to PostgreSQL `assets`
  - Emits to `assets.inventory` topic
  - _Person B_
  - _Depends on: Phase 1 Discovery Agent (serial continuation within Person B's track)_

- [ ]* 16. Write property test for Asset Identification Agent
  - **Property: For any set of discovery events with duplicate MACs, the inventory count equals
    the number of unique MACs (idempotent deduplication)**
  - _Person B_

- [ ] 17. Implement Agent 5 — Protocol Detection Agent
  - Parsers for Modbus/TCP, DNP3, EtherNet/IP, PROFINET, BACnet, MQTT, OPC UA
    (passive sniff + banner grab; Suricata protocol-aware IDS rules)
  - Updates asset records with `protocol` field
  - _Person B_

- [ ]* 18. Write property test for Protocol Detection Agent
  - **Property: For any valid Modbus frame, parsing then re-serializing produces an equivalent
    frame (round-trip)**
  - _Person B_

- [ ] 19. Finalise PostgreSQL schema for assets/protocols
  - `db/schema_v2.sql` matching A's confirmed API field names/types exactly
  - `db/process_intel_fields.sql` — data-contract fields for the upcoming Process Intelligence
    Agent (`process_role`, `criticality`, `purdue_level`, `production_line`)
  - _Person C_

- [ ] 20. Build Asset List UI
  - `dashboard/AssetList.jsx` — asset list + protocol badges, built first against mocked data
  - _Person D_

- [ ] 21. **SYNC POINT — API Contract Freeze (End of Week 6)**
  - B confirms identification/protocol data shape → A finalises REST/WebSocket schemas → C locks
    Postgres schema to match exactly
  - A publishes the frozen OpenAPI contract → D swaps mock JSON for live endpoint calls
  - Integration check: load-test discovery → identification → protocol pipeline against the
    testbed; confirm the asset list renders correctly end-to-end
  - Phase 2 Checkpoint — ask the user if questions arise.

---

## Phase 3 — Vulnerability & Risk Engine + Process Intelligence Agent (Weeks 7–10)

- [ ] 22. Extend LangGraph orchestration to register new agent nodes
  - `orchestration/planner.py` — add Vulnerability Assessment and Process Intelligence agent
    nodes to the task graph
  - _Person A_

- [ ] 23. Design the Governance/Guardrail policy engine (design only, not yet implemented)
  - `governance/policy_design.md` — define what counts as a passive/read-only vs.
    active/write/exploit-style action; sketch the approval-gating decision tree (see Fig. 4,
    "Agentic Governance Loop," in the System Architecture doc)
  - _Person A_
  - _Can start independent of B/C completion; implementation happens in Phase 4._

- [ ] 24. Implement Agent 7 — Vulnerability Assessment Agent
  - CVE matching, default-credential checks, weak/missing auth, insecure protocol usage,
    misconfiguration rules
  - Store results in PostgreSQL `findings` table linked to asset IDs
  - _Person B_

- [ ]* 25. Write property test for Vulnerability Assessment Agent
  - **Property: For any asset with a known vendor+firmware_version, every returned CVE must
    reference that vendor or product string (no cross-contamination)**
  - _Person B_

- [ ] 26. Build CVE / threat-intel feed integration
  - `integrations/cve_feed.py` — ingest **CISA ICS-CERT advisories** + NVD/CVE feeds, filtered to
    on-site vendors/protocols, so risk scores stay current without a full re-scan
  - _Person B_
  - _Requirements: Section 5.8, Threat Intelligence & CVE Feed Integration — this was missing
    the CISA ICS-CERT source in the previous plan and only used a generic NVD mirror._

- [ ] 27. Design Process Intelligence data model
  - `ProcessRole` enum: `Conveyor_PLC`, `Boiler_PLC`, `Safety_PLC`, `Packaging_HMI`,
    `Historian_Server`, `Engineering_Workstation`, `SCADA_Server`, `RTU`, `Field_Sensor`,
    `Network_Switch`, `Firewall`, `Unknown`
  - `CriticalityLevel` enum: `Critical`, `High`, `Medium`, `Low`
  - `PurdueLevel` enum: `Level0_Field`, `Level1_Control`, `Level2_Supervisory`,
    `Level3_Operations`, `Level3.5_DMZ`, `Level4_Enterprise`
  - Add fields to `assets` (Postgres) and asset nodes (Neo4j)
  - _Person B + Person C_

- [ ] 28. Build role inference rule engine
  - `RoleInferenceEngine` — weighted scoring combining protocol type, port patterns
    (TCP 502 → Modbus device, TCP 44818 → EtherNet/IP, UDP 47808 → BACnet), hostname/tag regex
    patterns, network topology position, and communication peer patterns
  - Output: `ProcessRole` + confidence score (0.0–1.0)
  - _Person B_

- [ ]* 29. Write property test for role inference engine
  - **Property: For any asset with protocol=Modbus and no hostname tag, the inferred confidence
    for `Conveyor_PLC`/`Boiler_PLC`/`RTU` must exceed confidence for `Engineering_Workstation`
    or `Historian_Server`**
  - _Person B_

- [ ] 30. Build criticality scoring model
  - `CriticalityScorer` — Purdue level, role type (`Safety_PLC` always Critical), Neo4j
    connectivity degree, safety-network CIDR membership
  - _Person B_

- [ ]* 31. Write property test for criticality scoring
  - **Property: For any asset with role=Safety_PLC, the assigned criticality must always be
    Critical regardless of other attributes**
  - _Person B_

- [ ] 32. Build Purdue Model level mapper
  - `PurdueMapper` — subnet CIDR ranges (configurable) + role heuristics; validates
    level/role consistency (e.g., `Safety_PLC` should not be `Level4_Enterprise`); logs warnings
    for anomalous combinations
  - _Person B_

- [ ] 33. Implement Agent 6 — Process Intelligence Agent (LangGraph node)
  - Runs `RoleInferenceEngine` + `CriticalityScorer` + `PurdueMapper` per asset
  - Enriches Neo4j asset nodes with `process_role`, `criticality`, `purdue_level`,
    `production_line`
  - Publishes to `assets.enriched` topic; feeds Risk & Compliance and Recommendation agents
  - Output card format: `PLC-03 → Controls Boiler → Safety-Critical → Connected sensors:
    Pressure, Temperature, Safety Valve` (per the mentor's example in the Team Plan)
  - Handles batch processing with configurable chunk size
  - _Person B_

- [ ]* 34. Write property test for Process Intelligence Agent end-to-end
  - **Property: For any asset batch, every output record has non-null `process_role`,
    `criticality`, and `purdue_level` (completeness invariant)**
  - _Person B_

- [ ]* 35. Write unit tests for Process Intelligence Agent edge cases
  - No protocol data → defaults to `Unknown`/`Low`; ambiguous role on safety CIDR → still
    `Critical`; duplicate asset IDs in batch → deduplicated before enrichment
  - _Person B_

- [ ] 36. Implement Agent 9 — Risk & Compliance Agent (scoring engine)
  - `agents/risk_compliance_agent.py` — CVSS v3.1 scoring + MITRE ATT&CK for ICS technique
    mapping
  - Risk formula: `(CVSS_base × exploitability_weight) × criticality_multiplier ×
    exposure_factor`, with `criticality_multiplier`: Critical=2.0, High=1.5, Medium=1.0, Low=0.5
  - Outputs per-asset risk scores (0–100) and site-wide aggregate score
  - _Person C_
  - _Hard dependency: cannot be finalised until Agent 6 (Process Intelligence) delivers
    criticality/role/Purdue output AND Agent 7 delivers vulnerability findings — see Sync Point 3._

- [ ] 37. Build FAIR-inspired business-impact model
  - `risk/business_impact_model.py` — downtime hours, safety-exposure tier, indicative financial
    exposure per finding
  - _Person C_

- [ ]* 38. Write property test for Risk Scoring
  - **Property: For any two assets where asset A has higher criticality than asset B and
    identical CVEs, asset A's risk score must be ≥ asset B's risk score (monotonicity)**
  - _Person C_

- [ ] 39. Build Vulnerability & Risk Views (frontend, mocked)
  - `dashboard/VulnerabilityTable.jsx` — vulnerability table UI
  - `dashboard/RiskHeatmap.jsx` — colour-coded risk heat-map, wireframed against mock risk data
  - _Person D_

- [ ] 40. **SYNC POINT — Critical: Process Intelligence → Risk (mid-Phase 3, ~Week 9)**
  - B delivers Vulnerability findings AND Process Intelligence output (role, criticality, Purdue
    level) for every discovered asset
  - C's CVSS + business-impact scoring cannot be trusted until both land; C then unblocks D's
    live heat map
  - Integration check: confirm at least one Critical finding (e.g., a boiler PLC) is correctly
    scored end-to-end before proceeding
  - Phase 3 Checkpoint — ask the user if questions arise.

---

## Phase 4 — Agentic Orchestration & Governance (Weeks 11–13)

> **Critical path phase.** Person A's Governance Agent gates everyone else — Phase 5 cannot begin
> until this phase's sync point passes.

- [ ] 41. Implement Agent 1 — Planner Agent (finalised)
  - `orchestration/planner_final.py` — LangGraph task decomposition across all 12 agents;
    natural-language request → ordered task graph → hands each step to the Governance Agent
  - _Person A_

- [ ] 42. Implement Agent 2 — Governance/Guardrail Agent
  - `governance/guardrail_agent.py` — policy engine that classifies every proposed action as
    passive/read-only (auto-approved, executes immediately) or active/write/exploit-style
    (routed to human-approval checkpoint)
  - Scoped, short-lived credential issuance via HashiCorp Vault per approved task
  - Blocks all guarded-active/exploit actions unless a valid authorisation record (Phase 1,
    Task 8) exists for the engagement
  - _Person A_
  - _Requirements: Section 5.4 (Agentic AI Governance & Guardrail Layer); Fig. 4 Agentic
    Governance Loop. This agent was missing real approval-gating logic in the previous plan —
    it only logged actions after the fact._

- [ ] 43. Implement immutable audit logger with explainability trace
  - `governance/audit_logger.py` — append-only, tamper-evident log of every tool call and agent
    decision (no UPDATE/DELETE on audit rows)
  - Explainability trace: every risk score/recommendation carries its reasoning chain and
    evidence (e.g., `Modbus TCP → No Authentication → Port 502 Open → Known CVE → Attack
    Possible`) so a human auditor can verify, not just trust, the output
  - Expose `/audit` API with filtering and export
  - _Person A_
  - _Requirements: 100% governance coverage; feeds the "AI Explainability Trace Visualisation"
    feature (Phase 6)._

- [ ]* 44. Write property test for Governance/Audit
  - **Property: For any sequence of N agent actions, the audit log contains exactly N records
    with matching session IDs (no missing entries)**
  - **Property: No write/exploit-style action executes without a corresponding APPROVED audit
    record**
  - _Person A_

- [ ] 45. Implement chat interface backend (MVP)
  - `api/chat.py` + WebSocket streaming — natural-language request → task graph → streamed
    progress (e.g., "7 devices found: 2 PLCs, 1 HMI, 1 SCADA, 2 switches, 1 OPC UA server")
  - Supports the conversational follow-up pattern from the Chat Interaction Example (Section 6.3):
    "Show vulnerabilities," "How do I fix this?"
  - _Person A_
  - _Note: this conversational interface was absent from the previous task list, which only had
    a plain REST API._

- [ ] 46. Refine agents per Governance integration feedback
  - Refine Discovery/Asset ID/Protocol/Vulnerability/Process Intelligence agents to expose
    action metadata (passive vs. active vs. exploit-style) the Governance Agent needs to classify
    them
  - _Person B_

- [ ] 47. Define OT-specific approval policies
  - `governance/ot_policies.yaml` — e.g., "no active scan without operator sign-off per device
    class," "no exploit-style validation off the digital twin"
  - _Person B_
  - _Feeds Person A's policy engine; not blocked while building._

- [ ] 48. Wire Risk & Compliance events into the audit trail
  - `db/audit_log_schema.sql` — append-only schema (actor, action, asset, timestamp, approval
    status)
  - Wire Risk & Compliance Agent into the governed pipeline via A's Governance interface
  - _Person C_
  - _Depends on: A's Governance Agent interface being stable._

- [ ] 49. Build Chat UI
  - `dashboard/ChatInterface.jsx` — wired to A's WebSocket streaming for conversational,
    multi-step requests
  - _Person D_

- [ ] 50. Build Human-Approval Checkpoint UI
  - `dashboard/ApprovalCheckpoint.jsx` — operator sees exactly what an agent proposes to do, on
    which asset, with approve/deny controls; reflects live approval events
  - _Person D_
  - _Depends on: A's WebSocket streaming + approve/deny event API._
  - _Note: this UI did not exist in the previous plan — governance was logging-only with no
    human-in-the-loop control surface._

- [ ] 51. **SYNC POINT — Governance Integration (End of Week 13)**
  - A exposes: policy-hook interface (to B), audit-log write API (to C), approve/deny WebSocket
    events (to D)
  - Integration check: every write/exploit-style action from every agent must be logged and
    gated by human approval in a live test run — 100% governance coverage (hard gate before
    Phase 5 may begin)
  - Phase 4 Checkpoint — ask the user if questions arise.

---

## Phase 5 — Digital Twin, Compliance & Graph (Weeks 14–16)

- [ ] 52. Implement Agent 8 — Digital Twin / Deception Agent
  - `agents/digital_twin_agent.py` — Conpot-based sandbox mirroring a suspect device's exact
    fingerprint (vendor, protocol, open services); any exploit-style validation runs here,
    never against production
  - Doubles as the deception layer: decoy PLC/HMI endpoints seeded across VLANs to detect
    lateral movement/reconnaissance, feeding the Monitoring & Anomaly Agent
  - Record twin test outcomes in the audit log
  - _Person B_

- [ ]* 53. Write property test for Digital Twin Agent
  - **Property: For any remediation/exploit-validation action tested on the digital twin, the
    action must not appear in the final report as "safe" if the twin test produced an error or
    exception**
  - _Person B_

- [ ] 54. Refine Process Intelligence Purdue-mapping accuracy
  - Improve Purdue-level mapping and production-line clustering using Phase 3–4 field feedback
  - _Person B_

- [ ] 55. Build Neo4j attack-path / blast-radius graph
  - `graph/attack_path_graph.py` — model assets, trust relationships, protocols as a graph;
    identify shortest attack paths from DMZ/internet-exposed nodes to Critical assets; flag
    lateral-movement risk (flat segments spanning Purdue levels)
  - _Person C_

- [ ]* 56. Write property test for Attack Path graph
  - **Property: If a Critical asset has no path from any DMZ node, it must not appear in any
    attack-path result (no phantom paths)**
  - _Person C_

- [ ] 57. Build IEC 62443 / NIST SP 800-82 compliance mapping engine
  - `compliance/iec62443_mapper.py` — auto-map assets/findings to IEC 62443 zones/conduits,
    producing a segmentation diagram against the Purdue Model
  - `compliance/nist80082_mapper.py` — cross-reference NIST SP 800-82 control families and
    (where applicable) NERC CIP requirements
  - Tag every finding with a MITRE ATT&CK for ICS technique ID
  - `reporting/compliance_templates/` — audit-ready compliance gap report templates
  - _Person C_

- [ ] 58. Build What-If Simulation Mode backend
  - `api/simulation.py` — before recommending a network change (segment a VLAN, disable a
    legacy protocol), simulate the change against the digital twin/graph model and estimate
    operational impact before anything touches the real plant
  - _Person A_
  - _Depends on: Person C's Neo4j graph existing._
  - _Note: this entire feature (Section 5.11) was absent from the previous task list._

- [ ] 59. Build Zero Trust Advisor
  - Extend the attack-path graph analysis to flag unnecessary trust relationships, overly
    permissive communication, and missing segmentation; recommend a Zero Trust OT architecture
  - _Person C_
  - _Requirements: Section 5.14 — direct extension of the Attack Path & Blast-Radius module._

- [ ] 60. Build Topology & Compliance UI
  - `dashboard/TopologyView.jsx` — graph-driven topology visualisation sourced from C's Neo4j
    graph (also powers the "AI Topology Auto-Generator" feature)
  - `dashboard/ComplianceGapReport.jsx` — compliance gap-report UI sourced from C's mapping
    engine, with CSV/PDF export
  - _Person D_
  - _Depends on: C's Neo4j graph and compliance engine reaching a stable query API._

- [ ] 61. **SYNC POINT — Graph/Compliance API Stable (mid-Phase 5, ~Week 15)**
  - C's Neo4j attack-path graph and compliance engine reach a stable query API
  - A builds What-If Simulation on top of it; D wires Topology View and Compliance Gap Report to
    live data
  - Integration check: run a segmentation what-if scenario end-to-end and confirm the topology
    view updates correctly without touching the real testbed devices
  - Phase 5 Checkpoint — ask the user if questions arise.

---

## Phase 6 — Dashboard, Reporting & Integrations (Weeks 17–18)

- [ ] 62. Implement Agent 11 — Recommendation Agent
  - `agents/recommendation_agent.py` — consumes risk scores + compliance gaps + Process
    Intelligence context; generates prioritised, business-aware remediation actions via the LLM
    provider; ranks by risk-reduction-impact ÷ implementation-effort
  - Recommendations reference process role/criticality (e.g., "Safety PLC in Level 1 — patch
    immediately, schedule maintenance window")
  - _Person A_

- [ ] 63. Implement Agent 12 — Report Generator Agent
  - `reporting/report_generator.py` — PDF/HTML/CSV via ReportLab/WeasyPrint: executive summary,
    asset inventory, risk heatmap, compliance matrix, remediation roadmap
  - Target: <15 min from scan initiation to first report (50-device testbed)
  - _Person D (frontend/reporting) with backend logic from Person A_

- [ ] 64. Build SIEM/SOAR connectors
  - `integrations/siem_connectors.py` — outbound connectors: Splunk HEC, Wazuh, generic
    Syslog/CEF, so findings/anomaly alerts can feed an existing SOC workflow
  - _Person A_
  - _Note: entirely missing from the previous task list despite being a named Section 5.9
    feature and explicit Phase 6 deliverable._

- [ ] 65. Build Composite OT Security Score
  - `metrics/ot_security_score.py` — weighted 0–100 aggregate across identity security,
    protocol security, segmentation, compliance, and monitoring, computed from existing Risk &
    Compliance Agent outputs; shown on the executive dashboard
  - _Person C_

- [ ] 66. Build executive business-impact dashboard data feed
  - `risk/business_impact_dashboard_data.py` — downtime/financial/safety exposure figures for
    the executive dashboard
  - _Person C_

- [ ] 67. Build compliance evidence packager
  - `compliance/evidence_packager.py` — assemble audit-ready compliance evidence packages
  - _Person C_

- [ ] 68. Build AI Security Advisor (budget-aware chat)
  - Extend the Recommendation Agent + chat interface to answer constraint-aware questions such
    as "We have a limited budget — what should we fix first?" by ranking mitigations on
    risk-reduction-per-rupee
  - _Person A_

- [ ] 69. Build AI Incident Response Playbook Generator
  - On a confirmed compromise (e.g., "PLC compromised"), the Recommendation Agent generates a
    step-by-step operator playbook — isolate, switch to manual mode, check firmware, inspect
    logs — grounded in the asset's fingerprint and known findings
  - _Person A_

- [ ] 70. Build AI Patch Planner
  - Extend the Recommendation Agent to sequence patch actions (target asset, restart window,
    estimated downtime, rollback plan), cross-referenced against the guarded-active
    maintenance-window scheduler
  - _Person A_

- [ ] 71. Build Compliance Q&A Assistant
  - Extend the conversational interface + compliance mapping engine to answer targeted
    questions such as "What is missing for IEC 62443 Level 2 compliance?"
  - _Person A + Person C_

- [ ] 72. Build Attack/Event Timeline View
  - `dashboard/EventTimeline.jsx` — chronological visualisation of discovery, scanning, and
    anomaly events built directly from the immutable audit log
  - _Person D_

- [ ] 73. Build AI Explainability Trace Visualisation
  - `dashboard/ExplainabilityTrace.jsx` — visual "why" chain (e.g., Modbus TCP → No
    Authentication → Port 502 Open → Known CVE → Attack Possible) rendered from the Governance
    Agent's explainability trace
  - _Person D_

- [ ] 74. Build Continuous OT Health Trend View + "What Changed?" Daily Digest
  - `graph_differ.py` (backend) — compute delta between successive Monitoring Agent baselines
    (added/removed nodes and edges, function-code/peer deviations)
  - `dashboard/HealthTrend.jsx` — day-over-day device-count and risk trend view (e.g., "74
    devices today, 1 new PLC detected, risk increased")
  - Daily digest summary generated by diffing successive baselines (e.g., "A new HMI has
    appeared on VLAN 20")
  - _Person C (backend delta engine) + Person D (view)_

- [ ] 75. Build OT Digital Passport
  - `dashboard/AssetPassport.jsx` — per-device profile card (vendor, model, firmware, protocol,
    criticality, risk score, CVE history, patch status, owner, maintenance date) assembled from
    existing Asset Identification, Vulnerability, and Risk Agent data
  - _Person D_

- [ ] 76. Implement Agent 10 — Monitoring & Anomaly Agent (continuous baseline)
  - `agents/monitoring_anomaly_agent.py` — TimescaleDB continuous aggregates for baseline
    traffic per asset pair (typical Modbus function codes, polling cadence, communicating
    peers); z-score anomaly detection on packet rate, byte count, new-connection rate
  - Publishes anomaly events to `events.anomalies` with severity classification; correlates
    with decoy/deception layer hits from Agent 8
  - _Person C_

- [ ]* 77. Write property test for Monitoring & Anomaly Agent
  - **Property: For any asset with stable baseline traffic, injecting a 10× spike must always
    trigger at least one HIGH or CRITICAL anomaly event (detection sensitivity)**
  - _Person C_

- [ ] 78. Build Offline / Field-Technician Mode
  - `agents/offline_mode.py` — lightweight local-only mode for air-gapped facilities: scans and
    stores results locally, with reporting/threat-intel enrichment synced later when
    connectivity is available
  - _Person B_

- [ ] 79. Extend RBAC for multi-tenancy and role-scoped views
  - Keycloak realm roles: `operator`, `engineer`, `auditor`, `executive`, each with an
    appropriately scoped dashboard view; support multiple facilities/tenants
  - _Person D_
  - _Requirements: Section 5.10 — this went beyond the previous plan's basic `admin/analyst/
    viewer` roles, which did not match the documented role set or support multi-tenancy._

- [ ] 80. Build full React dashboard integration
  - `dashboard/` — combine Assets, Vulnerabilities, Topology, Compliance, Chat, Approval
    Checkpoint, Reports, Timeline, Explainability, Health Trend, and Digital Passport views into
    the complete dashboard
  - _Person D_
  - _Depends on: A's connector/report APIs and C's score/evidence data being live._

- [ ] 81. DevOps & observability packaging
  - `devops/docker-compose.prod.yml` + Kubernetes manifests
  - `devops/keycloak_setup.md`, `devops/vault_setup.md`
  - `observability/grafana_dashboards.json`, `prometheus_config.yml`
  - _Person D_

- [ ]* 82. Write unit tests for frontend components
  - Asset table renders correct criticality badge colours; compliance grid shows correct
    pass/fail states; risk heatmap cells map to correct Purdue × criticality buckets
  - _Person D_

- [ ] 83. **SYNC POINT — Full-Stack Integration Demo (End of Week 18)**
  - All backend outputs (SIEM/SOAR connectors, report generator, OT Security Score, compliance
    evidence packages, Recommendation Agent) must be live behind the dashboard
  - Freeze codebase after this sync — only bug fixes, no new features, so Phase 7 validation
    runs against a stable system
  - Integration check: run one full assessment (scan → findings → risk → compliance → report →
    dashboard) with no manual data patching
  - Phase 6 Checkpoint — ask the user if questions arise.

---

## Phase 7 — Validation, Pilot & Hardening (Weeks 19–20)

- [ ] 84. End-to-end integration wiring and testing
  - Wire all 12 agents into the full LangGraph `OrchestratorGraph` with correct routing
  - Validate topic flow: `assets.discovered` → `assets.inventory` → `assets.enriched` →
    `findings` → `risk.scores` → `reports.ready`
  - Confirm Agent 6 (Process Intelligence) output correctly feeds Agent 9 (Risk) and Agent 11
    (Recommendation)
  - _Person A + Person B (collaborative)_

- [ ] 85. Security hardening (platform's own backend)
  - Remove all hardcoded credentials; confirm Vault covers all secrets
  - Rate limiting on all FastAPI endpoints; TLS for inter-service communication
  - Input validation on all scan parameters (CIDR format, scan-mode enum)
  - Pen-test the platform's own backend/API and Vault/Keycloak configuration
  - _Person A (collaborative)_

- [ ] 86. Performance validation
  - Benchmark full scan on a 500-asset simulated network; assert time-to-first-report <15 min
    (50-device scenario)
  - Benchmark Process Intelligence inference latency <500ms per asset
  - Tune Neo4j indexes if attack-path queries exceed 2s
  - _Person B + Person C (collaborative)_

- [ ] 87. Evaluate core accuracy targets
  - Validate ≥95% asset discovery using labeled testbed ground truth
  - Validate <10% false-positive rate for CVE correlation (manual spot-check sample)
  - Document results in `evaluation/results.md`
  - _Person B_

- [ ] 88. Process Intelligence Agent accuracy evaluation
  - Create a labeled dataset of 100 OT device profiles with known roles and criticality levels
  - Run Agent 6 against the dataset; compute role-classification and criticality accuracy
  - Target: ≥90% role-classification accuracy
  - _Person B (collaborative with Person A)_

- [ ] 89. Digital-twin lab pilot run
  - Execute the full agent suite against the testbed; confirm **zero unsafe active-scan
    incidents** (hard gate before sign-off)
  - _Person B (OT Validation)_

- [ ] 90. Metric validation & compliance evidence finalisation
  - Validate all Section 10 evaluation metrics (discovery accuracy, false-positive rate,
    governance coverage, mean-time-to-first-report, framework-mapping completeness)
  - Finalise compliance evidence packages for the pilot report
  - _Person C_

- [ ]* 91. Write final integration property tests
  - **Property: For any complete scan session, every asset in the Neo4j graph has a
    corresponding record in the PostgreSQL `assets` table (graph-DB consistency)**
  - **Property: For any scan session where Agent 6 runs, no asset in the final report has null
    `process_role` or null `criticality`**
  - **Property: 100% of write/exploit-style actions in the pilot run have a corresponding
    APPROVED audit record before execution**
  - _Person A + Person C_

- [ ] 92. Final documentation and demo packaging
  - README, architecture diagram links, quick-start guide, screenshots
  - Record end-to-end demo; final UI polish pass
  - _Person D_

- [ ] 93. **FINAL SYNC — Pilot & Hardening (End of Week 20)**
  - All 4: joint pilot run in the digital-twin lab; verify zero unsafe active-scan incidents and
    all Section 10 metrics are met
  - Compile D's README/demo, A's security review, B's OT validation notes, and C's compliance
    evidence into the final report together
  - Final Checkpoint — ask the user if questions arise.

---

## Notes

- Tasks marked with `*` are optional property/unit-test tasks and can be skipped for a faster
  MVP pass, but are strongly recommended given the safety-critical nature of OT scanning.
- All property-based tests should run a minimum of 100 iterations.
- **Agent 6 (Process Intelligence) → Agent 9 (Risk & Compliance) is a hard dependency** —
  implement before finalising risk scoring (Sync Point 2, mid-Phase 3).
- **Agent 2 (Governance/Guardrail) gates every write/exploit-style action from every other
  agent** — no agent may execute such an action without an approved credential (Sync Point 3,
  end of Phase 4). This is a hard gate before Phase 5 may begin.
- **Agent 8 (Digital Twin)** must validate every exploit-style hypothesis before it can appear
  as "safe" in any report; it never touches production.
- No production OT network scanning is ever allowed; all guarded-active probing requires a
  valid per-engagement authorisation record plus Governance Agent sign-off.
- 6 mandatory team sync points: end of Phase 1, end of Phase 2 (API contract freeze), mid-Phase 3
  (Process Intelligence → Risk), end of Phase 4 (Governance integration), mid-Phase 5
  (Graph/Compliance API stable), end of Phase 6 (full-stack integration demo) — plus the Final
  Sync at end of Phase 7.
- Weeks 1–6 are almost entirely parallel across all four people; the only hard constraint in
  that window is Person B confirming the identification/protocol data shape with A and C by the
  end of Week 6. From there, the critical path runs B → C (Process Intelligence feeding Risk
  scoring) and then A (Governance) gating B, C, and D.
