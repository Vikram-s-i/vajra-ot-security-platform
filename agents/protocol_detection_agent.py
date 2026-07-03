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
    - Protocol-specific parsers for each OT protocol
    - Anomaly detection on protocol usage patterns
    """
    
    # Protocol port mappings (standard ports)
    PROTOCOL_PORTS = {
        502: "Modbus/TCP",
        4840: "OPC UA",
        102: "S7Comm (ISO-TSAP)",
        2222: "EtherNet/IP",
        47808: "BACnet",
        20000: "DNP3",
        1883: "MQTT",
        8883: "MQTT over TLS"
    }
    
    def __init__(self):
        self.name = "Protocol Detection Agent"
        logger.info(f"{self.name} initialized")
    
    def detect_protocols(self, identified_assets: List[Dict]) -> List[Dict]:
        """
        Detect OT protocols in use by each asset.
        
        Args:
            identified_assets: List of assets from Asset Identification Agent
        
        Returns:
            List of assets enriched with protocol information
        """
        from agents.mocked_data import MOCKED_PROTOCOL_TRAFFIC
        
        enriched_assets = []
        
        for asset in identified_assets:
            asset_id = asset.get("id")
            
            # In demo, pull from mocked protocol traffic
            # In full platform, this would:
            # 1. Analyze pcap traffic from passive monitoring
            # 2. Use Suricata protocol detection rules
            # 3. Parse protocol-specific fields
            # 4. Identify non-standard protocol usage
            
            protocol_data = MOCKED_PROTOCOL_TRAFFIC.get(asset_id, {})
            
            enriched_asset = {
                **asset,
                "protocols": self._extract_protocols(protocol_data),
                "protocol_details": protocol_data
            }
            
            enriched_assets.append(enriched_asset)
            logger.info(
                f"Detected protocols for {asset_id}: "
                f"{', '.join(enriched_asset['protocols'])}"
            )
        
        logger.info(f"Successfully detected protocols for {len(enriched_assets)} assets")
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
        
        Property: For any valid Modbus frame, parsing then re-serializing
        produces an equivalent frame (round-trip).
        
        TODO: Implement full Modbus parser in full platform version
        """
        # Placeholder for Modbus parser
        # Full implementation would use pymodbus or custom parser
        pass
