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
    
    def detect_protocols(self, identified_assets: List[Dict], use_real_testbed: bool = False) -> List[Dict]:
        """
        Detect OT protocols in use by each asset.
        
        Args:
            identified_assets: List of assets from Asset Identification Agent
            use_real_testbed: If True, analyze real pcap traffic; if False, use mocked data
        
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
                    "⚠️  Protocol Detection: No real testbed detected - using MOCKED protocol data"
                )
        
        enriched_assets = []
        
        for asset in identified_assets:
            asset_id = asset.get("id")
            
            if use_real_testbed:
                # TODO: Real implementation for full platform
                # 1. Analyze pcap traffic from passive monitoring
                # 2. Use Suricata protocol detection rules
                # 3. Parse protocol-specific fields
                # 4. Identify non-standard protocol usage
                logger.info(f"[REAL MODE] Detecting protocols for {asset_id} via pcap analysis...")
                protocol_data = {}  # Would be populated from real traffic analysis
            else:
                # MOCKED MODE: Pull from simulated protocol traffic
                protocol_data = MOCKED_PROTOCOL_TRAFFIC.get(asset_id, {})
            
            enriched_asset = {
                **asset,
                "protocols": self._extract_protocols(protocol_data),
                "protocol_details": protocol_data,
                "_data_source": "real_testbed" if use_real_testbed else "mocked"
            }
            
            enriched_assets.append(enriched_asset)
            
            source_indicator = "🔴 MOCKED" if not use_real_testbed else "🟢 REAL"
            logger.info(
                f"{source_indicator} | Detected protocols for {asset_id}: "
                f"{', '.join(enriched_asset['protocols'])}"
            )
        
        data_source = "real pcap traffic" if use_real_testbed else "mocked data"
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
        
        Property: For any valid Modbus frame, parsing then re-serializing
        produces an equivalent frame (round-trip).
        
        TODO: Implement full Modbus parser in full platform version
        """
        # Placeholder for Modbus parser
        # Full implementation would use pymodbus or custom parser
        pass
