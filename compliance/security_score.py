"""
Vajra-OT — OT Security Score & Executive Dashboard Feed (Tasks 65 + 66)

Computes a single 0–100 security posture score from:
  - Identity security (credential hygiene)
  - Protocol exposure (cleartext vs encrypted)
  - Network segmentation gaps
  - Patch/firmware currency
  - Compliance coverage

Also provides an executive-level aggregated metrics feed.
"""

import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


class OTSecurityScore:
    """
    Computes composite 0–100 OT security score and executive metrics feed.

    Score starts at 100 (perfect posture) and deductions are applied
    per finding based on severity and category weight.
    """

    # Deduction weights per finding severity (scaled by asset criticality)
    SEVERITY_DEDUCTIONS = {
        "Critical": 25.0,
        "High":     15.0,
        "Medium":    8.0,
        "Low":       3.0,
    }

    CRITICALITY_IMPACT_MULTIPLIER = {
        "Critical": 2.0,  # Findings on Safety PLCs impact posture heavily
        "High":     1.5,
        "Medium":   1.0,
        "Low":      0.5,
    }

    # Category weights for dimensional scoring (must sum to 1.0)
    CATEGORY_WEIGHTS = {
        "identity":      0.30,   # Credentials & authentication
        "protocol":      0.25,   # Protocol security
        "segmentation":  0.20,   # Network isolation
        "patch_status":  0.15,   # Firmware/software currency
        "compliance":    0.10,   # Framework coverage
    }

    # Map finding types to categories
    FINDING_CATEGORY: Dict[str, str] = {
        "default_credentials":    "identity",
        "missing_authentication": "identity",
        "insecure_protocol":      "protocol",
        "cleartext_management":   "protocol",
        "cve_match":              "patch_status",
        "outdated_firmware":      "patch_status",
        "unsigned_firmware":      "patch_status",
        "keyswitch_bypass":       "segmentation",
        "dos_exhaustion":         "segmentation",
    }

    def __init__(self):
        self.name = "OT Security Score"
        logger.info(f"{self.name} initialized")

    def compute_score(
        self,
        findings: List[Dict],
        total_assets: int = 0,
    ) -> Dict:
        """
        Compute composite security score and dimensional breakdown.

        Args:
            findings: Prioritized/compliance-mapped findings
            total_assets: Total discovered assets for normalization

        Returns:
            Dict with overall_score, dimensional_scores, grade, and risk_level
        """
        if not findings:
            return self._perfect_score(total_assets)

        # Category-level deductions (each category starts at 100)
        category_scores: Dict[str, float] = {
            cat: 100.0 for cat in self.CATEGORY_WEIGHTS
        }
        category_finding_counts: Dict[str, int] = {
            cat: 0 for cat in self.CATEGORY_WEIGHTS
        }

        # Dimensional weighted deductions
        for finding in findings:
            finding_type = finding.get("finding_type", "")
            severity = finding.get("severity", "Medium")
            asset_criticality = finding.get("asset_criticality", "Medium")
            category = self.FINDING_CATEGORY.get(finding_type, "segmentation")

            base_deduction = self.SEVERITY_DEDUCTIONS.get(severity, 8.0)
            crit_mult = self.CRITICALITY_IMPACT_MULTIPLIER.get(asset_criticality, 1.0)
            deduction = base_deduction * crit_mult

            category_scores[category] = max(0.0, category_scores[category] - deduction)
            category_finding_counts[category] += 1

        # Calculate severity-weighted penalty:
        # Each Critical finding applies a severe weight penalty based on asset criticality
        severity_weights = {
            "Critical": 20.0,
            "High":     10.0,
            "Medium":    4.0,
            "Low":       1.0,
        }
        total_risk_penalty = sum(
            severity_weights.get(f.get("severity", "Medium"), 4.0) *
            self.CRITICALITY_IMPACT_MULTIPLIER.get(f.get("asset_criticality", "Medium"), 1.0)
            for f in findings
        )

        # Normalize overall score using dimensional category weights minus risk penalty
        raw_weighted = sum(
            category_scores[cat] * weight
            for cat, weight in self.CATEGORY_WEIGHTS.items()
        )
        overall = round(max(0.0, min(100.0, raw_weighted - total_risk_penalty)), 1)

        grade = self._score_to_grade(overall)
        risk_level = self._score_to_risk_level(overall)

        result = {
            "overall_score": overall,
            "grade": grade,
            "risk_level": risk_level,
            "dimensional_scores": {
                cat: {
                    "score": round(score, 1),
                    "weight": self.CATEGORY_WEIGHTS[cat],
                    "weighted_contribution": round(
                        score * self.CATEGORY_WEIGHTS[cat], 1
                    ),
                    "findings_count": category_finding_counts[cat],
                }
                for cat, score in category_scores.items()
            },
            "total_findings": len(findings),
            "total_assets": total_assets,
        }

        logger.info(
            "Security score: %.1f/100 (%s) — %s",
            overall, grade, risk_level,
        )
        return result

    def generate_executive_feed(
        self,
        score_result: Dict,
        impact_summary: Dict = None,
        compliance_summary: Dict = None,
    ) -> Dict:
        """
        Generate executive dashboard metrics feed (Task 66).

        Combines security score, financial exposure, and compliance gaps
        into a single payload suitable for a C-level dashboard.

        Args:
            score_result: Output from compute_score()
            impact_summary: Output from BusinessImpactModel.get_total_risk_exposure()
            compliance_summary: Output from ComplianceEngine.get_compliance_summary()

        Returns:
            Executive-level metrics dict
        """
        feed = {
            "security_posture": {
                "score": score_result.get("overall_score", 0),
                "grade": score_result.get("grade", "F"),
                "risk_level": score_result.get("risk_level", "Unknown"),
                "trend": "baseline",  # Future: compare with previous scan
            },
            "asset_coverage": {
                "total_assets": score_result.get("total_assets", 0),
                "total_findings": score_result.get("total_findings", 0),
                "findings_per_asset": round(
                    score_result.get("total_findings", 0)
                    / max(score_result.get("total_assets", 1), 1),
                    1,
                ),
            },
            "dimensional_summary": {
                cat: {
                    "score": data["score"],
                    "status": "PASS" if data["score"] >= 70 else "FAIL",
                }
                for cat, data in score_result.get("dimensional_scores", {}).items()
            },
        }

        # Merge financial exposure if available
        if impact_summary:
            feed["financial_exposure"] = {
                "total_risk_usd": impact_summary.get("total_financial_exposure_usd", 0),
                "breakdown_by_severity": impact_summary.get("breakdown_by_severity", {}),
                "top_risk_item": (
                    impact_summary.get("top_5_costliest_findings", [{}])[0]
                    if impact_summary.get("top_5_costliest_findings")
                    else None
                ),
            }

        # Merge compliance gaps if available
        if compliance_summary:
            totals = compliance_summary.get("totals", {})
            feed["compliance_gaps"] = {
                "iec62443_requirements_violated": totals.get("iec62443_violated", 0),
                "nist_80082_controls_violated": totals.get("nist_80082_violated", 0),
                "mitre_techniques_observed": totals.get("mitre_techniques_observed", 0),
            }

        return feed

    # ── Helpers ───────────────────────────────────────────────────────

    def _perfect_score(self, total_assets: int) -> Dict:
        return {
            "overall_score": 100.0,
            "grade": "A+",
            "risk_level": "Minimal",
            "dimensional_scores": {
                cat: {"score": 100.0, "weight": w, "weighted_contribution": w * 100, "findings_count": 0}
                for cat, w in self.CATEGORY_WEIGHTS.items()
            },
            "total_findings": 0,
            "total_assets": total_assets,
        }

    @staticmethod
    def _score_to_grade(score: float) -> str:
        if score >= 95:
            return "A+"
        if score >= 90:
            return "A"
        if score >= 85:
            return "A-"
        if score >= 80:
            return "B+"
        if score >= 75:
            return "B"
        if score >= 70:
            return "B-"
        if score >= 65:
            return "C+"
        if score >= 60:
            return "C"
        if score >= 50:
            return "D"
        return "F"

    @staticmethod
    def _score_to_risk_level(score: float) -> str:
        if score >= 85:
            return "Low Risk"
        if score >= 70:
            return "Moderate Risk"
        if score >= 50:
            return "Elevated Risk"
        if score >= 30:
            return "High Risk"
        return "Critical Risk"
