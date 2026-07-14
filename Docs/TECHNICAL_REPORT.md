# Vajra-OT — Technical Report

> **Version:** MVP v1.0 · **Updated:** July 2026  
> Covers agent implementation, orchestration, testbed fallback architecture, and frontend design.

---

## 1. Architectural Overview

### 1.1 System Layers

```
┌─────────────────────────────────────────────────────────────────┐
│                     REACT FRONTEND (Vite)                       │
│  Dashboard · Chat Console · Topology Graph · Vuln DB · Sim Lab  │
│                     ws://localhost:5173                         │
└────────────────────────┬────────────────────────────────────────┘
                         │  WebSocket (ws://)
┌────────────────────────▼────────────────────────────────────────┐
│               FASTAPI BACKEND  (port 8000)                      │
│   /api/v1/chat  →  Planner Orchestrator                         │
└────────────────────────┬────────────────────────────────────────┘
                         │  Python function calls
┌────────────────────────▼────────────────────────────────────────┐
│                    AGENT PIPELINE                               │
│  Discovery → Identification → Protocol → Process Intelligence   │
│           → Vulnerability Assessment → Severity/Priority        │
│                    → Recommendation                             │
└─────────────────────────────────────────────────────────────────┘
```

### 1.2 Data Flow: How User Commands Become Findings

1. User types a message in the Chat Console (React)
2. Message is sent over WebSocket to `backend/main.py`
3. `orchestration/planner.py` (Planner) receives it and uses keyword detection to decide which agent(s) to invoke
4. Agents execute (real testbed or mocked data), streaming structured JSON back over the WebSocket
5. Frontend parses response type (`discovery`, `assets`, `vulnerabilities`, `recommendations`) and renders the appropriate card UI
6. Dashboard, Topology Graph, and Vuln DB update reactively from the same state

---

## 2. Agent Implementation Details

### 2.1 Planner Agent
**File:** `orchestration/planner.py`  
The stateful orchestration engine. Maintains session context (discovered/identified assets) for the duration of a WebSocket connection.

- Uses a keyword-based state machine (`IDLE`, `AWAITING_SCAN_AUTH`) to route user messages to agent pipelines
- Chains agents sequentially: Discovery → Identification → Protocol Detection → Process Intelligence → Vulnerability Assessment → Severity/Prioritization → Recommendation
- Detects testbed availability at initialisation and passes `testbed_available: bool` flag to all agents
- Does **not** connect to the network itself — delegates all network actions to specialized agents

### 2.2 Discovery Agent
**File:** `agents/discovery_agent.py`  
**Network Connectivity:** Direct to network.

- **Passive mode:** Runs `arp -a` via `subprocess.check_output` to read local ARP cache without sending packets
- **Active mode:** Python `socket` library TCP connect scans with rate limiting and timeouts
- **Ports scanned:** 502, 5020 (Modbus TCP), 102, 1020 (S7Comm), 80, 8080 (HTTP/HMI), 443, 4840 (OPC UA), 161 (SNMP)
- **Mocked output:** Returns `MOCKED_DISCOVERED_ASSETS` from `agents/mocked_data.py` (5 simulated PLCs)

### 2.3 Asset Identification Agent
**File:** `agents/asset_identification_agent.py`  
**Network Connectivity:** Direct (raw sockets).

Fingerprints devices to extract vendor, model, and firmware via:

| Method | Port | Detail |
|--------|------|--------|
| **Modbus MEI (FC 43)** | 502 / 5020 | Sends Function Code 43 / MEI Type 14 "Read Device ID". Parses Object IDs 0 (Vendor), 1 (Product Code), 2 (Revision) from binary response |
| **S7Comm COTP** | 102 / 1020 | COTP Connection Request → S7 Setup Communication → SZL query to extract model (e.g., S7-1200 or S7-300) and firmware version via regex |
| **HTTP Banner Grab** | 80 / 8080 | `GET / HTTP/1.1` request; detects OpenPLC (`openplc` keyword), Conpot (`honey` / `conpot`), or generic HMI via `Server:` header |
- **Mocked output:** Returns `MOCKED_IDENTIFICATION_DATA` from `agents/mocked_data.py`

