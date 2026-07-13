"""
Agent 6: Process Intelligence Agent (Lite for Demo)
Infers functional role and criticality of OT assets.
Lite version: functional_role + criticality only (no Purdue level or production-line clustering).
"""

import logging
from typing import Dict, List, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class ProcessRole(str, Enum):
    """Functional roles for OT devices."""
    CONVEYOR_PLC = "Conveyor & Material Transport"
    PACKAGING_PLC = "Packaging Station"
    ASSEMBLY_PLC = "Robotic Assembly"
    SAFETY_PLC = "Utilities, Alarm & Safety Controller"
    DECEPTION_DEVICE = "Deception Device / Fake PLC-HMI"
    HISTORIAN_SERVER = "Historian Server"
    ENGINEERING_WORKSTATION = "Engineering Workstation"
    SCADA_SERVER = "SCADA Server"
    RTU = "RTU"
    FIELD_SENSOR = "Field Sensor"
    NETWORK_SWITCH = "Network Switch"
    FIREWALL = "Firewall"
    UNKNOWN = "Unknown"


class CriticalityLevel(str, Enum):
    """Criticality levels for OT assets."""
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class ProcessIntelligenceAgent:
    """
    Infers what each OT device actually does in the industrial process.
    
    Future extension points:
    - Purdue Model level mapping (Level 0-4)
    - Production line clustering
    - Neo4j topology analysis
    - Communication pattern analysis
    - Tag/register mapping for deeper process understanding
    """
    
    # Role inference rules (aligned with user's PLCs)
    ROLE_INFERENCE_RULES = {
        "conveyor": (ProcessRole.CONVEYOR_PLC, CriticalityLevel.HIGH),
        "packaging": (ProcessRole.PACKAGING_PLC, CriticalityLevel.MEDIUM),
        "assembly": (ProcessRole.ASSEMBLY_PLC, CriticalityLevel.HIGH),
        "safety": (ProcessRole.SAFETY_PLC, CriticalityLevel.CRITICAL),
        "honeypot": (ProcessRole.DECEPTION_DEVICE, CriticalityLevel.LOW),
    }
    
    def __init__(self):
        self.name = "Process Intelligence Agent (Lite)"
        logger.info(f"{self.name} initialized")
    
    def analyze_assets(self, protocol_enriched_assets: List[Dict]) -> List[Dict]:
        """
        Analyze assets and infer functional role + criticality.
        
        Property: For every discovered asset, must return non-null functional_role
        and criticality (completeness invariant), even for unrecognized devices
        (fallback to Unknown/Low).
        
        Args:
            protocol_enriched_assets: Assets with protocol information
        
        Returns:
            Assets enriched with process intelligence
        """
        enriched_assets = []
        
        for asset in protocol_enriched_assets:
            role, criticality = self._infer_role_and_criticality(asset)
            
            enriched_asset = {
                **asset,
                "functional_role": role.value,
                "criticality": criticality.value,
                "process_description": self._generate_description(asset, role, criticality)
            }
            
            enriched_assets.append(enriched_asset)
            logger.info(
                f"Asset {asset.get('id')}: {role.value} - {criticality.value} criticality"
            )
        
        logger.info(f"Process intelligence analysis complete for {len(enriched_assets)} assets")
        return enriched_assets
    
    def _infer_role_and_criticality(
        self,
        asset: Dict
    ) -> tuple[ProcessRole, CriticalityLevel]:
        """
        Infer role and criticality using weighted rule engine.
        
        Rules:
        1. Hostname/tag analysis (primary signal)
        2. Protocol type (secondary signal)
        3. Device type from identification (tertiary signal)
        4. Safety PLCs always Critical regardless of other factors
        """
        hostname = asset.get("hostname", "").lower()
        device_type = asset.get("device_type", "").lower()
        protocols = asset.get("protocols", [])
        
        # Rule 1: Check hostname keywords
        for keyword, (role, criticality) in self.ROLE_INFERENCE_RULES.items():
            if keyword in hostname:
                # Safety PLCs always Critical
                if "safety" in keyword or "s7" in hostname:
                    return ProcessRole.SAFETY_PLC, CriticalityLevel.CRITICAL
                return role, criticality
        
        # Rule 2: Check device type
        for keyword, (role, criticality) in self.ROLE_INFERENCE_RULES.items():
            if keyword in device_type:
                return role, criticality
        
        # Rule 3: Protocol-based inference
        if "Modbus/TCP" in protocols:
            if "plc" in device_type:
                return ProcessRole.CONVEYOR_PLC, CriticalityLevel.HIGH
        
        if "OPC UA" in protocols:
            if "historian" in device_type or "server" in device_type:
                return ProcessRole.HISTORIAN_SERVER, CriticalityLevel.MEDIUM
            if "hmi" in device_type:
                return ProcessRole.PACKAGING_HMI, CriticalityLevel.MEDIUM
        
        # Fallback: Unknown/Low
        logger.warning(f"Could not infer role for asset {asset.get('id')}, defaulting to Unknown/Low")
        return ProcessRole.UNKNOWN, CriticalityLevel.LOW
    
    def _generate_description(
        self,
        asset: Dict,
        role: ProcessRole,
        criticality: CriticalityLevel
    ) -> str:
        """Generate human-readable process description."""
        device_name = asset.get("hostname", asset.get("id"))
        vendor = asset.get("vendor", "Unknown")
        model = asset.get("model", "Unknown")
        protocols = ", ".join(asset.get("protocols", ["Unknown"]))
        
        # Role-specific descriptions
        role_descriptions = {
            ProcessRole.CONVEYOR_PLC: f"controls the conveyor and material transport system",
            ProcessRole.PACKAGING_PLC: f"manages the packaging line station",
            ProcessRole.ASSEMBLY_PLC: f"coordinates the robotic assembly and production cell",
            ProcessRole.SAFETY_PLC: f"manages safety interlocks, alarms, and utilities",
            ProcessRole.DECEPTION_DEVICE: f"acts as a simulated decoy / industrial honeypot to capture scanning activity",
            ProcessRole.HISTORIAN_SERVER: f"stores historical process data and trends",
            ProcessRole.SCADA_SERVER: f"coordinates supervisory control across the facility",
            ProcessRole.ENGINEERING_WORKSTATION: f"used for PLC programming and configuration",
            ProcessRole.RTU: f"remote terminal unit for field I/O",
        }
        
        role_desc = role_descriptions.get(role, f"performs {role.value.lower()} functions")
        
        return (
            f"{device_name} ({vendor} {model}) {role_desc}. "
            f"Uses {protocols}. {criticality.value} criticality."
        )
