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
* **Parameters/Ports Scanned:** 502 & 5020 (Modbus TCP), 102 & 1020 (S7Comm), 80 & 8080 (HTTP), 443 (HTTPS), 4840 (OPC UA).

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
* **Protocols Tracked:** Modbus/TCP (502), S7Comm (102), EtherNet/IP (2222), BACnet (47808), DNP3 (20000), MQTT (1883/8883), OPC UA (4840).

### 2.4. Process Intelligence Agent
* **File:** `c:\Coding\Vajra-OT\agents\process_intelligence_agent.py`
* **Network Connectivity:** None (data analysis only).
* **How it works:** Uses a deterministic, rule-based engine to infer a device's functional role and criticality level. It inspects the hostname string, identified device type (e.g., "safety", "conveyor", "plc"), and protocols detected to assign roles (like `SAFETY_PLC`, `SCADA_SERVER`) and criticality (`CRITICAL`, `HIGH`, `MEDIUM`).

### 2.5. Vulnerability Assessment Agent
* **File:** `c:\Coding\Vajra-OT\agents\vulnerability_agent.py`
* **Network Connectivity:** Direct to network (active probes).
* **How it works:** Conducts security checks without requiring LLMs.
* **Protocols & Methods:**
  * **HTTP Default Credentials:** Uses `urllib.request` to actively send HTTP POST payloads to `/login` endpoints or basic authentication headers (`admin:admin`) to test if factory default credentials are unchanged.
  * **Modbus Missing Authentication:** Connects via `socket` to Modbus ports and sends a benign `Read Holding Registers` (Function Code 3) payload. If the device replies with data rather than dropping the connection, it confirms the protocol lacks authentication.
  * **CVE Matching:** Uses the vendor, model, and firmware strings gathered earlier to search an offline static dictionary mapped in `agents/curated_cve_list.py`.
  * **Insecure Protocols:** Checks the detected protocols against a list of known unencrypted standards (e.g., Modbus/TCP, S7Comm).

### 2.6. Recommendation Agent
* **File:** `c:\Coding\Vajra-OT\agents\recommendation_agent.py`
* **Network Connectivity:** None (data analysis only).
* **Template Location:** The templates are located directly inside the `RecommendationAgent` class as a hardcoded class dictionary named `REMEDIATION_TEMPLATES` (around line 24 in `recommendation_agent.py`).
* **How it works:** Maps the deterministic vulnerability findings (like `missing_authentication` or `default_credentials`) to this pre-defined dictionary of templates. It uses string substitution to generate human-readable remediation steps, tools needed, and urgency messages, injecting specifics like asset names and severity dynamically.

## 3. Severity and Prioritization Pipeline
* **Files Involved:** `c:\Coding\Vajra-OT\severity\severity_tagger.py` (Orchestrated by Planner)
* **Network Connectivity:** None.
* **How it works:** Contains `SeverityTagger` and `PrioritizationEngine` classes that take the raw vulnerabilities and assign scores. They weight vulnerabilities against the `criticality` metric provided by the Process Intelligence agent, ensuring that a vulnerability on a `SAFETY_PLC` is prioritized higher than the exact same vulnerability on a `PACKAGING_HMI`.
