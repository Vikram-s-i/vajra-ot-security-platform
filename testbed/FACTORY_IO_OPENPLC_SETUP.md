# OpenPLC v4 & Factory I/O Comprehensive Architecture & Setup Guide

## 1. Overview & Architecture (Why OpenPLC v4 is Superior)

**OpenPLC v4** is a major architectural evolution over legacy OpenPLC v3. Upgrading Vajra-OT to target and support OpenPLC v4 provides substantial benefits:

1. **Native OPC UA Server (Port 4840)**: OpenPLC v4 natively embeds an OPC UA server, allowing modern SCADA systems and Factory I/O to communicate via IEC 62541 standards alongside legacy Modbus TCP.
2. **First-Class REST API (Port 8080 / 443)**: OpenPLC v4 replaces the legacy monolithic web server with a dedicated REST API (`/api/v1/status`, `/api/v1/tags`, `/api/v1/programs`), enabling automated tag introspection, status monitoring, and programmatic control.
3. **Hardened Security Posture & Vulnerability Surface**:
   - Legacy OpenPLC v3 suffered from `CVE-2021-31664` (critical stack buffer overflow in the web server) and insecure session handling.
   - OpenPLC v4 remediates legacy buffer overflows, introduces token-based API authentication, and supports TLS/HTTPS.
   - For Vajra-OT, this enables our agents to perform version-aware audits: detecting whether an endpoint is running insecure legacy v3 or modern v4, inspecting REST API authentication exposures, and assessing OPC UA security policies.
