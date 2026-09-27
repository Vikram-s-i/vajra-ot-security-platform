# OpenPLC & Factory I/O Integration Guide

## 1. Overview & Architecture

This guide explains how to set up a **live industrial testbed** combining **OpenPLC**, **Factory I/O (3D Factory Simulator)**, and **Vajra-OT**.

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│                             FACTORY I/O (3D Lab)                            │
│  - 3D Physics Simulation (Conveyors, Sortation Arms, Photoeyes, E-Stops)    │
│  - Modbus TCP Client Driver                                                 │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │ (Modbus TCP Port 502 / 5020)
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          OPENPLC RUNTIME (Virtual PLC)                      │
│  - Executes IEC 61131-3 Ladder Logic / Structured Text                      │
│  - Modbus TCP Server (Holding Registers, Discrete Inputs, Coils)            │
│  - Web HMI Dashboard (Port 8080)                                            │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
                                       ▼ (OT Network Traffic)
┌─────────────────────────────────────────────────────────────────────────────┐
│                         VAJRA-OT SECURITY PLATFORM                          │
│  - Passive Traffic Discovery (SPAN / ARP)                                   │
│  - Guarded Active Probing (Port 502, 102, 8080)                             │
│  - Process Intelligence & Vulnerability Assessment                          │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Target Device Roster & Process Mapping

The testbed models 5 industrial controllers mapped to Factory I/O processes:

| Tag | Simulated Industrial Model | Protocol | Role & Factory I/O Process | Criticality |
| :--- | :--- | :--- | :--- | :--- |
| **PLC-01** | Siemens S7-1200 CPU 1212C | Modbus TCP, S7Comm | **Conveyor & Material Transport** (Conveyor Belt Scene) | **Medium/High** |
| **PLC-02** | Schneider Modicon M221 (TM221CE16R) | Modbus TCP | **Packaging Station** (Box Wrapper / Sorter Scene) | **Medium** |
| **PLC-03** | WAGO PFC200 (750-8212) | Modbus TCP, OPC UA | **Robotic Assembly Cell** (Pick & Place / 2-Axis Robot) | **High** |
| **PLC-04** | Raspberry Pi OpenPLC Runtime v3 | Modbus TCP | **Utilities & Safety Controller** (Emergency Stop Interlocks) | **Critical** |
| **PLC-05** | Conpot Industrial Honeypot | S7Comm, Modbus, SNMP| **Deception Target / Fake PLC-HMI** | **Low** |

---

## 3. Option A: Built-in Native Live Testbed (Zero-Installation)

If you don't have OpenPLC or Docker installed yet, you can run the built-in Python testbed which immediately emulates all 5 assets and accepts Factory I/O connections:

```powershell
# In project root:
backend\venv\Scripts\python.exe testbed/run_live_testbed.py
```

*This binds ports `5020` (Modbus TCP), `1020` (S7Comm), and `8080` (HTTP HMI).*

---

## 4. Option B: Full OpenPLC Runtime Installation

### Step 1: Install OpenPLC Runtime
You can run OpenPLC natively on Windows, Linux, Raspberry Pi, or Docker:

- **Docker Method**:
  ```powershell
  docker run -d -p 502:502 -p 8080:8080 --name openplc-v3 thiagoralves/openplc:v3
  ```
- **Windows / Linux Native Installer**:
  Download OpenPLC Runtime v3 from [openplcproject.com](https://openplcproject.com).

### Step 2: Access the OpenPLC Web Interface
1. Open your browser and navigate to `http://localhost:8080`.
2. Default Login:
   - **Username:** `openplc`
   - **Password:** `openplc`
3. Click **"Start PLC"** on the dashboard. OpenPLC will start listening for Modbus TCP connections on port `502`.

---

## 5. Connecting Factory I/O to OpenPLC

**Factory I/O** is a real-time 3D simulation software that connects directly to OpenPLC over standard Modbus TCP.

### Step 1: Open a Factory I/O Scene
1. Launch **Factory I/O**.
2. Select **Scenes** and pick an industrial scenario:
   - For **PLC-01 (Conveyor)**: Pick *"Assembler"* or *"Separating Station"*.
   - For **PLC-02 (Packaging)**: Pick *"Sorting by Height"*.
   - For **PLC-03 (Robotic Assembly)**: Pick *"Pick & Place (Basic)"*.

### Step 2: Select the Modbus Driver
1. In Factory I/O, click **File** -> **Drivers** (or press `F4`).
2. In the top dropdown, select **Modbus TCP Client**.
3. Click **Configuration** (top right) and set:
   - **Host**: `127.0.0.1` (or your OpenPLC IP)
   - **Port**: `502` (if using Docker/OpenPLC) or `5020` (if using built-in testbed)
   - **Slave ID**: `1` (for PLC-01) or `4` (for PLC-04 Safety)
   - **I/O Points Mapping**:
     - *Digital Inputs (Sensors)*: Count = 16, Offset = 0 (`%IX0.0` .. `%IX1.7`)
     - *Digital Outputs (Actuators)*: Count = 16, Offset = 0 (`%QX0.0` .. `%QX1.7`)
     - *Register Inputs (Analog)*: Count = 8, Offset = 0 (`%IW0` .. `%IW7`)
     - *Register Outputs (Analog)*: Count = 8, Offset = 0 (`%QW0` .. `%QW7`)

### Step 3: Connect & Test
1. Press the **Connect** button in Factory I/O.
2. A green checkmark (`✔`) will appear next to "Modbus TCP Client" indicating live synchronization with OpenPLC.
3. Press the **Play** button in Factory I/O to start the physical 3D simulation.

---

## 6. Running Vajra-OT Against the Live System

While Factory I/O and OpenPLC are running:

1. **Start Vajra Backend**:
   ```powershell
   cd backend
   python main.py
   ```
   *The backend will display: `INFO: ✅ Real testbed detected: 3 OT services available`*

2. **Start Vajra Frontend**:
   ```powershell
   npm run dev
   ```

3. **Execute Security Assessment in Chat**:
   - **Step 1**: *"Discover all ICS/SCADA assets"* -> Scans live Modbus sockets and detects the running PLC nodes.
   - **Step 2**: *"Enrich active assets and identify roles"* -> Interrogates Modbus MEI Device IDs (reads `Siemens`, `Schneider`, `OpenPLC`).
   - **Step 3**: *"Perform vulnerability assessment"* -> Checks default credentials on port 8080 and unauthenticated Modbus write functions.
   - **Step 4**: *"Generate remediation plan"* -> Prioritizes patches for the live controllers.
