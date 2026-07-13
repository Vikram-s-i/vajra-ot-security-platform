# Vajra-OT Agent Architecture and Technical Implementation Report

This report details the technical implementation of the agents in the Vajra-OT platform. It covers their orchestration, network connectivity architecture, protocols used, parameters scanned, and the specific files responsible for their logic.

## 1. Architectural Overview and Orchestration

**Dashboard vs. Direct Network Connection**
The Vajra-OT backend serves as an API (via FastAPI and WebSockets) that the dashboard (Chat UI) connects to. The agents themselves are instantiated by a central **Planner** in the backend. 
- **User/Dashboard Interaction**: The user interacts with the dashboard, sending commands over WebSocket to the `Planner`.
- **Agent Network Interaction**: The agents (when authorized and in `use_real_testbed=True` mode) communicate **directly to the network** using standard OS tools and Python networking libraries (like `socket` and `urllib`). They do not route their probes through the dashboard. 

**The Planner Agent (`c:\Coding\Vajra-OT\orchestration\planner.py`)**
The `Planner` is the stateful orchestration engine of the backend. It maintains the session context (such as the list of discovered and identified assets) for the duration of the WebSocket connection. 
* **How it works:** It uses a simple state machine (e.g., `IDLE`, `AWAITING_SCAN_AUTH`) and parses user messages for keywords (like "scan", "what do", "vulnerabilit", "fix") to trigger specific assessment pipelines. It sequentially chains the agents: Discovery → Identification → Protocol Detection → Process Intelligence → Vulnerability Assessment → Severity/Prioritization → Recommendation.
* **Network Connectivity:** The Planner itself does not connect to the network; it delegates all network interactions to the specialized agents it instantiates.

---

## 2. Technical Implementation of Agents

### 2.1. Discovery Agent
* **File:** `c:\Coding\Vajra-OT\agents\discovery_agent.py`
* **Network Connectivity:** Direct to network.
* **How it works (Passive):** Uses `subprocess.check_output` to run OS-level `arp -a` commands. It parses the local ARP cache to find active IP and MAC addresses without sending any network packets.
* **How it works (Active):** Uses Python's built-in `socket` library to execute TCP connect scans with rate-limiting and timeouts.
* **Parameters/Ports Scanned:** 502 & 5020 (Modbus TCP), 102 & 1020 (S7Comm), 80 & 8080 (HTTP), 443 (HTTPS), 4840 (OPC UA), 161 (SNMP).

### 2.2. Asset Identification Agent
* **File:** `c:\Coding\Vajra-OT\agents\asset_identification_agent.py`
* **Network Connectivity:** Direct to network (raw sockets).
* **How it works:** Fingerprints devices to determine the vendor, model, and firmware by sending raw bytes over TCP sockets.
* **Protocols & Methods:**
  * **Modbus TCP:** Connects to port 502/5020 and sends a Modbus MEI query (Function Code 43, Read Device ID). Parses the binary response to extract Vendor and Model fields.
  * **S7Comm:** Connects to port 102/1020, sends a COTP Connection Request, S7 setup payload, and an SZL query to read device information (e.g., S7-1200 or S7-300).
  * **HTTP:** Connects to port 80/8080 and sends a standard `GET / HTTP/1.1` request to perform banner grabbing (looking for keywords like "openplc" or server headers).

