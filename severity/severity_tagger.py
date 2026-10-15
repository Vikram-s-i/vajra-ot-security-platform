"""
Severity Tagger
Applies Critical/High/Medium/Low severity to vulnerability findings,
weighted by asset criticality from Process Intelligence Agent.
"""

import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


class SeverityTagger:
    """
    Tags vulnerability findings with severity levels, considering asset criticality.
    
    Property: For any two identical finding types on assets of different criticality,
    the higher-criticality asset's tagged severity must be ≥ the lower-criticality
    asset's (monotonicity).
    """
    
    # Base severity for each finding type
    BASE_SEVERITY = {
        "default_credentials": "Critical",
        "missing_authentication": "High",
        "cve_match": None,  # Uses CVSS score
        "insecure_protocol": "Medium",
        "outdated_firmware": "High"
    }
    
    # Severity escalation based on asset criticality
    SEVERITY_ORDER = ["Low", "Medium", "High", "Critical"]
    
    CRITICALITY_MULTIPLIERS = {
        "Critical": 2,  # Escalate 2 levels
        "High": 1,      # Escalate 1 level
        "Medium": 0,    # No escalation
        "Low": 0        # No escalation
    }
    
    def __init__(self):
        self.name = "Severity Tagger"
        logger.info(f"{self.name} initialized")
    
    def tag_findings(
        self,
        findings: List[Dict],
        assets_with_criticality: List[Dict]
    ) -> List[Dict]:
        """
        Tag findings with final severity based on base severity + asset criticality.
        
        Args:
            findings: List of vulnerability findings
            assets_with_criticality: Assets with criticality field
        
        Returns:
            Findings with final severity tags
        """
        # Build asset criticality lookup (supports both internal id and tag_id)
        asset_criticality_map = {}
        for asset in assets_with_criticality:
            crit = asset.get("criticality", "Medium")
            if "id" in asset:
                asset_criticality_map[asset["id"]] = crit
            if "tag_id" in asset:
                asset_criticality_map[asset["tag_id"]] = crit
        
        tagged_findings = []
        
        for finding in findings:
            asset_id = finding.get("asset_id")
            asset_criticality = asset_criticality_map.get(asset_id, "Medium")
            
            # Get base severity
            finding_type = finding.get("finding_type")
            base_severity = finding.get("severity")  # May already be set from CVE
            
            if not base_severity:
                base_severity = self.BASE_SEVERITY.get(finding_type, "Medium")
            
            # Apply criticality multiplier
            final_severity = self._escalate_severity(base_severity, asset_criticality)
            
            tagged_finding = {
                **finding,
                "severity": final_severity,
                "base_severity": base_severity,
                "asset_criticality": asset_criticality
            }
            
            tagged_findings.append(tagged_finding)
            
            logger.debug(
                f"Tagged {finding_type} on {asset_id}: "
                f"{base_severity} → {final_severity} (asset criticality: {asset_criticality})"
            )
        
        logger.info(f"Tagged {len(tagged_findings)} findings with severity levels")
        return tagged_findings
    
    def _escalate_severity(self, base_severity: str, asset_criticality: str) -> str:
        """
        Escalate severity based on asset criticality.
        
        Property: Monotonicity - higher asset criticality never reduces severity.
        """
        escalation_levels = self.CRITICALITY_MULTIPLIERS.get(asset_criticality, 0)
        
        if escalation_levels == 0:
            return base_severity
        
        current_index = self.SEVERITY_ORDER.index(base_severity)
        new_index = min(current_index + escalation_levels, len(self.SEVERITY_ORDER) - 1)
        
        return self.SEVERITY_ORDER[new_index]


class PrioritizationEngine:
    """
    Prioritizes findings by risk-reduction impact ÷ estimated fix effort.
    """
    
    # Estimated fix effort (in hours) for each finding type
    FIX_EFFORT = {
        "default_credentials": 0.1,  # 5-10 min
        "missing_authentication": 4.0,  # 4 hours (firewall rules + testing)
        "cve_match": 8.0,  # 8 hours (patch testing + deployment)
        "insecure_protocol": 40.0,  # 40 hours (protocol migration project)
        "outdated_firmware": 8.0  # 8 hours (firmware upgrade + testing)
    }
    
    # Risk reduction impact (0-100 scale)
    RISK_REDUCTION_IMPACT = {
        "Critical": 100,
        "High": 70,
        "Medium": 40,
        "Low": 20
    }
    
    def prioritize_findings(self, tagged_findings: List[Dict]) -> List[Dict]:
        """
        Prioritize findings by risk-reduction ÷ effort ratio.
        
        Returns:
            Findings sorted by priority (highest first)
        """
        prioritized = []
        
        for finding in tagged_findings:
            severity = finding.get("severity", "Medium")
            finding_type = finding.get("finding_type", "")
            
            risk_reduction = self.RISK_REDUCTION_IMPACT.get(severity, 40)
            effort = self.FIX_EFFORT.get(finding_type, 8.0)
            
            priority_score = risk_reduction / effort
            
            prioritized.append({
                **finding,
                "priority_score": priority_score,
                "estimated_fix_hours": effort,
                "risk_reduction_impact": risk_reduction
            })
        
        # Sort by priority score (highest first)
        prioritized.sort(key=lambda x: x["priority_score"], reverse=True)
        
        # Add priority rank
        for i, finding in enumerate(prioritized, 1):
            finding["priority_rank"] = i
        
        logger.info(f"Prioritized {len(prioritized)} findings")
        return prioritized
