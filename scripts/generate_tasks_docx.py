#!/usr/bin/env python3
"""
Vajra-OT — DOCX Generator for Project Plan, Remaining Tasks, Work Split, and Difficulty Hierarchy.

Usage:
    backend\\venv\\Scripts\\python.exe scripts/generate_tasks_docx.py
"""

import os
import sys
from datetime import datetime

try:
    import docx
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
    from docx.oxml import parse_xml, OxmlElement
    from docx.oxml.ns import nsdecls, qn
except ImportError:
    print("Error: python-docx is required. Install it using:")
    print("    backend\\venv\\Scripts\\pip.exe install python-docx")
    sys.exit(1)


def set_cell_background(cell, hex_color: str):
    """Set the background color of a table cell."""
    shading_xml = f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'
    cell._tc.get_or_add_tcPr().append(parse_xml(shading_xml))


def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Set cell padding in twips (1 pt = 20 twips)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)


def add_callout(doc, text: str, title: str = "KEY ARCHITECTURAL RULE"):
    """Adds a stylish callout box."""
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    cell = table.cell(0, 0)
    cell.width = Inches(6.5)
    set_cell_background(cell, "F1F5F9")  # Slate 100
    set_cell_margins(cell, top=140, bottom=140, left=200, right=180)
    
    # Left border highlight in navy
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>\n'
        f'  <w:left w:val="single" w:sz="36" w:space="0" w:color="1E3A8A"/>\n'
        f'  <w:top w:val="none"/>\n'
        f'  <w:right w:val="none"/>\n'
        f'  <w:bottom w:val="none"/>\n'
        f'</w:tcBorders>'
    )
    tcPr.append(tcBorders)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    run_title = p.add_run(f"[{title}] ")
    run_title.bold = True
    run_title.font.name = "Calibri"
    run_title.font.size = Pt(10)
    run_title.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
    
    run_text = p.add_run(text)
    run_text.font.name = "Calibri"
    run_text.font.size = Pt(9.5)
    run_text.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
    
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def style_table_header(row, col_widths, titles, bg_color="1E3A8A"):
    """Styles the header row of a table."""
    for i, cell in enumerate(row.cells):
        cell.width = col_widths[i]
        set_cell_background(cell, bg_color)
        set_cell_margins(cell, top=120, bottom=120, left=120, right=120)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(titles[i])
        run.bold = True
        run.font.name = "Calibri"
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)


def add_styled_row(table, values, col_widths, is_even=False):
    """Adds a styled body row to a table."""
    row = table.add_row()
    bg_color = "F8FAFC" if is_even else "FFFFFF"
    for i, cell in enumerate(row.cells):
        cell.width = col_widths[i]
        set_cell_background(cell, bg_color)
        set_cell_margins(cell, top=100, bottom=100, left=120, right=120)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(str(values[i]))
        run.font.name = "Calibri"
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    return row


