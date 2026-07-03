"""
Mocked Discovery Data for Vajra-OT Demo
Simulates what the Discovery Agent would return from a real OT testbed.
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
        "status": "active"
    },
    {
        "id": "asset-002",
        "ip": "192.168.10.11",
        "mac": "00:1A:2B:3C:4D:02",
        "hostname": "plc-boiler-01",
        "discovery_method": "passive_arp",
        "first_seen": "2026-07-03T10:00:00Z",
        "last_seen": "2026-07-03T10:30:00Z",
        "status": "active"
    },
    {
        "id": "asset-003",
        "ip": "192.168.10.20",
        "mac": "00:1A:2B:3C:4D:03",
        "hostname": "hmi-packaging",
        "discovery_method": "passive_arp",
        "first_seen": "2026-07-03T10:00:00Z",
        "last_seen": "2026-07-03T10:30:00Z",
        "status": "active"
    },
    {
        "id": "asset-004",
        "ip": "192.168.10.30",
        "mac": "00:1A:2B:3C:4D:04",
        "hostname": "scada-server",
        "discovery_method": "passive_arp",
        "first_seen": "2026-07-03T10:00:00Z",
        "last_seen": "2026-07-03T10:30:00Z",
        "status": "active"
    },
    {
        "id": "asset-005",
        "ip": "192.168.10.50",
        "mac": "00:1A:2B:3C:4D:05",
        "hostname": "historian-db",
        "discovery_method": "passive_arp",
        "first_seen": "2026-07-03T10:00:00Z",
        "last_seen": "2026-07-03T10:30:00Z",
        "status": "active"
    }
]

# Mocked Modbus/S7Comm packets for protocol detection
MOCKED_PROTOCOL_TRAFFIC = {
    "asset-001": {
        "protocol": "Modbus/TCP",
        "port": 502,
        "function_codes": [1, 3, 6, 16],  # Read coils, read holding regs, write single reg, write multiple regs
        "traffic_sample": "modbus_read_holding_registers"
    },
    "asset-002": {
        "protocol": "Modbus/TCP",
        "port": 502,
        "function_codes": [1, 2, 3, 4],
        "traffic_sample": "modbus_safety_plc"
    },
    "asset-003": {
        "protocol": "OPC UA",
        "port": 4840,
        "traffic_sample": "opcua_hmi_client"
    },
    "asset-004": {
        "protocol": "Multiple",
        "ports": [102, 502, 4840],  # S7Comm, Modbus, OPC UA
        "traffic_sample": "scada_multi_protocol"
    },
    "asset-005": {
        "protocol": "OPC UA",
        "port": 4840,
        "traffic_sample": "opcua_historian"
    }
}

# Mocked identification data (vendor/model/firmware from banner grab)
MOCKED_IDENTIFICATION_DATA = {
    "asset-001": {
        "vendor": "Schneider Electric",
        "model": "Modicon M241",
        "firmware_version": "4.2.1.0",
        "device_type": "PLC",
        "banner": "Modicon M241 v4.2.1.0"
    },
    "asset-002": {
        "vendor": "Siemens",
        "model": "S7-1200",
        "firmware_version": "V3.0",
        "device_type": "Safety PLC",
        "banner": "Siemens SIMATIC S7-1200 V3.0"
    },
    "asset-003": {
        "vendor": "Rockwell Automation",
        "model": "PanelView Plus 7",
        "firmware_version": "12.00.00",
        "device_type": "HMI",
        "banner": "PanelView Plus 7 v12.00.00"
    },
    "asset-004": {
        "vendor": "Wonderware",
        "model": "System Platform",
        "firmware_version": "2020 R2",
        "device_type": "SCADA Server",
        "banner": "Wonderware System Platform 2020 R2"
    },
    "asset-005": {
        "vendor": "OSIsoft",
        "model": "PI Historian",
        "firmware_version": "3.4.460.1",
        "device_type": "Historian",
        "banner": "OSIsoft PI Server v3.4.460.1"
    }
}

# Planted vulnerabilities (guaranteed findings for demo)
PLANTED_VULNERABILITIES = [
    {
        "asset_id": "asset-001",
        "finding_type": "default_credentials",
        "severity": "Critical",
        "title": "Default Vendor Credentials Detected",
        "description": "PLC is using default Schneider Electric credentials (username: admin, password: admin)",
        "evidence": "Successful authentication with default credentials on Modbus TCP port 502",
        "cve": None,
        "cvss_score": None
    },
    {
        "asset_id": "asset-002",
        "finding_type": "missing_authentication",
        "severity": "High",
        "title": "Modbus Write Functions Without Authentication",
        "description": "Safety PLC allows Modbus write operations without authentication",
        "evidence": "Function codes 5, 6, 15, 16 (write functions) accepted without credentials",
        "cve": None,
        "cvss_score": None
    },
    {
        "asset_id": "asset-004",
        "finding_type": "outdated_firmware",
        "severity": "High",
        "title": "Outdated SCADA Software with Known Vulnerabilities",
        "description": "SCADA server running outdated version with known CVEs",
        "evidence": "Wonderware System Platform 2020 R2 - multiple critical CVEs",
        "cve": "CVE-2021-27040",
        "cvss_score": 9.8
    }
]
