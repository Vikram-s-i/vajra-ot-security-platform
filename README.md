# Vajra-OT

**AI-powered OT/ICS security assessment platform**

> Discover, identify, assess, and remediate industrial network threats through a 4-step chat conversation with a live topology graph, real-time alerts, and a simulation lab.

---

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+

### 1. Backend
```bash
# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

pip install -r backend/requirements.txt

# Start backend
cd backend
python main.py
# → Uvicorn running on http://127.0.0.1:8000
```

### 2. Frontend
```bash
# From the project root directory
npm install
npm run dev
# → http://localhost:5173
```

> Both commands are run from `c:\Coding\Vajra-OT` (project root).

---

## 4-Step Assessment Pipeline

| Step | Chat Message | What Happens |
|------|--------------|-------------|
| 1 | *"Discover all ICS/SCADA assets"* | ARP + TCP port scan → 5 devices mapped on the topology |
| 2 | *"Enrich active assets and identify roles"* | Modbus MEI / S7Comm / HTTP banner grab → vendor, model, firmware, Purdue zone |
| 3 | *"Perform vulnerability assessment"* | Default credential probes + CVE matching → findings with CVSS scores |
| 4 | *"Generate remediation plan"* | Prioritized fixes ranked by risk-reduction impact |

---

## Architecture

```
React Frontend (Vite + TypeScript)
        │  WebSocket ws://
FastAPI Backend (port 8000)
        │  Python
Planner Orchestrator
        │  chains
Discovery → Asset ID → Protocol → Process Intelligence
        → Vulnerability Assessment → Severity/Priority → Recommendation
```

All agents support **real testbed** and **simulated fallback** modes — same codebase, auto-detected.

---

## Key Features

- **Live Network Topology** — SVG graph with zone highlighting, animated flow particles, ONLINE/OFFLINE node toggling
- **Persistent Dashboard** — KPI cards and alerts survive page navigation and HMR reloads
- **Simulation Lab** — Toggle any PLC device offline/online and watch the graph update instantly with toast alerts
- **Chat History** — Multi-session persistent chat with rename and delete per conversation
- **Progressive Pipeline Bubbles** — Chat UI shows only the next relevant step button (never jumps ahead)
- **Real-time Threat Alerts** — Background scan fires alerts every 8 seconds after first discovery
- **Optimized Tool Routing & Offline Fallback** — Single-model local LLM (`vajra-analyst-lite`) routing under 2s with automatic keyword-based offline fallback, conversation trimming, and security guardrails

---

## Documentation

| File | Purpose |
|------|---------|
| [`Docs/QUICK_START.md`](Docs/QUICK_START.md) | 5-minute setup walkthrough |
| [`Docs/TECHNICAL_REPORT.md`](Docs/TECHNICAL_REPORT.md) | Agent architecture, protocols, testbed fallback, frontend design |
| [`Docs/TESTBED_INTEGRATION_VERIFICATION.md`](Docs/TESTBED_INTEGRATION_VERIFICATION.md) | Code-level verification of all active probes |
| [`Docs/tasks.md`](Docs/tasks.md) | Full 12-agent platform roadmap |
| [`Docs/`](Docs/) | Full documentation directory, PDF system architecture, and team plan |

---

## Current Status

**MVP v1.0 & Local LLM Integration** — All 4 pipeline steps implemented with mocked testbed data and full frontend UI.
- **Optimized Tool Router**: Integrates a single-model local LLM (`vajra-analyst-lite`) with optimized token limits (<500 token system prompt, 1024 context, temperature=0.0) reducing routing latency to <2 seconds.
- **Offline Mode & Fallback**: Automatically falls back to a fast, offline keyword-based pattern router if the local LLM times out or is unavailable.
- **Conversation Management**: Automatically trims history to the last 2 message pairs to control token counts while maintaining session state.
- **Security & Scope Guardrails**: Filters out-of-scope queries and rejects privilege escalation/credential requests directly at the routing level.
- **UI Mode Status Indicators**: Renders real-time indicators for Routing Mode (LLM vs. Offline) and Data Source (Real vs. Simulated) in the UI header and message cards.
- **Hypothesis Testing**: Includes a robust suite of property-based tests verifying prompt size, routing accuracy, security blocks, and performance.

Real testbed (Conpot + OpenPLC) auto-detected when connected — zero code changes required.

Next priorities: Persistent database integration, what-if simulations, compliance mapping (IEC 62443 / NIST SP 800-82), and full 12-agent roadmap. See [`Docs/tasks.md`](Docs/tasks.md).
