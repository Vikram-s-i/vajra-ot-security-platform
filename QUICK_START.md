# Vajra-OT — Quick Start Guide

## What You're Getting

An OT/ICS security assessment platform that:
- Discovers 5 simulated industrial PLCs on a virtual network
- Identifies vendors, models, firmware via Modbus/S7Comm/HTTP banner grabbing
- Finds vulnerabilities (default credentials, missing auth, CVEs, insecure protocols)
- Generates prioritized remediation plans
- Renders a live SVG network topology graph that reacts to device status changes

**All through a 4-turn conversation — or direct button clicks from the Chat Console.**

---

## Installation (5 minutes)

### Prerequisites
```bash
python --version   # Need 3.11+
node --version     # Need 18+
```

### Backend
```bash
# 1. Create virtual environment
python -m venv venv

# 2. Activate it
venv\Scripts\activate       # Windows
# source venv/bin/activate  # Mac / Linux

# 3. Install Python dependencies
pip install -r backend/requirements.txt
```

### Frontend
```bash
# Run from the PROJECT ROOT (c:\Coding\Vajra-OT)
npm install
```

---

## Running

### Terminal 1 — Backend
```bash
cd backend
python main.py
```
Expected output:
```
INFO:  Uvicorn running on http://127.0.0.1:8000
INFO:  ⚠️  No testbed detected — using mocked data for demo
```
The `⚠️ No testbed` message is **normal** — the system uses simulated data when no physical OT hardware is connected.

### Terminal 2 — Frontend
```bash
# From the project root (c:\Coding\Vajra-OT)
npm run dev
```
Expected output:
```
VITE v6  ready in 312 ms
→  Local:  http://localhost:5173
```

Open **http://localhost:5173** in your browser.

---

## The 4-Step Demo Script

Click the suggestion bubbles in the Chat Console **in order**, or type the messages manually:

### Step 1 — Discover Assets
Click: **🔍 Step 1: Discover Assets**  
Or type: `Discover all ICS/SCADA assets on the network`

- System asks for authorization → type `y`
- **Expected:** 5 PLCs discovered, topology graph draws
- Dashboard KPIs update: Total Assets = 5

### Step 2 — Identify Vendors & Roles
Click: **⚙️ Step 2: Identify Vendors & Roles**  
Or type: `Enrich active assets and identify their functional process roles`

- **Expected:** Vendor/model/firmware for all 5 devices
- Topology node sub-labels update to show model names
- Each device gets a Purdue model zone assignment

### Step 3 — Assess Vulnerabilities
Click: **🛡️ Step 3: Assess Vulnerabilities**  
Or type: `Perform a vulnerability assessment against the enriched assets`

- **Expected:** 26 security findings (3 Critical, 8 High, 11 Medium, 4 Low)
- Vulnerability Database page populates
- Dashboard vuln count updates

### Step 4 — Generate Remediation Plan
Click: **📋 Step 4: Generate Remediation Plan**  
Or type: `Generate prioritized remediation and mitigation recommendations for these findings`

- **Expected:** 4 prioritized remediation plans ranked by risk-reduction impact
- Each plan includes step-by-step implementation guidance

---

## Simulation Lab

Click the **🧪 button** in the top navigation bar to open the Simulation Lab.

- **Toggle device ONLINE/OFFLINE** — click the green/red status button next to any device
- The topology graph node immediately turns gray (offline) or colored (online)
- A toast alert fires: `⚠️ Device Offline: plc-conveyor-01 has become INACTIVE!`
- Background threat alerts fire every 8 seconds after discovery is complete

---

## Connecting a Real Testbed

The system auto-detects if OT services are running locally on known ports:

```bash
# Start Conpot honeypots (simulated PLCs)
conpot --template modbus -p 5020
conpot --template http -p 8080

# Start OpenPLC Runtime (safety PLC simulator)
# → http://localhost:8080 with default login openplc/openplc

# Verify services
nc -zv 127.0.0.1 5020
curl http://127.0.0.1:8080
```

When any of ports `502, 5020, 102, 1020, 8080, 4840` are open, the backend switches to **real testbed mode** automatically:
```
INFO:  ✅ Real testbed detected — 3 OT services available
```

No code changes required.

---

## Expected Device Names

The following device hostnames are used throughout the system. All labels in the topology graph, simulation lab, and chat responses use these exact names:

| Hostname | IP | Vendor | Model | Role |
|----------|----|--------|-------|------|
| `plc-conveyor-01` | 192.168.10.10 | Siemens | S7-1200 CPU 1212C | Conveyor & Material Transport |
| `plc-packaging-02` | 192.168.10.11 | Schneider Electric | Modicon M221 | Packaging Station |
| `plc-assembly-03` | 192.168.10.20 | WAGO | PFC200 (750-8212) | Robotic Assembly Cell |
| `plc-safety-04` | 192.168.10.30 | Raspberry Pi | OpenPLC Runtime v3 | Safety & Alarms |
| `honeypot-05` | 192.168.10.50 | Conpot | Simulated Siemens PLC/HMI | Deception / Honeypot |

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `WebSocket connection closed` immediately | Make sure `cd backend && python main.py` is running |
| Assets show 0 on dashboard | Run Step 1 (Discover) from the Chat Console — assets persist until tab close |
| Graph shows no nodes | Either run Step 1 scan, or toggle **Demo Mode** off → **Live Mode** |
| Topology shows wrong hostnames | Check that backend returned JSON with `hostname` field — graph always uses hostname as primary label |
| Chat started at Step 4 / Step 6 | This was a bug (fixed v1.0): pipline bubbles now track current chat messages, not global state |

---

## Key Files

| File / Directory | Description |
|-----------------|-------------|
| `src/app/App.tsx` | React frontend (all pages, components, WebSocket client) |
| `backend/main.py` | FastAPI server + WebSocket endpoint |
| `orchestration/planner.py` | Pipeline orchestrator (keyword intent detection) |
| `agents/mocked_data.py` | All simulated device, protocol, and vulnerability data |
| `agents/testbed_detector.py` | OT port availability probing |
| `TECHNICAL_REPORT.md` | Full agent architecture and implementation details |
