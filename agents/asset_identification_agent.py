"""
Agent 4: Asset Identification Agent
Maps discovered assets to vendor/model/firmware via banner grabbing, Modbus device ID, OPC UA browse, SNMP walk.
Demo version uses mocked identification data.
"""

import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class AssetIdentificationAgent:
    """
    Identifies OT assets by gathering vendor, model, and firmware information.
    
    Future extension points:
    - Live Modbus device ID queries (function code 43)
    - OPC UA server browsing
    - SNMP walks for network devices
    - Real banner grabbing from live assets
    """
    
    def __init__(self):
        self.name = "Asset Identification Agent"
        logger.info(f"{self.name} initialized")
    
    def identify_assets(self, discovered_assets: List[Dict], use_real_testbed: bool = False) -> List[Dict]:
        """
        Enrich discovered assets with vendor/model/firmware information.
        
        Args:
            discovered_assets: List of assets from Discovery Agent
            use_real_testbed: If True, attempt live banner grabbing; if False, use mocked data
        
        Returns:
            List of identified assets with vendor/model/firmware fields
        """
        from agents.mocked_data import MOCKED_IDENTIFICATION_DATA
        from agents.testbed_detector import TestbedDetector
        
        # Auto-detect testbed if not explicitly specified
        if not use_real_testbed:
            testbed_available, details = TestbedDetector.check_testbed_availability()
            if not testbed_available:
                logger.warning(
                    "⚠️  Asset Identification: No real testbed detected - using MOCKED identification data"
                )
        
        identified_assets = []
        
        for asset in discovered_assets:
            asset_id = asset.get("id")
            
            if use_real_testbed:
                # TODO: Real implementation for full platform
                # 1. Attempt banner grab on common ports
                # 2. Query Modbus device ID (FC 43, MEI type 14)
                # 3. Browse OPC UA server info
                # 4. SNMP walk for network devices
                logger.info(f"[REAL MODE] Identifying {asset_id} via live banner grab...")
                identification = {}  # Would be populated from real queries
            else:
                # MOCKED MODE: Pull from simulated testbed data
                identification = MOCKED_IDENTIFICATION_DATA.get(asset_id, {})
            
            identified_asset = {
                **asset,
                "vendor": identification.get("vendor", "Unknown"),
                "model": identification.get("model", "Unknown"),
                "firmware_version": identification.get("firmware_version", "Unknown"),
                "device_type": identification.get("device_type", "Unknown"),
                "banner": identification.get("banner"),
                "identification_timestamp": datetime.now().isoformat(),
                "_data_source": "real_testbed" if use_real_testbed else "mocked"
            }
            
            identified_assets.append(identified_asset)
            
            source_indicator = "🔴 MOCKED" if not use_real_testbed else "🟢 REAL"
            logger.info(
                f"{source_indicator} | Identified {asset_id}: {identification.get('vendor')} "
                f"{identification.get('model')} {identification.get('firmware_version')}"
            )
        
        data_source = "real testbed" if use_real_testbed else "mocked data"
        logger.info(f"Successfully identified {len(identified_assets)} assets (source: {data_source})")
        return identified_assets
    
    def deduplicate_by_mac(self, assets: List[Dict]) -> List[Dict]:
        """
        Deduplicate assets by MAC address (handles duplicate discovery events).
        
        Property: For any set of discovery events with duplicate MACs,
        the inventory count equals the number of unique MACs (idempotent deduplication).
        """
        seen_macs = set()
        deduplicated = []
        
        for asset in assets:
            mac = asset.get("mac")
            if mac and mac not in seen_macs:
                seen_macs.add(mac)
                deduplicated.append(asset)
            elif not mac:
                # Keep assets without MAC (shouldn't happen in real OT networks)
                deduplicated.append(asset)
                logger.warning(f"Asset {asset.get('id')} has no MAC address")
        
        if len(assets) != len(deduplicated):
            logger.info(f"Deduplicated {len(assets) - len(deduplicated)} duplicate assets")
        
        return deduplicated
