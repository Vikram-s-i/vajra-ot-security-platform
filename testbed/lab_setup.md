# Isolated OT Testbed Ground Truth & Layout

According to the Vajra-OT demo plan, we are building an isolated lab testbed using a mix of virtual devices (VMs/Docker) and our own PCs.

## Topology

The Discovery Agent scans this network exactly as if it were a factory.

```text
                    Your Laptop
                 (FastAPI + Chatbot)
                         │
               ─────────────────────
                         │
                    Virtual Network
                         │
     ┌──────────────┬──────────────┬──────────────┐
     │              │              │
 OpenPLC #1    OpenPLC #2      Conpot Honeypot
 (PLC)          (PLC)         (Fake PLC/HMI)
     │              │
     └───────┬──────┘
             │
     Engineering Workstation
      (Ubuntu/Windows VM)
```

## What Each Component Is

### 1. OpenPLC (Virtual PLC)
This is the software version of a PLC. Instead of buying a Siemens or Schneider PLC, you install OpenPLC on a VM or Docker container. 
- Example: VM1 runs OpenPLC Runtime on `192.168.10.10`, VM2 runs OpenPLC Runtime on `192.168.10.11`.
- The scanner will see `PLC-01` and `PLC-02`.

### 2. Conpot Honeypot
Conpot pretends to be industrial devices (Siemens PLC, Modbus Server, SNMP Device, HMI), but it is completely fake. It exists only for cybersecurity testing.

### 3. Engineering Workstation
Just another VM (Ubuntu or Windows) running Python, Modbus Client, or OPC UA Client. This represents the engineer's computer that configures PLCs.

### 4. Chatbot Server (Your Laptop)
Runs the FastAPI Backend, Planner, Discovery Agent, and Vulnerability Agent. 

## Physical Devices
Are we using physical devices? **No.**
The plan specifically mentions:
- 2 Virtual PLCs (OpenPLC)
- 1 Conpot Honeypot
- 1–2 Simulated HMI/Engineering Workstations

There is no requirement for real PLC hardware (like an ESP32) in the demo, though physical hardware can be added to this virtual network if available.

## Planted Misconfigurations (Targeted for Detection)
1. **OpenPLC #1:** Default vendor credentials left intact.
2. **OpenPLC #2:** No authentication on Modbus write functions.
