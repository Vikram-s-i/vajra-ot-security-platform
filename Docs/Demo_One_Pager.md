# Vajra-OT: AI-Powered ICS Security Assessment Demo

## Overview
Vajra-OT is a safety-first, governed AI platform designed to assess Industrial Control Systems (ICS) and Operational Technology (OT) networks. This proof-of-concept demo showcases a subset of the full platform's capabilities—focusing on conversational interaction, asset discovery, protocol identification, vulnerability assessment, and actionable remediation.

## Core Demonstrated Capabilities

### 1. Network Discovery & Asset Identification
- **Passive & Active Scanning:** Uses passive ARP/mDNS listening alongside rate-limited, safely-gated active queries (Modbus FC43, HTTP HMI).
- **Protocol Detection:** Intelligently fingerprints and categorizes industrial protocols (Modbus TCP, S7Comm, OPC UA) without disrupting critical processes.

### 2. Process Intelligence (Lite)
- Translates basic technical signatures into functional operational context (e.g., classifying a device as a "Level 1 PLC" or "Level 2 HMI").
- Identifies the criticality of assets to inform subsequent risk calculations.

### 3. Vulnerability Assessment
- **Safe Probing:** Actively checks for common misconfigurations like default credentials, weak authentication, and unauthenticated Modbus write functions.
- **Severity Tagging:** Contextualizes findings based on the asset's functional role and network exposure, preventing alert fatigue.

### 4. AI Security Advisor
- Replaces static PDF reports with an interactive, conversational Planner interface.
- Provides plain-language, prioritized remediation plans based on risk-reduction vs. fix-effort (e.g., "Change PLC default credentials immediately — 5-minute fix, closes high-risk path").

## The "Governance Gate" Principle
A core tenet of Vajra-OT is safety. In this demo, this is represented by an explicit Chat Confirmation Gate:
- **No Active Scans Run Unchecked:** The platform pauses and requests human authorization (`y/n`) before sending any active packets to the local network. 

## What's Deferred for the Full Platform
This demo proves the core conversational and parsing AI logic. The full 12-agent platform will include:
- **Digital Twin & Deception Sandbox:** Automatically validating exploits against a honeypot (Conpot) twin instead of production devices.
- **Deep Risk & Compliance Mapping:** Automated alignment with IEC 62443, NIST SP 800-82, and MITRE ATT&CK for ICS.
- **Continuous Monitoring:** TimescaleDB-backed baseline anomaly detection and Zero Trust simulations.
- **Immutable Audit Logging:** Advanced policy engines generating explainability traces for every action taken.

---
*For the complete product roadmap and task breakdown, refer to `tasks.md` in the project repository.*
