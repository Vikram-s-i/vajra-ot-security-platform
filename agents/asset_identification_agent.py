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
    
    def identify_assets(self, discovered_assets: List[Dict]) -> List[Dict]:
        """
        Enrich discovered assets with vendor/model/firmware information.
        
        Args:
            discovered_assets: List of assets from Discovery Agent
        
        Returns:
            List of identified assets with vendor/model/firmware fields
        """
        from agents.mocked_data import MOCKED_IDENTIFICATION_DATA
        
        identified_assets = []
        
        for asset in discovered_assets:
            asset_id = asset.get("id")
            
            # In demo, pull from mocked data
            # In full platform, this would:
            # 1. Attempt banner grab on common ports
            # 2. Query Modbus device ID (FC 43, MEI type 14)
            # 3. Browse OPC UA server info
            # 4. SNMP walk for network devices
            
            identification = MOCKED_IDENTIFICATION_DATA.get(asset_id, {})
            
            identified_asset = {
                **asset,
                "vendor": identification.get("vendor", "Unknown"),
                "model": identification.get("model", "Unknown"),
                "firmware_version": identification.get("firmware_version", "Unknown"),
                "device_type": identification.get("device_type", "Unknown"),
                "banner": identification.get("banner"),
                "identification_timestamp": datetime.now().isoformat()
            }
            
            identified_assets.append(identified_asset)
            logger.info(
                f"Identified {asset_id}: {identification.get('vendor')} "
                f"{identification.get('model')} {identification.get('firmware_version')}"
            )
        
        logger.info(f"Successfully identified {len(identified_assets)} assets")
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