4. **Dual Protocol Factory I/O Integration**: Factory I/O can connect to OpenPLC v4 using **Modbus TCP** OR **OPC UA Client**.

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│                             FACTORY I/O (3D Lab)                            │
│  - 3D Physics Simulation (Conveyors, Sortation Arms, Photoeyes, E-Stops)    │
│  - Dual Drivers: Modbus TCP Client (Port 502/5020) OR OPC UA (Port 4840)   │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │ (Modbus TCP / OPC UA)
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        OPENPLC RUNTIME v4 (Virtual PLC)                     │
│  - Executes IEC 61131-3 Control Logic (Ladder / Structured Text)            │
│  - Modbus TCP Server (Unit IDs 1–5: Siemens, Schneider, WAGO, OpenPLC)      │
│  - Built-in OPC UA Server (Port 4840, opc.tcp://127.0.0.1:4840)             │
│  - Modern Web Management Console & REST API v4.0 (Port 8080)                │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
                                       ▼ (OT Network Assessment)
┌─────────────────────────────────────────────────────────────────────────────┐
│                          VAJRA-OT SECURITY PLATFORM                          │
│  - Passive Traffic Discovery (SPAN / ARP)                                   │
│  - Guarded Active Probing (Ports 502/5020, 102/1020, 4840, 8080)            │
│  - OpenPLC v4 Version & REST API Security Inspection                        │
│  - Process Intelligence & Risk-Reduction Remediation Planning               │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Target Device Roster & Process Mapping

The testbed models 5 industrial controllers mapped to Factory I/O scenes:

| Tag | Unit ID | Industrial Model | Supported Protocols | Role & Factory I/O Scene | Criticality |
| :--- | :---: | :--- | :--- | :--- | :---: |
| **PLC-01** | `1` | Siemens S7-1200 CPU 1212C | Modbus TCP, S7Comm | **Conveyor & Material Transport** (*Assembler / Conveyor Scene*) | **Medium/High** |
| **PLC-02** | `2` | Schneider Modicon M221 | Modbus TCP | **Packaging Station** (*Sorting by Height Scene*) | **Medium** |
| **PLC-03** | `3` | WAGO PFC200 (750-8212) | Modbus TCP, OPC UA | **Robotic Assembly Cell** (*Pick & Place Scene*) | **High** |
| **PLC-04** | `4` | OpenPLC Runtime v4 (Pi 4/5) | Modbus TCP, OPC UA, REST | **Utilities & Safety Controller** (*E-Stop Interlocks*) | **Critical** |
| **PLC-05** | `5` | Conpot Honeypot Decoy | S7Comm, Modbus, SNMP | **Deception Target / Fake PLC-HMI** | **Low** |

---

## 3. Option A: Built-in Live Python Testbed (Turnkey & Fast)

The repository includes a native Python live testbed that emulates OpenPLC v4, OPC UA, Modbus TCP, and Siemens S7Comm with zero external dependencies:

```powershell
# From project root:
backend\venv\Scripts\python.exe testbed/run_live_testbed.py
```

### Active Endpoints & Services:
- **Port 5020**: Modbus TCP server (handles Unit IDs 1–5, function codes `0x01, 0x03, 0x05, 0x06, 0x10, 0x2B`).
- **Port 1020**: Siemens S7Comm ISO-on-TCP server (COTP connection confirm).
- **Port 4840**: OpenPLC v4 native OPC UA server (`opc.tcp://127.0.0.1:4840`).
- **Port 8080**: OpenPLC v4 Web & REST API server (`/api/v1/status`, `/api/v1/tags`, and Web HMI).

---

## 4. Option B: Installing Real OpenPLC v4 Runtime

### Method 1: Docker (Recommended for Containerized Environments)
```powershell
docker run -d \
  -p 502:502 \
  -p 4840:4840 \
  -p 8080:8080 \
  --name openplc-v4 \
  openplc/openplc:v4
```

### Method 2: Linux / Raspberry Pi / Windows WSL
```bash
git clone https://github.com/thiagoralves/OpenPLC_v3.git openplc-v4
cd openplc-v4
git checkout v4.0  # Or latest release branch
./install.sh linux
```

### Accessing OpenPLC v4 Web & REST API:
1. Open your browser to `http://localhost:8080`.
2. Default Login:
   - **Username**: `openplc`
   - **Password**: `openplc`
3. Click **"Start PLC"** to activate Modbus TCP (port `502`) and OPC UA (port `4840`).
4. Test the REST API in your browser or curl:
   ```bash
   curl http://localhost:8080/api/v1/status
   ```

---

## 5. Integrating Factory I/O (3D Industrial Simulation)

Factory I/O provides a real-time, interactive 3D factory floor. You can connect it to OpenPLC v4 using either **Modbus TCP** or **OPC UA**.

### Method 1: Factory I/O via Modbus TCP (Standard)
1. Launch **Factory I/O** and open a scene (e.g. *"Assembler"* for Conveyor PLC-01).
2. Press `F4` or go to **File** -> **Drivers**.
3. Select **Modbus TCP Client** from the dropdown.
4. Click **Configuration** (top right) and set:
   - **Host**: `127.0.0.1`
   - **Port**: `5020` *(for built-in testbed)* or `502` *(for real OpenPLC v4)*
   - **Slave ID**: `1` (for PLC-01 Conveyor) or `4` (for PLC-04 Safety Controller)
   - **Digital Inputs**: Count = `16`, Offset = `0` (maps to OpenPLC `%IX0.0` .. `%IX1.7`)
   - **Digital Outputs**: Count = `16`, Offset = `0` (maps to OpenPLC `%QX0.0` .. `%QX1.7`)
   - **Register Inputs**: Count = `8`, Offset = `0` (maps to OpenPLC `%IW0` .. `%IW7`)
   - **Register Outputs**: Count = `8`, Offset = `0` (maps to OpenPLC `%QW0` .. `%QW7`)
5. Click **Connect** (a green checkmark `✔` will confirm synchronization).
6. Press **Play** in Factory I/O to run the 3D physics simulation.

### Method 2: Factory I/O via OPC UA Client (OpenPLC v4 Native)
1. In Factory I/O, open **File** -> **Drivers**.
2. Select **OPC UA Client** from the dropdown.
3. Click **Configuration** and set:
   - **Server Endpoint URL**: `opc.tcp://127.0.0.1:4840`
   - **Security Policy**: `None` (for testing) or `Basic256Sha256`
   - **Message Security Mode**: `None` or `SignAndEncrypt`
4. Click **Browse Nodes** -> map tags from OpenPLC v4 address space.
5. Click **Connect**.

---

## 6. Running Vajra-OT Assessment Against OpenPLC v4

While OpenPLC v4 and Factory I/O are running:

### Step 1: Start Vajra Backend
```powershell
cd backend
..\backend\venv\Scripts\python.exe main.py
```
*Confirmation in terminal*:
```text
INFO:  ✅ Real testbed detected: 4 OT services available
```
*(Detects Modbus TCP port 5020, S7Comm port 1020, OpenPLC v4 HTTP port 8080, and OPC UA port 4840).*

### Step 2: Start Vajra Frontend
```powershell
npm run dev
```
Open `http://localhost:5173`. The UI header will display **`🟢 Real Testbed`**.

### Step 3: Run the 4-Step Pipeline in Chat
1. **Step 1 ("Discover all ICS/SCADA assets")**:
   - Actively port-scans ports `5020, 1020, 4840, 8080`.
   - Maps OpenPLC v4 as an active, online safety controller.
2. **Step 2 ("Enrich active assets and identify roles")**:
   - Sends Modbus MEI Function Code `0x2B` and probes the HTTP banner on port 8080.
   - Accurately fingerprints `OpenPLC-V4`, `firmware: v4.0-stable`, and `Safety_PLC` role.
3. **Step 3 ("Perform vulnerability assessment")**:
   - Tests default credentials (`openplc:openplc` / `admin:admin`) against the OpenPLC v4 web console.
   - Evaluates unauthenticated Modbus write functions vs. secured OPC UA channels.
4. **Step 4 ("Generate remediation plan")**:
   - Recommends changing default web credentials, enabling TLS on the REST API, and restricting Modbus write function codes using OT Governance policies (`governance/ot_policies.yaml`).
