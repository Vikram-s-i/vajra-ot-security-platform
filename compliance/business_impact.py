"""
Vajra-OT — FAIR Business Impact Model (Task 37)

Estimates financial risk per vulnerability finding using a simplified
FAIR (Factor Analysis of Information Risk) approach:

  Financial Loss = Downtime Cost/Hour × Estimated Recovery Hours × Criticality Weight

Input:  tagged/prioritized findings + asset criticality
Output: findings enriched with estimated_financial_loss, safety_exposure_tier, and downtime_hours
"""

import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


class BusinessImpactModel:
    """
    Quantifies business impact of vulnerability findings using
    downtime cost, recovery time, and asset criticality.
    """

    # Estimated hourly downtime cost by asset criticality (USD)
    DOWNTIME_COST_PER_HOUR: Dict[str, float] = {
        "Critical": 50_000.0,   # Safety PLC — production halt + safety risk
        "High":     20_000.0,   # Production PLC — line stoppage
        "Medium":    5_000.0,   # HMI/Historian — visibility loss
        "Low":       1_000.0,   # Sensor/honeypot — minimal impact
    }

    # Estimated recovery hours by finding type
    RECOVERY_HOURS: Dict[str, float] = {
        "default_credentials":    0.5,    # Quick password change
        "missing_authentication": 4.0,    # Firewall + ACL reconfiguration
        "cve_match":              8.0,    # Patch cycle + validation
        "insecure_protocol":     24.0,    # Protocol migration project
        "outdated_firmware":      6.0,    # Firmware flash + test
        "unsigned_firmware":     12.0,    # Secure boot upgrade path
        "keyswitch_bypass":       0.25,   # Physical key turn
        "cleartext_management":   2.0,    # Disable telnet, enable SSH
        "dos_exhaustion":         3.0,    # Rate limiting + keepalive config
    }

    # Criticality weight multiplier for risk aggregation
    CRITICALITY_WEIGHT: Dict[str, float] = {
        "Critical": 4.0,
        "High":     3.0,
        "Medium":   2.0,
        "Low":      1.0,
    }

    # Safety exposure tiers
    SAFETY_TIERS = {
        "Critical": "TIER-1: Immediate life-safety and environmental risk",
        "High":     "TIER-2: Production loss with potential safety cascade",
        "Medium":   "TIER-3: Operational degradation, no direct safety risk",
        "Low":      "TIER-4: Minimal operational impact",
    }

    def __init__(self):
        self.name = "Business Impact Model"
        logger.info(f"{self.name} initialized")

    def assess_impact(self, findings: List[Dict]) -> List[Dict]:
        """
        Enrich each finding with financial loss estimate and safety tier.

        Args:
            findings: Prioritized/tagged findings with severity and asset_criticality

        Returns:
            Findings with estimated_financial_loss, safety_exposure_tier,
            estimated_downtime_hours, and criticality_weight fields added
        """
        enriched = []

        for finding in findings:
            criticality = finding.get("asset_criticality", "Medium")
            finding_type = finding.get("finding_type", "")
            severity = finding.get("severity", "Medium")

            cost_per_hour = self.DOWNTIME_COST_PER_HOUR.get(criticality, 5_000.0)
            recovery_hours = self.RECOVERY_HOURS.get(finding_type, 8.0)
            weight = self.CRITICALITY_WEIGHT.get(criticality, 2.0)

            # FAIR-simplified: Loss = hourly cost × recovery time × criticality weight
            estimated_loss = cost_per_hour * recovery_hours * weight

            enriched_finding = {
                **finding,
                "estimated_financial_loss_usd": round(estimated_loss, 2),
                "downtime_cost_per_hour_usd": cost_per_hour,
                "estimated_downtime_hours": recovery_hours,
                "criticality_weight": weight,
                "safety_exposure_tier": self.SAFETY_TIERS.get(criticality, self.SAFETY_TIERS["Medium"]),
            }

            enriched.append(enriched_finding)
            logger.debug(
                "Impact for %s on %s-criticality asset: $%.0f (%.1fh recovery)",
                finding_type, criticality, estimated_loss, recovery_hours,
            )

        logger.info("Business impact assessment complete: %d findings scored", len(enriched))
        return enriched

    def get_total_risk_exposure(self, impact_findings: List[Dict]) -> Dict:
        """
        Aggregate total financial risk exposure across all findings.

        Returns:
            Dict with total loss, breakdown by severity, and top-5 costliest findings
        """
        total_loss = sum(f.get("estimated_financial_loss_usd", 0) for f in impact_findings)

        by_severity: Dict[str, float] = {}
        for f in impact_findings:
            sev = f.get("severity", "Medium")
            by_severity[sev] = by_severity.get(sev, 0) + f.get("estimated_financial_loss_usd", 0)

        # Top 5 costliest findings
        sorted_by_cost = sorted(
            impact_findings,
            key=lambda x: x.get("estimated_financial_loss_usd", 0),
            reverse=True,
        )
        top_5 = [
            {
                "asset_id": f.get("asset_id"),
                "finding_type": f.get("finding_type"),
                "severity": f.get("severity"),
                "estimated_loss_usd": f.get("estimated_financial_loss_usd"),
            }
            for f in sorted_by_cost[:5]
        ]

        return {
            "total_financial_exposure_usd": round(total_loss, 2),
            "breakdown_by_severity": {k: round(v, 2) for k, v in by_severity.items()},
            "top_5_costliest_findings": top_5,
            "finding_count": len(impact_findings),
        }
