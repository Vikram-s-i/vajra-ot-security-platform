"""
Vajra-OT — Continuous OT Health Digest & Scan Diffing (Task 74)

Compares successive assessment scan sessions to compute asset inventory deltas,
firmware changes, resolved vulnerabilities, newly introduced risks, and overall posture trend.
"""

import logging
from typing import Dict, List, Any
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class HealthDigest:
    """
    Computes deltas between scan sessions and generates executive daily digest summaries.
    """

    def __init__(self):
        self.name = "Health Digest Generator"

    def compute_scan_delta(
        self,
        previous_session: Dict[str, Any],
        current_session: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Compare two scan snapshots (assets, findings, scores).

        Args:
            previous_session: dict containing 'assets', 'findings', 'score'
            current_session: dict containing 'assets', 'findings', 'score'

        Returns:
            Structured delta object.
        """
        prev_assets = {a["id"]: a for a in previous_session.get("assets", [])}
        curr_assets = {a["id"]: a for a in current_session.get("assets", [])}

        # 1. Asset Inventory Deltas
        new_asset_ids = set(curr_assets.keys()) - set(prev_assets.keys())
        removed_asset_ids = set(prev_assets.keys()) - set(curr_assets.keys())

        new_assets = [curr_assets[aid] for aid in new_asset_ids]
        removed_assets = [prev_assets[aid] for aid in removed_asset_ids]

        # 2. Firmware Changes on Existing Assets
        firmware_changes = []
        for aid in set(curr_assets.keys()).intersection(set(prev_assets.keys())):
            old_fw = prev_assets[aid].get("firmware_version")
            new_fw = curr_assets[aid].get("firmware_version")
            if old_fw and new_fw and old_fw != new_fw:
                firmware_changes.append({
                    "asset_id": aid,
                    "hostname": curr_assets[aid].get("hostname", aid),
                    "old_version": old_fw,
                    "new_version": new_fw
                })

        # 3. Vulnerability Deltas (using asset_id + finding_type as unique key)
        prev_finding_keys = {
            f"{f.get('asset_id')}:{f.get('finding_type')}": f
            for f in previous_session.get("findings", [])
        }
        curr_finding_keys = {
            f"{f.get('asset_id')}:{f.get('finding_type')}": f
            for f in current_session.get("findings", [])
        }

        new_finding_keys = set(curr_finding_keys.keys()) - set(prev_finding_keys.keys())
        resolved_finding_keys = set(prev_finding_keys.keys()) - set(curr_finding_keys.keys())

        new_findings = [curr_finding_keys[k] for k in new_finding_keys]
        resolved_findings = [prev_finding_keys[k] for k in resolved_finding_keys]

        # 4. Score Trend
        prev_score = previous_session.get("score", 0.0)
        curr_score = current_session.get("score", 0.0)
        score_diff = round(curr_score - prev_score, 1)

        summary_text = (
            f"Daily Digest: {len(new_assets)} new device(s) detected, "
            f"{len(resolved_findings)} vulnerability(s) resolved, "
            f"{len(new_findings)} new finding(s). "
            f"Overall OT Security Score shifted by {score_diff:+} points."
        )

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "summary": summary_text,
            "metrics": {
                "score_trend": {
                    "previous": prev_score,
                    "current": curr_score,
                    "change": score_diff
                },
                "asset_delta": {
                    "new_count": len(new_assets),
                    "removed_count": len(removed_assets),
                    "total_current": len(curr_assets)
                },
                "vulnerability_delta": {
                    "resolved_count": len(resolved_findings),
                    "new_count": len(new_findings),
                    "total_current": len(curr_finding_keys)
                }
            },
            "new_assets": new_assets,
            "removed_assets": removed_assets,
            "firmware_changes": firmware_changes,
            "new_findings": new_findings,
            "resolved_findings": resolved_findings
        }
