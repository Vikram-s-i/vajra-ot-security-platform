"""
Mocked Discovery Data for Vajra-OT Demo
Simulates what the Discovery Agent would return from a real OT testbed.
Aligns exactly with the 5 simulated PLC configurations.
"""

MOCKED_DISCOVERED_ASSETS = [
    {
        "id": "asset-001",
        "ip": "192.168.10.10",
        "mac": "00:1A:2B:3C:4D:01",
        "hostname": "plc-conveyor-01",
        "discovery_method": "passive_arp",
        "first_seen": "2026-07-03T10:00:00Z",
        "last_seen": "2026-07-03T10:30:00Z",
        "status": "active",
        "protocols": ["Modbus TCP", "S7Comm"],
        "criticality": "Critical",
        "vendor": "Siemens",
        "model": "S7-1200 CPU 1212C"
    },
    {
        "id": "asset-002",
        "ip": "192.168.10.11",
        "mac": "00:1A:2B:3C:4D:02",
        "hostname": "plc-packaging-02",
        "discovery_method": "passive_arp",
        "first_seen": "2026-07-03T10:00:00Z",
        "last_seen": "2026-07-03T10:30:00Z",
        "status": "active",
        "protocols": ["Modbus TCP"],
        "criticality": "High",
        "vendor": "Schneider Electric",
        "model": "Modicon M221 (TM221CE16R)"
    },
    {
        "id": "asset-003",
        "ip": "192.168.10.20",
        "mac": "00:1A:2B:3C:4D:03",
        "hostname": "plc-assembly-03",
        "discovery_method": "passive_arp",
        "first_seen": "2026-07-03T10:00:00Z",
        "last_seen": "2026-07-03T10:30:00Z",
        "status": "active",
        "protocols": ["Modbus TCP", "SNMP"],
        "criticality": "Medium",
        "vendor": "WAGO",
        "model": "PFC200 (750-8212)"
    },
    {
        "id": "asset-004",
        "ip": "192.168.10.30",
        "mac": "00:1A:2B:3C:4D:04",
        "hostname": "plc-safety-04",
        "discovery_method": "passive_arp",
        "first_seen": "2026-07-03T10:00:00Z",
        "last_seen": "2026-07-03T10:30:00Z",
        "status": "active",
        "protocols": ["Modbus TCP"],
        "criticality": "Critical",
        "vendor": "Raspberry Pi",
        "model": "Pi 4 running OpenPLC"
    },
    {
        "id": "asset-005",
        "ip": "192.168.10.50",
        "mac": "00:1A:2B:3C:4D:05",
        "hostname": "honeypot-05",
        "discovery_method": "passive_arp",
        "first_seen": "2026-07-03T10:00:00Z",
        "last_seen": "2026-07-03T10:30:00Z",
        "status": "active",
        "protocols": ["S7Comm"],
        "criticality": "Low",
        "vendor": "Conpot",
        "model": "Simulated Siemens PLC/HMI"
    }
]

# Mocked Modbus/S7Comm packets for protocol detection
MOCKED_PROTOCOL_TRAFFIC = {
    "asset-001": {
        "protocol": "Modbus/TCP",
        "port": 502,
        "function_codes": [1, 3, 6, 16],
        "traffic_sample": "modbus_read_holding_registers"
    },
    "asset-002": {
        "protocol": "Modbus/TCP",
        "port": 502,
        "function_codes": [1, 2, 3, 4],
        "traffic_sample": "modbus_packaging_line"
    },
    "asset-003": {
        "protocol": "Multiple",
        "ports": [502, 4840],  # Modbus, OPC UA
        "traffic_sample": "opcua_modbus_robotic_cell"
    },
    "asset-004": {
        "protocol": "Modbus/TCP",
        "port": 502,
        "traffic_sample": "openplc_safety_runtime"
    },
    "asset-005": {
        "protocol": "Multiple",
        "ports": [502, 161],  # Modbus, SNMP
        "traffic_sample": "conpot_deception_traffic"
    }
}

# Mocked identification data (vendor/model/firmware from banner grab)
MOCKED_IDENTIFICATION_DATA = {
    "asset-001": {
        "vendor": "Siemens",
        "model": "S7-1200 CPU 1212C",
        "firmware_version": "V3.0",
        "device_type": "PLC",
        "banner": "Siemens SIMATIC S7-1200 CPU 1212C V3.0"
    },
    "asset-002": {
        "vendor": "Schneider Electric",
        "model": "Modicon M221 (TM221CE16R)",
        "firmware_version": "1.6.2.0",
        "device_type": "PLC",
        "banner": "Schneider Electric Modicon M221 (TM221CE16R) v1.6.2.0"
    },
    "asset-003": {
        "vendor": "WAGO",
        "model": "PFC200 (750-8212)",
        "firmware_version": "03.10.10(22)",
        "device_type": "PLC",
        "banner": "WAGO PFC200 (750-8212) v03.10.10"
    },
    "asset-004": {
        "vendor": "Raspberry Pi",
        "model": "Pi 4 running OpenPLC",
        "firmware_version": "v3",
        "device_type": "Industrial PLC",
        "banner": "Raspberry Pi 4 running OpenPLC Runtime v3"
    },
    "asset-005": {
        "vendor": "Conpot",
        "model": "Simulated Siemens PLC/HMI",
        "firmware_version": "0.6.0",
        "device_type": "Industrial Honeypot",
        "banner": "Conpot Simulated Siemens PLC/HMI v0.6.0"
    }
}

# Planted vulnerabilities (guaranteed findings for demo)
PLANTED_VULNERABILITIES = [
    {
        "asset_id": "asset-001",
        "finding_type": "default_credentials",
        "severity": "Critical",
        "title": "Default Vendor Credentials Active",
        "description": "Siemens PLC-01 is using factory-default credentials (username: admin, password: admin)",
        "evidence": "Successful authentication with default credentials on Modbus TCP port 502",
        "cve": None,
        "cvss_score": None
    },
    {
        "asset_id": "asset-002",
        "finding_type": "missing_authentication",
        "severity": "High",
        "title": "Modbus Write Functions Without Authentication",
        "description": "Schneider PLC-02 allows Modbus write operations without authentication",
        "evidence": "Function codes 5, 6, 15, 16 (write functions) accepted without credentials",
        "cve": None,
        "cvss_score": None
    },
    {
        "asset_id": "asset-004",
        "finding_type": "outdated_firmware",
        "severity": "High",
        "title": "Outdated OpenPLC Software with Known Vulnerabilities",
        "description": "OpenPLC safety controller running outdated version with known CVEs",
        "evidence": "OpenPLC Runtime v3 - CVE-2021-31664",
        "cve": "CVE-2021-31664",
        "cvss_score": 9.8
    }
]
