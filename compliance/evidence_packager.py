"""
Vajra-OT — Compliance Evidence Packager (Task 67)

Bundles vulnerability findings, asset inventories, security score dossiers,
and governance audit logs into an auditor-ready, timestamped ZIP compliance archive.
"""

import os
import json
import zipfile
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class ComplianceEvidencePackager:
    """
    Assembles assessment outputs and audit records into structured auditor packages.
    """

    def __init__(self, export_dir: str = "exports"):
        self.export_dir = export_dir
        os.makedirs(self.export_dir, exist_ok=True)

    def package_evidence(
        self,
        session_id: str,
        assets: List[Dict[str, Any]],
        findings: List[Dict[str, Any]],
        compliance_summary: Dict[str, Any],
        security_score: Dict[str, Any],
        audit_records: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """
        Creates a structured compliance ZIP archive.

        Returns:
            Absolute path to the created ZIP file.
        """
        timestamp_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%SZ")
        archive_name = f"vajra_ot_compliance_package_{session_id}_{timestamp_str}.zip"
        archive_path = os.path.join(self.export_dir, archive_name)

        manifest = {
            "session_id": session_id,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "platform": "Vajra-OT ICS/SCADA Security Assessment",
            "frameworks_evaluated": ["IEC 62443", "NIST SP 800-82", "MITRE ATT&CK for ICS"],
            "totals": {
                "asset_count": len(assets),
                "findings_count": len(findings),
                "posture_score": security_score.get("overall_score", "N/A"),
                "posture_grade": security_score.get("grade", "N/A")
            },
            "files": [
                "manifest.json",
                "inventory/assets.json",
                "findings/vulnerabilities.json",
                "compliance/gap_analysis.json",
                "executive/security_posture.json",
                "governance/audit_trail.json"
            ]
        }

        with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            zipf.writestr("manifest.json", json.dumps(manifest, indent=2))
            zipf.writestr("inventory/assets.json", json.dumps(assets, indent=2))
            zipf.writestr("findings/vulnerabilities.json", json.dumps(findings, indent=2))
            zipf.writestr("compliance/gap_analysis.json", json.dumps(compliance_summary, indent=2))
            zipf.writestr("executive/security_posture.json", json.dumps(security_score, indent=2))
            zipf.writestr("governance/audit_trail.json", json.dumps(audit_records or [], indent=2))

        logger.info("Compliance evidence packaged successfully: %s", archive_path)
        return os.path.abspath(archive_path)
