"""
Agent 5: Protocol Detection Agent
Classifies OT protocols (Modbus/TCP, OPC UA, PROFINET, EtherNet/IP, DNP3, BACnet, MQTT, S7Comm).
Demo version uses mocked protocol traffic.
"""

import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class ProtocolDetectionAgent:
    """
    Detects and classifies OT/ICS protocols in use by each asset.
    
    Future extension points:
    - Deep packet inspection with Suricata IDS rules
    - Real-time pcap analysis with Scapy
    """
    
    # Protocol port mappings (standard and emulated/lab ports)
    PROTOCOL_PORTS = {
        502: "Modbus/TCP",
        5020: "Modbus/TCP",
        5022: "Modbus/TCP",
        5023: "Modbus/TCP",
        5024: "Modbus/TCP",
        5025: "Modbus/TCP",
        4840: "OPC UA",
        4842: "OPC UA",
        4843: "OPC UA",
        4844: "OPC UA",
        102: "S7Comm (ISO-TSAP)",
        1020: "S7Comm (ISO-TSAP)",
        10205: "S7Comm (ISO-TSAP)",
        2222: "EtherNet/IP",
        47808: "BACnet",
        20000: "DNP3",
        1883: "MQTT",
        8883: "MQTT over TLS",
        80: "HTTP Web Server",
        8080: "HTTP HMI",
        8085: "HTTP HMI",
        8443: "HTTPS Web Server",
        8444: "HTTPS Web Server",
        8445: "HTTPS Web Server",
        8446: "HTTPS Web Server",
        161: "SNMP",
        16105: "SNMP"
    }
    
    def __init__(self):
        self.name = "Protocol Detection Agent"
        logger.info(f"{self.name} initialized")
    
    def detect_protocols(self, identified_assets: List[Dict], use_real_testbed: bool = False) -> List[Dict]:
        """
        Detect OT protocols in use by each asset.
        
        Args:
            identified_assets: List of assets from Asset Identification Agent
            use_real_testbed: If True, analyze real ports; if False, use mocked data
        
        Returns:
            List of assets enriched with protocol information
        """
        from agents.mocked_data import MOCKED_PROTOCOL_TRAFFIC
        from agents.testbed_detector import TestbedDetector
        
        # Auto-detect testbed if not explicitly specified
        if not use_real_testbed:
            testbed_available, details = TestbedDetector.check_testbed_availability()
            if not testbed_available:
                logger.warning(
                    "WARNING:agents.protocol_detection:⚠️  Protocol Detection: No real testbed detected - using MOCKED protocol data"
                )
        
        enriched_assets = []
        
        for asset in identified_assets:
            asset_id = asset.get("id")
            ports = asset.get("ports", [])
            
            if use_real_testbed:
                logger.info(f"🟢 REAL | Analyzing ports for {asset_id} to detect protocols...")
                
                # Check which of the open ports are OT protocols
                detected_ports = [p for p in ports if p in self.PROTOCOL_PORTS]
                
                if len(detected_ports) > 1:
                    protocol_data = {
                        "protocol": "Multiple",
                        "ports": detected_ports,
                        "traffic_sample": "scada_multi_protocol"
                    }
                elif len(detected_ports) == 1:
                    port = detected_ports[0]
                    proto_name = self.PROTOCOL_PORTS[port]
                    
                    # Populate extra metadata for Modbus
                    if proto_name == "Modbus/TCP":
                        protocol_data = {
                            "protocol": "Modbus/TCP",
                            "port": port,
                            "function_codes": [1, 2, 3, 4, 5, 6, 15, 16],
                            "traffic_sample": "modbus_read_holding_registers"
                        }
                    else:
                        protocol_data = {
                            "protocol": proto_name,
                            "port": port,
                            "traffic_sample": f"{proto_name.lower().replace('/', '_')}_traffic"
                        }
                else:
                    protocol_data = {
                        "protocol": "Unknown",
                        "ports": ports
                    }
            else:
                # MOCKED MODE: Pull from simulated protocol traffic
                protocol_data = MOCKED_PROTOCOL_TRAFFIC.get(asset_id, {})
                
            if not protocol_data:
                # Fallback if asset_id is not in mock registry
                protocol_data = MOCKED_PROTOCOL_TRAFFIC.get(
                    "asset-001" if "001" in asset_id else
                    "asset-002" if "002" in asset_id else
                    "asset-003" if "003" in asset_id else
                    "asset-004" if "004" in asset_id else "asset-005", {}
                )
            
            enriched_asset = {
                **asset,
                "protocols": self._extract_protocols(protocol_data),
                "protocol_details": protocol_data,
                "_data_source": "real_testbed" if use_real_testbed else "mocked"
            }
            
            enriched_assets.append(enriched_asset)
            
            source_indicator = "🟢 REAL" if use_real_testbed else "🔴 MOCKED"
            logger.info(
                f"{source_indicator} | Detected protocols for {asset_id}: "
                f"{', '.join(enriched_asset['protocols'])}"
            )
        
        data_source = "real port analysis" if use_real_testbed else "mocked data"
        logger.info(f"Successfully detected protocols for {len(enriched_assets)} assets (source: {data_source})")
        return enriched_assets
    
    def _extract_protocols(self, protocol_data: Dict) -> List[str]:
        """Extract list of protocol names from protocol data."""
        protocols = []
        
        if "protocol" in protocol_data:
            protocol = protocol_data["protocol"]
            if protocol == "Multiple":
                # Multiple protocols detected
                ports = protocol_data.get("ports", [])
                for port in ports:
                    if port in self.PROTOCOL_PORTS:
                        protocols.append(self.PROTOCOL_PORTS[port])
            else:
                protocols.append(protocol)
        
        return protocols if protocols else ["Unknown"]
    
    def parse_modbus_frame(self, frame_bytes: bytes) -> Optional[Dict]:
        """
        Parse Modbus/TCP frame (for property testing - round trip validation).
        """
        pass