### 2.4 Protocol Detection Agent
**File:** `agents/protocol_detection_agent.py`  
**Network Connectivity:** Indirect (uses port scan results from Discovery Agent).

Matches discovered open ports against a static dictionary of known OT protocol port mappings:

| Protocol | Port(s) |
|----------|---------|
| Modbus/TCP | 502, 5020 |
| S7Comm | 102, 1020 |
| EtherNet/IP | 2222 |
| BACnet | 47808 |
| DNP3 | 20000 |
| MQTT | 1883, 8883 |
| OPC UA | 4840 |
| SNMP | 161 |

### 2.5 Process Intelligence Agent
**File:** `agents/process_intelligence_agent.py`  
**Network Connectivity:** None — data analysis only.

Assigns Purdue model zones and functional process roles based on identified vendor/model profiles:

| Asset | Role | Criticality | Zone |
|-------|------|-------------|------|
| `plc-conveyor-01` — Siemens S7-1200 | Conveyor & Material Transport | **Critical** | OT-ZONE-A |
| `plc-packaging-02` — Modicon M221 | Packaging Station Control | **High** | OT-ZONE-A |
| `plc-assembly-03` — WAGO PFC200 | Robotic Assembly Cell | **Medium** | OT-ZONE-A |
| `plc-safety-04` — Raspberry Pi / OpenPLC | Utilities, Alarm & Safety | **Critical** | OT-ZONE-A |
| `honeypot-05` — Conpot | Deception Device / Fake PLC-HMI | **Low** | DMZ |

### 2.6 Vulnerability Assessment Agent
**File:** `agents/vulnerability_agent.py`  
**Network Connectivity:** Direct (active probes).

Runs security checks without requiring LLMs:

| Check | Method |
|-------|--------|
| **HTTP Default Credentials** | `urllib.request` HTTP POST with `openplc/openplc` and `admin/admin` |
| **Modbus Missing Auth** | Socket to Modbus TCP, issues FC3 Read Holding Registers — if accepted, flags unauthenticated access |
| **CVE Matching** | Vendor/model/firmware string matched against curated `agents/curated_cve_list.py` |
| **Insecure Protocol** | Detected protocols checked against cleartext protocol list (Modbus/TCP, S7Comm) |

- **Mocked mode:** Yields 26 distinct vulnerability findings across all 5 simulated PLCs
- **Real OpenPLC mode:** Actively detects default credentials (`openplc/openplc`), missing Modbus auth (FC3 unauthenticated), firmware CVE (`CVE-2021-31664`, CVSS 9.8), and insecure protocol flag

### 2.7 Recommendation Agent
**File:** `agents/recommendation_agent.py`  
**Network Connectivity:** None.

10 remediation templates keyed to finding types:

1. **Change Default Credentials** — Password rotation guides, complexity constraints
2. **Implement Authentication Controls** — Firewall/ACL whitelisting, Modbus/TCP Security
3. **Enforce Signed Firmware Policy** — Write-protection audits, signature checks
4. **Lock Key Switch in RUN Mode** — Physical keyswitch guides, remote command locks
5. **Disable Cleartext Legacy Ports** — Telnet/FTP closure, SSH/HTTPS migration
6. **Configure Rate Limiting & TCP Keepalives** — Session limits, SYN flood signatures
7. **Apply Security Patch / Firmware Upgrade** — Maintenance window scheduling, digital twin validation
8. **Mitigate Insecure Protocol Usage** — VLANs, IDS/IPS (Claroty/Nozomi signatures)
9. **Close Unused Network Ports** — Service disabling, port sweep baseline
10. **Secure Remote Access** — Jump server, MFA, RDP/VNC restriction

### 2.8 Severity & Prioritization Pipeline
**File:** `severity/severity_tagger.py`  
**Network Connectivity:** None.

