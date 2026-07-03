# Vajra-OT Phase 1 Testing & Setup Guide

This guide describes how to run and test the Phase 1 components of Vajra-OT on your local machine using an isolated virtual network testbed.

---

## Step 1: Set Up the Virtual Testbed Network

According to the plan, we are using virtual machines and containers, **not** a purely mocked Python simulator. You must set up an isolated Virtual Network (e.g., using VirtualBox Host-Only networking or a Docker bridge network).

### 1. Deploy OpenPLC Instances (Virtual PLCs)
Deploy two instances of OpenPLC to act as your virtual PLCs.
- **Option A (Docker):** 
  ```bash
  docker run -d -p 8080:8080 -p 502:502 --name openplc1 openplc/openplc
  docker run -d -p 8081:8080 -p 503:502 --name openplc2 openplc/openplc
  ```
- **Option B (VM):** Install the OpenPLC runtime on a Linux VM inside your Virtual Network.

### 2. Deploy Conpot Honeypot
Deploy Conpot to act as a decoy Siemens PLC, HMI, or Modbus server.
- **Docker Example:** 
  ```bash
  docker run -d -p 102:102 -p 502:502 --name conpot honeynet/conpot
  ```

### 3. Setup Engineering Workstation
Create a standard Ubuntu or Windows VM on the same virtual network to represent the Engineering Workstation. You can install Modbus or OPC UA clients on this VM to interact with the PLCs.

---

## Step 2: Configure the Backend & Run the Scanner

Your laptop acts as the **Chatbot Server** running FastAPI, Planner, and the Discovery Agents.

1. **Activate virtual environment** and install requirements:
   ```powershell
   python -m venv venv
   .\venv\Scripts\pip install -r backend\requirements.txt
   ```

2. **Configure Target Subnet:**
   Edit `agents/discovery_agent.py` to point to the IP range of your Virtual Network instead of `127.0.0.1` (e.g., `192.168.10.0/24`).

3. **Start the FastAPI Chat Backend**:
   ```powershell
   .\venv\Scripts\python backend\main.py
   ```

---

## Step 3: Frontend Setup & Launch

Open a new terminal window:

1. **Navigate to the UI folder and install dependencies**:
   ```powershell
   cd chat-ui
   npm install
   ```

2. **Start the Vite development server**:
   ```powershell
   npm run dev
   ```
   Open `http://localhost:5173/` in your browser.

---

## Step 4: Run Interactive Tests in Chat UI

1. Open the browser to the Chat UI.
2. Tell the Vajra-OT Assistant to **"Scan my network"**.
3. **Approve** the Active Scan authorization prompt.
4. The Discovery Agent will actively scan your Docker/VM network, natively identifying the OpenPLC and Conpot instances as real industrial assets!