### 2.3. Protocol Detection Agent
* **File:** `c:\Coding\Vajra-OT\agents\protocol_detection_agent.py`
* **Network Connectivity:** Indirect (relies on Discovery Agent's port scan results).
* **How it works:** Matches the open ports discovered on each asset against a hardcoded static dictionary mapping known OT protocol ports to their names.
* **Protocols Tracked:** Modbus/TCP (502/5020), S7Comm (102/1020), EtherNet/IP (2222), BACnet (47808), DNP3 (20000), MQTT (1883/8883), OPC UA (4840), SNMP (161).

### 2.4. Process Intelligence Agent
* **File:** `c:\Coding\Vajra-OT\agents\process_intelligence_agent.py`
* **Network Connectivity:** None (data analysis only).
* **How it works:** Assigns Purdue model network zones and functional roles dynamically based on identified model profiles. Supports the 5 target PLCs:
  1. **PLC-01**: Siemens S7-1200 CPU 1212C (Modbus TCP) — Conveyor & Material Transport (Criticality: Critical; Zone: OT-ZONE-A)
  2. **PLC-02**: Modicon M221 TM221CE16R (Modbus TCP) — Packaging Station (Criticality: High; Zone: OT-ZONE-A)
  3. **PLC-03**: WAGO PFC200 750-8212 (Modbus TCP/OPC UA) — Robotic Assembly (Criticality: Medium; Zone: OT-ZONE-A)
  4. **PLC-04**: Raspberry Pi 4/5 running OpenPLC Runtime (Modbus TCP) — Utilities, Alarm & Safety (Criticality: Critical; Zone: OT-ZONE-A)
  5. **PLC-05**: Conpot Siemens simulation (Modbus TCP/SNMP) — Deception Device / Fake PLC-HMI (Criticality: Medium; Zone: DMZ)

### 2.5. Vulnerability Assessment Agent
* **File:** `c:\Coding\Vajra-OT\agents\vulnerability_agent.py`
* **Network Connectivity:** Direct to network (active probes).
* **How it works:** Conducts security checks without requiring LLMs.
* **Protocols & Methods:**
  * **HTTP Default Credentials:** Uses `urllib.request` to actively send HTTP POST logins (`openplc` / `openplc` or basic authentication `admin:admin`) to test if default credentials are active.
  * **Modbus Missing Authentication:** Connects via `socket` to Modbus TCP and issues a benign `Read Holding Registers` (Function Code 3). If accepted, flags unauthenticated access.
  * **CVE Matching:** Matches identified vendor/model/firmware strings against curated CVE advisory entries in `agents/curated_cve_list.py`.
  * **Insecure Protocols:** Checks detected protocols against cleartext standards (Modbus/TCP, S7Comm).
* **Simulated Environment (Fallback Mode):** Yields **26 distinct vulnerability findings** prioritized across the 5 PLCs.
* **Real OpenPLC Connected Mode:** When a real OpenPLC instance is scanned, the agent actively detects:
  1. Default credentials vulnerability (verifying `openplc`/`openplc` HTTP dashboard login).
  2. Missing authentication vulnerability (connecting to Modbus port 502/5020 and verifying unauthenticated FC3 read/write query execution).
  3. Known firmware CVE matching (grabbing version string "v3" and reporting `CVE-2021-31664` buffer overflow, CVSS 9.8).
  4. Insecure protocol warning (flagging unencrypted Modbus/TCP usage).

### 2.6. Recommendation Agent
* **File:** `c:\Coding\Vajra-OT\agents\recommendation_agent.py`
* **Network Connectivity:** None (data analysis only).
* **Remediation Techniques Configured:** Contains **10 distinct remediation templates** mapping to all parsed finding types:
  1. **Change Default Credentials**: Password manager generation guide, vendor management settings, password complexity constraints.
  2. **Implement Authentication Controls**: Firewall/ACL whitelisting, IP blacklisting, Modbus/TCP Security configurations.
  3. **Enforce Signed Firmware Policy**: write-protection toggle audits, password security on programming interfaces, signature vendor checks.
  4. **Lock Key Switch in RUN Mode**: physical keyswitch inspection guides, remote command locks, logic checksum verify checks.
  5. **Disable Cleartext Legacy Ports**: Telnet/FTP closure routines, secure SSH/HTTPS migrations.
  6. **Configure Rate Limiting & TCP Keepalives**: session limits, keepalive optimizations, SYN flood signature definitions.
  7. **Apply Security Patch / Firmware Upgrade**: Maintenance window scheduling, test verification in a digital twin, config backups, post-upgrade audits.
  8. **Mitigate Insecure Protocol Usage**: Network segmentation (VLANs), IDS/IPS signatures (Claroty/Nozomi).
  9. **Close Unused Network Ports**: Service disabling (Telnet/FTP), port sweep baseline audits.
  10. **Secure Remote Access**: Jump server setup, Multi-Factor Authentication (MFA), RDP/VNC restriction.

## 3. Severity and Prioritization Pipeline
* **Files Involved:** `c:\Coding\Vajra-OT\severity\severity_tagger.py` (Orchestrated by Planner)
* **Network Connectivity:** None.
* **How it works:** Contains `SeverityTagger` and `PrioritizationEngine` classes that take the raw vulnerabilities and assign scores. They weight vulnerabilities against the `criticality` metric provided by the Process Intelligence agent, ensuring that a vulnerability on a `SAFETY_PLC` is prioritized higher than the exact same vulnerability on a `PACKAGING_HMI`.