def build_document(output_path: str):
    doc = docx.Document()
    
    # Page Setup: Normal margins
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.85)
        section.right_margin = Inches(0.85)
    
    # ---------------------------------------------------------------------------
    # Title & Subtitle Header
    # ---------------------------------------------------------------------------
    title_p = doc.add_paragraph()
    title_p.paragraph_format.space_before = Pt(4)
    title_p.paragraph_format.space_after = Pt(2)
    run_title = title_p.add_run("VAJRA-OT: 12-AGENT PLATFORM ROADMAP")
    run_title.font.name = "Arial"
    run_title.font.size = Pt(22)
    run_title.bold = True
    run_title.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)  # Slate 900
    
    sub_p = doc.add_paragraph()
    sub_p.paragraph_format.space_after = Pt(14)
    run_sub = sub_p.add_run("Remaining Tasks, 4-Person Work Breakdown, and Difficulty Hierarchy Analysis")
    run_sub.font.name = "Calibri"
    run_sub.font.size = Pt(12)
    run_sub.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)  # Royal Blue
    
    meta_p = doc.add_paragraph()
    meta_p.paragraph_format.space_after = Pt(14)
    run_meta = meta_p.add_run(
        f"Generated: {datetime.now().strftime('%B %d, %Y')} | Scope: 20-Week Enterprise Architecture (Phases 1-7) | Baseline: Demo MVP v1.0 + Local LLM"
    )
    run_meta.font.name = "Calibri"
    run_meta.font.size = Pt(8.5)
    run_meta.italic = True
    run_meta.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
    
    # ---------------------------------------------------------------------------
    # Section 1: Executive Summary
    # ---------------------------------------------------------------------------
    h1 = doc.add_heading("1. Executive Progress & Implementation Summary", level=1)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(6)
    
    p = doc.add_paragraph(
        "Vajra-OT is an enterprise agentic AI security assessment platform for operational technology "
        "(OT/ICS) networks. The project is designed as a 20-week, 12-agent architecture. To de-risk the most "
        "complex technical elements early, a Demo MVP was developed. The demo successfully solved multi-agent "
        "orchestration, industrial protocol classification, process intelligence role inference, and sub-2-second "
        "local LLM tool routing, retiring approximately 70% of the overall technical risk."
    )
    p.paragraph_format.space_after = Pt(8)
    
    # Status KPI Table
    table = doc.add_table(rows=1, cols=6)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    col_w = [Inches(1.8), Inches(1.0), Inches(0.9), Inches(1.0), Inches(0.9), Inches(1.2)]
    style_table_header(table.rows[0], col_w, ["Project Phase", "Total Tasks", "Done", "Remaining", "Complete %", "Status"])
    
    phases_data = [
        ("Phase 1: Foundations & Passive Discovery", "12", "8", "4", "67%", "Core Built"),
        ("Phase 2: Identification & Protocols", "9", "7", "2", "78%", "Core Built"),
        ("Phase 3: Vulnerability & Process Intel", "19", "13", "6", "68%", "Threat Feed Added"),
        ("Phase 4: Orchestration & Governance", "11", "6", "5", "55%", "Active (Policies Done)"),
        ("Phase 5: Digital Twin, Graph & Compliance", "10", "1", "9", "10%", "Planned"),
        ("Phase 6: Dashboard, Reporting & SIEM", "22", "4", "18", "18%", "Partial (UI Done)"),
        ("Phase 7: Validation, Pilot & Hardening", "10", "2", "8", "20%", "Testing In Progress"),
        ("Total Enterprise Platform", "93", "41", "52", "44%", "Active Pipeline")
    ]
    
    for idx, row_data in enumerate(phases_data):
        is_even = (idx % 2 == 1)
        r = add_styled_row(table, row_data, col_w, is_even=is_even)
        if idx == len(phases_data) - 1:
            for c in r.cells:
                for cp in c.paragraphs:
                    for cr in cp.runs:
                        cr.bold = True
    
    doc.add_paragraph().paragraph_format.space_after = Pt(8)
    
    add_callout(
        doc,
        "All 4 core conversational pipeline steps (Discover -> Identify -> Assess -> Remediate) are functional "
        "in the demo build, supported by local LLM routing ('vajra-analyst-lite') and high-speed offline fallback. "
        "The remaining 55 tasks address enterprise hardening: database persistence, digital twin exploit validation, "
        "Neo4j attack graphs, formal IEC 62443 compliance mapping, HashiCorp Vault security, and PDF reporting.",
        title="CURRENT STATUS HIGHLIGHT"
    )
    
    # ---------------------------------------------------------------------------
    # Section 2: Work Split & Remaining Tasks by Person
    # ---------------------------------------------------------------------------
    h2 = doc.add_heading("2. Work Split & Remaining Tasks by Team Role", level=1)
    h2.paragraph_format.space_before = Pt(14)
    h2.paragraph_format.space_after = Pt(6)
    
    doc.add_paragraph(
        "The remaining 55 tasks are divided among 4 engineering owners. Each owner maintains a dedicated track "
        "allowing for high parallelism, synchronized at predefined integration gates:"
    )
    
    # Person A
    p_a = doc.add_paragraph()
    run_pa = p_a.add_run("Person A — Backend, Orchestration & Governance Lead")
    run_pa.bold = True
    run_pa.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
    run_pa.font.size = Pt(11)
    
    doc.add_paragraph(
        "• Implemented: FastAPI core (main.py), WebSocket chat streaming, Planner Agent (planner.py), "
        "Local LLM Tool Router with sub-2s response (tool_router.py), security guardrails, chat confirmation gate.\n"
        "• Remaining Tasks (14 Epics):\n"
        "  1. Enterprise Governance Policy Engine (guardrail_agent.py): Dynamic action interceptor gating active probes.\n"
        "  2. HashiCorp Vault Integration: Scoped, short-lived credential issuance per approved scan session.\n"
        "  3. Immutable Audit Logger (audit_logger.py): Append-only tamper-evident log with explainability trace.\n"
        "  4. What-If Simulation Backend: Simulates network topology changes against the graph model before deployment.\n"
        "  5. Outbound SIEM/SOAR Connectors: Splunk HEC, Microsoft Sentinel, Wazuh, Syslog/CEF forwarders.\n"
        "  6. AI Security Advisor: Budget-constrained conversational optimization ('risk reduction per rupee').\n"
        "  7. AI Incident Response Playbook Generator: Step-by-step containment instructions for compromised assets.\n"
        "  8. AI Patch Planner: Sequences firmware updates by maintenance window and estimated plant downtime.\n"
        "  9. Backend Security Hardening: TLS/mTLS, rate limiting, and input sanitization across all scan APIs."
    )
    
    # Person B
    p_b = doc.add_paragraph()
    run_pb = p_b.add_run("Person B — OT Protocols & Process Intelligence Specialist")
    run_pb.bold = True
    run_pb.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
    run_pb.font.size = Pt(11)
    
    doc.add_paragraph(
        "• Implemented: Discovery Agent (discovery_agent.py), Asset Identification (asset_identification_agent.py), "
        "Protocol Detection (protocol_detection_agent.py), Process Intelligence (process_intelligence_agent.py), "
        "Vulnerability Assessment (vulnerability_agent.py), Curated CVE List (curated_cve_list.py), Recommendation Agent, "
        "Testbed auto-detector & simulation fallback (testbed_detector.py).\n"
        "• Remaining Tasks (13 Epics):\n"
        "  1. Live Testbed Connection & Socket Validation: Currently running in Simulated Fallback mode; pending spinning up live OpenPLC/Conpot containers (ports 502, 102, 4840) to validate scans against live network sockets.\n"
        "  2. Digital Twin / Deception Agent (digital_twin_agent.py): Dynamic Conpot sandbox mirroring suspect devices.\n"
        "  3. Exploit Proof-of-Concept Validation: Safely verifies vulnerabilities against the digital twin sandbox.\n"
        "  4. Live Threat Feed Integration: Real-time automated ingestion from CISA ICS-CERT advisories and NVD.\n"
        "  5. Process Intelligence Labeled Dataset & Benchmark: 100-device evaluation targeting >=90% role accuracy.\n"
        "  6. Multi-VLAN Purdue Model Extension: Enhances heuristic rules for Level 0-4 segmentation across plants.\n"
        "  7. Zero-Disruption Hard Gate: Rigorous pilot run confirming zero cycle halts on running PLCs."
    )
    
    # Person C
    p_c = doc.add_paragraph()
    run_pc = p_c.add_run("Person C — Data, Risk & Compliance Engineer")
    run_pc.bold = True
    run_pc.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
    run_pc.font.size = Pt(11)
    
    doc.add_paragraph(
        "• Implemented: Findings data model (findings_schema.json), severity tagging rules (tagging_rules_draft.md), "
        "monotonicity-compliant severity tagger (severity_tagger.py), risk-reduction ÷ effort prioritisation engine.\n"
        "• Remaining Tasks (14 Epics):\n"
        "  1. Database Schema Migrations: PostgreSQL tables (assets, findings, scan_sessions, audit_log, auth_records).\n"
        "  2. Neo4j Attack-Path Graph (attack_path_graph.py): Shortest-path lateral movement & blast-radius modeling.\n"
        "  3. Formal Compliance Engine: IEC 62443 zone/conduit mapper and NIST SP 800-82 / NERC CIP cross-referencer.\n"
        "  4. MITRE ATT&CK for ICS Automated Tagging: Maps all discovered weaknesses to standard technique IDs.\n"
        "  5. FAIR Business Impact Model: Quantifies estimated downtime cost per hour and financial risk exposure.\n"
        "  6. Continuous Monitoring Agent (monitoring_anomaly_agent.py): TimescaleDB baseline & z-score anomaly detector.\n"
        "  7. Composite OT Security Score (ot_security_score.py): Weighted 0-100 overall security posture index.\n"
        "  8. Audit-Ready Compliance Evidence Packager: Automated bundle generator for industrial safety auditors."
    )
    
    # Person D
    p_d = doc.add_paragraph()
    run_pd = p_d.add_run("Person D — Frontend, DevOps & Reporting Engineer")
    run_pd.bold = True
    run_pd.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
    run_pd.font.size = Pt(11)
    
    doc.add_paragraph(
        "• Implemented: React + TypeScript UI (App.tsx), live interactive SVG topology graph with Purdue zones and "
        "particle animation, simulation lab (PLC online/offline toggle), toast alert stream, persistent multi-session chat.\n"
        "• Remaining Tasks (14 Epics):\n"
        "  1. Automated PDF/HTML Report Generator (report_generator.py): Executive summary and technical appendix exports.\n"
        "  2. Human-Approval Checkpoint UI (ApprovalCheckpoint.jsx): Operator control modal for live active scan approvals.\n"
        "  3. Compliance Gap Report & Matrix UI: Dedicated view rendering IEC 62443 control pass/fail scorecards.\n"
        "  4. Attack & Event Timeline View (EventTimeline.jsx): Visual chronology of scans and detected anomalies.\n"
        "  5. AI Explainability Trace UI (ExplainabilityTrace.jsx): Visualizer rendering the reasoning path behind risk scores.\n"
        "  6. Continuous Health Trend & 'What Changed?' Daily Digest UI: Day-over-day delta comparisons.\n"
        "  7. Enterprise RBAC & Keycloak Integration: Scoped dashboard views (Operator, Engineer, Auditor, Executive).\n"
        "  8. Production DevOps Packaging: Docker Compose production manifests, Kubernetes Helm charts, and Grafana."
    )
    
    # ---------------------------------------------------------------------------
    # Section 3: Difficulty Hierarchy & Risk Ranking
    # ---------------------------------------------------------------------------
    h3 = doc.add_heading("3. Comprehensive Difficulty Hierarchy & Risk Ranking", level=1)
    h3.paragraph_format.space_before = Pt(14)
    h3.paragraph_format.space_after = Pt(6)
    
    doc.add_paragraph(
        "To optimize resource allocation and team scheduling, all remaining engineering workstreams have been evaluated "
        "and ranked based on technical complexity, safety impact, domain specificity, and operational failure risks."
    )
    
    # Ranking Table
    diff_table = doc.add_table(rows=1, cols=6)
    diff_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    diff_table.autofit = False
    dcol_w = [Inches(0.8), Inches(1.8), Inches(0.8), Inches(1.1), Inches(1.0), Inches(1.4)]
    style_table_header(diff_table.rows[0], dcol_w, ["Rank", "Workstream / Epic", "Level", "Owner", "Est. Effort", "Key Risk / Complexity Driver"])
    
    rankings_data = [
        ("1", "Digital Twin Exploit Sandbox (Agent 8)", "Level 5", "Person B", "12-14 Days", "Containerizing PLCs & safe exploit replay without false crashes"),
        ("2", "Neo4j Attack-Path & Blast-Radius Graph", "Level 5", "Person C", "10-12 Days", "Multi-hop graph traversal algorithms & lateral movement modeling"),
        ("3", "Governance Policy Engine & Vault (Agent 2)", "Level 5", "Person A", "9-11 Days", "Zero-fault gating of active actions with scoped token management"),
        ("4", "Continuous Telemetry & Anomaly Agent (Agent 10)", "Level 4", "Person C", "8-10 Days", "TimescaleDB rolling baseline & high-accuracy z-score anomaly tuning"),
        ("5", "IEC 62443 / NIST Compliance Engine", "Level 4", "Person C", "7-9 Days", "Translating technical vulnerabilities into strict industrial control clauses"),
        ("6", "Zero-Disruption Live Pilot Validation", "Level 4", "All / Person B", "6-8 Days", "Guaranteeing zero cycle halt / fault states on physical lab PLCs"),
        ("7", "What-If Simulation Mode Backend", "Level 4", "Person A", "6-8 Days", "Synchronizing graph mutations with simulated network impacts"),
        ("8", "Report Generator Agent (PDF/HTML)", "Level 3", "Person D / A", "5-6 Days", "ReportLab/WeasyPrint layouting & dual-audience executive data assembly"),
        ("9", "PostgreSQL & TimescaleDB Migration", "Level 3", "Person C", "4-5 Days", "Transitioning in-memory session structures to ACID relational storage"),
        ("10", "SIEM/SOAR Outbound Connectors", "Level 3", "Person A", "4-5 Days", "Formatting findings to Splunk HEC, Wazuh, and CEF syslog standards"),
        ("11", "Keycloak SSO & Multi-Tenant RBAC", "Level 3", "Person D", "4-5 Days", "Setting up realm roles (Operator/Auditor) & token validation"),
        ("12", "Human-Approval Checkpoint UI Modal", "Level 2", "Person D", "3-4 Days", "WebSocket real-time approval event handling and operator UI state"),
        ("13", "Process Intelligence Dataset Benchmark", "Level 2", "Person B", "3-4 Days", "Curating 100 labeled device profiles and validating >=90% accuracy"),
        ("14", "AI Incident Response & Patch Planner", "Level 2", "Person A", "3-4 Days", "Prompt engineering & deterministic playbook formatting"),
        ("15", "Production Docker & Grafana DevOps", "Level 1", "Person D", "2-3 Days", "Standard container orchestration & dashboard metrics export")
    ]
    
    for idx, r_data in enumerate(rankings_data):
        is_even = (idx % 2 == 1)
        r = add_styled_row(diff_table, r_data, dcol_w, is_even=is_even)
        # Highlight top 3 as bold
        if idx < 3:
            r.cells[2].paragraphs[0].runs[0].font.color.rgb = RGBColor(0xDC, 0x26, 0x26)  # Red 600
            r.cells[2].paragraphs[0].runs[0].bold = True
    
    doc.add_paragraph().paragraph_format.space_after = Pt(8)
    
    # Detailed Tier Analysis
    doc.add_heading("Detailed Complexity Tier Analysis", level=2)
    
    doc.add_paragraph(
        "• Level 5 (Critical / Extreme Complexity — Rank 1 to 3):\n"
        "  - Digital Twin Sandbox (Rank 1): Requires orchestrating Conpot honeypot containers on demand, replicating "
        "exact target device fingerprints (S7-1200, Modicon), and safely replaying exploit proofs-of-concept without "
        "false-positive failures or container escapes.\n"
        "  - Neo4j Attack Path Graph (Rank 2): Demands deep graph theory to calculate shortest lateral movement paths "
        "across flat network architectures and cross-Purdue conduits. Query latency must remain under 2s for multi-hop searches.\n"
        "  - Governance & Vault Policy Engine (Rank 3): Must serve as an impenetrable software gate. An error could allow "
        "an active packet to disrupt a running PLC, violating the core safety objective of the entire platform."
    )
    
    doc.add_paragraph(
        "• Level 4 (High Complexity — Rank 4 to 7):\n"
        "  - Anomaly Baseline Engine (Rank 4): Involves real-time statistical modeling (z-score computation) on continuous "
        "time-series packet streams without drowning operators in false alarm floods.\n"
        "  - Compliance Engine (Rank 5): Requires translating raw protocol anomalies into rigid regulatory frameworks "
        "(IEC 62443 Security Levels 1-4, NIST SP 800-82, and MITRE ATT&CK for ICS).\n"
        "  - Zero-Disruption Live Pilot (Rank 6): High operational risk during execution; requires continuous monitoring "
        "of PLC scan cycle times to ensure zero jitter."
    )
    
    doc.add_paragraph(
        "• Level 3 to Level 1 (Moderate to Template-Driven Complexity — Rank 8 to 15):\n"
        "  - Focuses on integration, user interface development, database persistence, and standard DevOps packaging. "
        "These tasks carry low algorithmic uncertainty and can proceed at rapid velocity once core engines are stabilized."
    )
    
    # ---------------------------------------------------------------------------
    # Section 4: Implementation Roadmap & Recommended Sprints
    # ---------------------------------------------------------------------------
    h4 = doc.add_heading("4. Implementation Roadmap & Recommended Sprints", level=1)
    h4.paragraph_format.space_before = Pt(14)
    h4.paragraph_format.space_after = Pt(6)
    
    doc.add_paragraph(
        "To guarantee steady progress from the Demo MVP to the complete 12-Agent Enterprise Platform, the remaining "
        "work is structured into 4 sequential two-week sprints:"
    )
    
    sprint_table = doc.add_table(rows=1, cols=4)
    sprint_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    sprint_table.autofit = False
    scol_w = [Inches(1.2), Inches(1.8), Inches(1.8), Inches(1.7)]
    style_table_header(sprint_table.rows[0], scol_w, ["Sprint Window", "Primary Target", "Key Deliverables", "Sync Gate"])
    
    sprint_data = [
        ("Sprint 1 (Weeks 1-2)", "v2.0 Persistence & Compliance Engine", "SQLite/Postgres DB, IEC 62443 mapper, PDF Report Export, Conpot Lab Test", "Sync Point 5 (Compliance & DB Stable)"),
        ("Sprint 2 (Weeks 3-4)", "Continuous Monitoring & Anomaly Baseline", "TimescaleDB traffic baseline, z-score anomaly detector, Proactive alert worker, Daily digest", "Sync Point (Telemetry Baseline Freeze)"),
        ("Sprint 3 (Weeks 5-6)", "Enterprise Governance & Attack Graph", "Policy Engine, HashiCorp Vault broker, Neo4j attack graph, Digital Twin sandbox", "Sync Point 4 & 6 (Full Stack Integration)"),
        ("Sprint 4 (Weeks 7-8)", "Platform Hardening & Live Pilot", "500-device simulated benchmark, zero-disruption physical lab pass, security pen-test", "Final Sync (Production Sign-Off)")
    ]
    
    for idx, s_row in enumerate(sprint_data):
        is_even = (idx % 2 == 1)
        add_styled_row(sprint_table, s_row, scol_w, is_even=is_even)
        
    doc.add_paragraph().paragraph_format.space_after = Pt(12)
    
    add_callout(
        doc,
        "Sprint 1 represents the immediate next step for the team: migrating in-memory session data to persistent "
        "storage, implementing the IEC 62443 compliance tab, and generating downloadable audit PDFs. This will officially "
        "advance Vajra-OT from a prototype demo to v2.0.",
        title="IMMEDIATE NEXT SPRINT"
    )
    
    # Save document with fallback if locked by Microsoft Word
    try:
        doc.save(output_path)
        print(f"\n[OK] Document successfully generated: {output_path}")
    except PermissionError:
        base, ext = os.path.splitext(output_path)
        fallback_path = f"{base}_updated{ext}"
        doc.save(fallback_path)
        print(f"\n[NOTE] Primary file '{os.path.basename(output_path)}' is currently open in Microsoft Word.")
        print(f"[OK] Saved updated copy to: {fallback_path}")
        print("To update the primary file, close Microsoft Word and re-run this script.")


if __name__ == "__main__":
    # Target output path: Docs/Vajra-OT_Remaining_Tasks_and_Work_Plan.docx
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target_docs_dir = os.path.join(project_root, "Docs")
    os.makedirs(target_docs_dir, exist_ok=True)
    target_docx_path = os.path.join(target_docs_dir, "Vajra-OT_Remaining_Tasks_and_Work_Plan.docx")
    
    build_document(target_docx_path)
