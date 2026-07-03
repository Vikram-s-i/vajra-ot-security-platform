# Severity Tagging Rules - Vajra-OT

This document outlines the rules for assigning severity ratings (**Critical**, **High**, **Medium**, **Low**) to findings discovered during passive and active scans. Severity classification is computed by combining the **vulnerability impact tier** and the **asset criticality** (inferred by the Process Intelligence agent).

---

## 1. Asset Criticality Definition

Different assets in an industrial control system have varying levels of operational importance:

| Criticality Level | Asset Types (Process Role) | Impact description |
|---|---|---|
| **Critical** | Safety PLCs (SIS), Boiler/Reactor Controller PLCs, SCADA Servers | Disruption directly threatens human life, environmental safety, or core production. |
| **High** | Production Conveyor PLCs, Water Valve PLCs, SCADA HMIs | Disruption stops production but does not instantly violate primary safety lines. |
| **Medium** | Historian Servers, Engineering Workstations, Network Switches | Disruption affects visibility or configuration access, but the process continues running. |
| **Low** | Field Sensors, DHCP/DNS servers, non-essential clients | Minimal direct impact on primary or secondary control loops. |

---

## 2. Vulnerability Impact Tiering

Vulnerabilities are classified into tiers based on their technical severity:

- **Tier 1 (Severe Remote Compromise / Command Execution):**
  - Default vendor credentials on a control interface (HTTP, SSH, VNC).
  - Unauthenticated firmware update capability.
  - *Base Severity: Critical*
- **Tier 2 (Direct Process Manipulation):**
  - Unsecured Modbus TCP or S7Comm write commands enabled (No Authentication).
  - Known public RCE CVEs (e.g., Log4j on SCADA, OPC UA server vulnerabilities).
  - *Base Severity: High*
- **Tier 3 (Cleartext Exposure / Passive Sniffing):**
  - SCADA HMI login page operating over HTTP rather than HTTPS (cleartext passwords).
  - Weak cryptographic suites.
  - *Base Severity: Medium*
- **Tier 4 (Information Leak / Outdated Client):**
  - Device banner leaks internal IP, MAC, firmware builds, or system details.
  - *Base Severity: Low*

---

## 3. Integrated Severity Scoring Matrix

The final severity is adjusted based on the asset's criticality to avoid alarm fatigue (e.g., a default credential on a dummy sensor is High, but on a Boiler Safety PLC it is Critical).

| Vulnerability Base \ Asset Criticality | Critical Asset | High Criticality Asset | Medium Criticality Asset | Low Criticality Asset |
|---|---|---|---|---|
| **Tier 1 (Base: Critical)** | **Critical** | **Critical** | **High** | **Medium** |
| **Tier 2 (Base: High)** | **Critical** | **High** | **Medium** | **Low** |
| **Tier 3 (Base: Medium)** | **High** | **Medium** | **Medium** | **Low** |
| **Tier 4 (Base: Low)** | **Medium** | **Low** | **Low** | **Low** |

### Example Tagging Scenarios:
1. **Scenario A:** Default credentials (`admin:admin`) found on the web console of a **Safety PLC** (Critical Asset).
   - *Resulting Severity:* **Critical**
2. **Scenario B:** HTTP web access enabled on a **Local HMI Panel** (High Criticality Asset).
   - *Resulting Severity:* **Medium**
3. **Scenario C:** Insecure Modbus TCP writes allowed on a **Water Valve PLC** (High Criticality Asset).
   - *Resulting Severity:* **High**