`SeverityTagger` and `PrioritizationEngine` classes take raw vulnerabilities and apply criticality weighting — a finding on a `SAFETY_PLC` scores higher than the identical finding on a `PACKAGING_HMI`.

---

## 3. Frontend Architecture

**Framework:** React + Vite (TypeScript) · Framer Motion · Lucide React  
**Entry:** `src/app/App.tsx` (single file, ~2,900 lines)  
**Port:** `http://localhost:5173`

### 3.1 Key Pages

| Page | Route Key | Description |
|------|-----------|-------------|
| Home Dashboard | `dashboard` | KPI cards, live topology graph, recent alerts, protocol risk chart |
| Threat Assessment Chat | `chat` | 4-step pipeline chat with progressive suggestion bubbles |
| Asset Topology | `topology` | Full-screen SVG network topology with zone highlighting |
| Vulnerability Database | `vulndb` | Sortable CVE list with severity badges and remediation links |

### 3.2 State Management

All scan data (`discoveredDevices`, `enrichedAssets`, `vulnerabilities`, `recommendations`) is:
- **Persisted in `sessionStorage`** — survives HMR / Vite hot reload, lost on tab close
- **Persisted in `localStorage`** — chat message history per conversation ID
- **Never wiped on page navigation** — the dashboard always reflects the latest scan regardless of which page is active

### 3.3 Real-time WebSocket Loop

```
connectWS() → wsRef.current = new WebSocket("ws://localhost:8000/api/v1/chat")
   ↓
onmessage handler → JSON.parse(event.data)
   ↓ dispatches to:
   • "discovery"       → setDiscoveredDevices()
   • "assets"          → setEnrichedAssets()
   • "vulnerabilities" → setVulnerabilities()
   • "recommendations" → setRecommendations()
   • streaming text    → MessageBubble streaming render
```

### 3.4 Simulation Lab (Frontend-Only)

Accessible via the 🧪 button in the top bar. Allows toggling individual PLC nodes ONLINE/OFFLINE via `toggleDeviceStatus()`, which:
1. Mutates the device status in `discoveredDevices` + `enrichedAssets` state
2. Fires an `activeToast` notification (OFFLINE = critical red alert, ONLINE = green info)
3. Instantly updates the SVG topology graph node color and flow particle state

Background threat simulation (`triggerSimulatedThreat()`) runs every 8 seconds **only after** a real discovery scan has populated `discoveredDevices`.

### 3.5 Chat Session Management

- Each conversation is keyed by a `live-{timestamp}` ID
- Messages saved to `localStorage["vajra-chat-history-{id}"]` on every update
- Sidebar shows only real user-created chats (no fake placeholders)
- Inline rename (click ✏️) and delete (click 🗑️ + confirm) on each chat entry
- Progressive pipeline suggestion bubbles are message-history driven (not global state driven) — so a new chat always shows Step 1 first

---

## 4. Testbed Detection & Fallback Architecture

### 4.1 Overview

All agents follow a **graceful fallback pattern**: auto-detect if a real OT testbed is reachable; if not, use mocked data from `agents/mocked_data.py`. The same codebase runs in both modes — zero code changes needed when connecting physical hardware.

### 4.2 Testbed Detector

**File:** `agents/testbed_detector.py`

```python
testbed_available, details = TestbedDetector.check_testbed_availability()
# Probes ports: 502, 5020, 102, 1020, 8080, 4840
# Timeout: 0.5s per port
# Returns True if ANY expected port is open
```

### 4.3 Agent Fallback Pattern

Every network-touching agent follows this pattern:

```python
def scan(self, data, use_real_testbed: bool = False):
    if not use_real_testbed:
        testbed_available, _ = TestbedDetector.check_testbed_availability()
    
    if use_real_testbed:
        logger.info("🟢 REAL MODE: Querying live testbed...")
        result = query_real_device()
    else:
        logger.info("🔴 MOCKED MODE: Using simulated data...")
        result = MOCKED_DATA[key]
    
    result["_data_source"] = "real" if use_real_testbed else "mocked"
    return result
```

### 4.4 Console Log Indicators

| Scenario | Log Output |
|----------|-----------|
| No testbed (default) | `⚠️  No testbed detected - falling back to mocked data` |
| Testbed detected | `✅ Real testbed detected: 3 OT services available` |
| Agent using mocked data | `🔴 MOCKED \| Identified asset-001: Schneider Electric...` |
| Agent using real data | `🟢 REAL \| Identifying asset-001 via live banner grab...` |

### 4.5 Simulated Devices (Mocked Testbed)

All 5 simulated devices are configured in `agents/mocked_data.py`:

| ID | Hostname | IP | Vendor | Model |
|----|----------|----|--------|-------|
| asset-001 | `plc-conveyor-01` | 192.168.10.10 | Siemens | S7-1200 CPU 1212C |
| asset-002 | `plc-packaging-02` | 192.168.10.11 | Schneider Electric | Modicon M221 TM221CE16R |
| asset-003 | `plc-assembly-03` | 192.168.10.20 | WAGO | PFC200 (750-8212) |
| asset-004 | `plc-safety-04` | 192.168.10.30 | Raspberry Pi | Pi 4 running OpenPLC Runtime v3 |
| asset-005 | `honeypot-05` | 192.168.10.50 | Conpot | Simulated Siemens PLC/HMI |

### 4.6 Enabling a Real Testbed

```bash
# 1. Start Conpot honeypots
conpot --template modbus -p 5020
conpot --template http -p 8080

# 2. Start OpenPLC Runtime on port 8080

# 3. Verify
nc -zv 127.0.0.1 5020
curl http://127.0.0.1:8080

# 4. Run backend — will auto-detect and switch to real mode
cd backend && python main.py
# Expected: ✅ Real testbed detected: 2 OT services available
```

---

## 5. Key File Map

| File / Directory | Role |
|-----------------|------|
| `src/app/App.tsx` | Entire React frontend (single-file architecture) |
| `backend/main.py` | FastAPI server + WebSocket handler |
| `orchestration/planner.py` | Stateful pipeline orchestrator |
| `agents/discovery_agent.py` | ARP + TCP port scanning |
| `agents/asset_identification_agent.py` | Modbus MEI / S7Comm / HTTP banner grabbing |
| `agents/protocol_detection_agent.py` | Port-to-protocol mapping |
| `agents/process_intelligence_agent.py` | Purdue model zone + role inference |
| `agents/vulnerability_agent.py` | CVE matching + active credential probes |
| `agents/recommendation_agent.py` | Remediation plan generation |
| `agents/mocked_data.py` | All simulated device/vuln/protocol data |
| `agents/testbed_detector.py` | OT port availability probe |
| `severity/severity_tagger.py` | CVSS weighting + prioritization engine |
| `agents/curated_cve_list.py` | Static CVE advisory database |
| `Docs/LLM_Optimization_Guide.md` | Extensive LLM latency & prompt optimization guide |
| `testbed/` | Lab setup guides and testing scripts |

---

## 6. LLM Orchestration & Custom Models

To minimize prompt latency and maximize parsing consistency for tool routing, the system splits query handling across two custom Ollama profiles:

1. **Vajra Analyst Pro (`vajra-analyst`)**
   * **Base Model:** `qwen3:4b` (temperature `0.1`, context window `8192`)
   * **Purpose:** Deep-dive analysis and detailed response generation. Uses a diagnostic OT cybersecurity persona.
2. **Vajra Analyst Lite (`vajra-analyst-lite`)**
   * **Base Model:** `qwen2.5-coder:1.5b` (temperature `0.1`, context window `8192`)
   * **Purpose:** Fast single-shot classification. Routes requests to specific agents (or rejections) in `< 2.0s`.

The pipeline supports an offline mode where query classification automatically falls back to keyword pattern-matching if the local model times out (`15.0s` limit) or is unavailable.

