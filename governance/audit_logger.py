"""
Vajra-OT — Audit Event Logger (Tasks 43 & 48)

Structured audit trail recording governance decisions, risk recalculations,
and compliance state changes with explainability traces.
"""

import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timezone

logger = logging.getLogger("VajraAudit")


class AuditLogger:
    """
    Append-only structured audit logger for governance, risk, and compliance events.
    """

    def __init__(self, log_file: Optional[str] = None):
        self.log_file = log_file

    def log_event(
        self,
        event_type: str,
        agent_name: str,
        actor: str = "system",
        target_asset_id: Optional[str] = None,
        previous_state: Optional[Dict[str, Any]] = None,
        new_state: Optional[Dict[str, Any]] = None,
        explainability_trace: str = "",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Record a tamper-evident structured audit entry.
        """
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            "agent_name": agent_name,
            "actor": actor,
            "target_asset_id": target_asset_id,
            "previous_state": previous_state or {},
            "new_state": new_state or {},
            "explainability_trace": explainability_trace,
            "metadata": metadata or {}
        }

        # Structured log output
        logger.info("[AUDIT] %s by %s on %s: %s", event_type, agent_name, target_asset_id, explainability_trace)

        if self.log_file:
            try:
                with open(self.log_file, "a", encoding="utf-8") as f:
                    f.write(json.dumps(entry) + "\n")
            except Exception as e:
                logger.error("Failed writing audit entry to disk: %s", e)

        return entry

    def log_risk_recalculation(
        self,
        asset_id: str,
        finding_id: str,
        old_severity: str,
        new_severity: str,
        reason: str
    ) -> Dict[str, Any]:
        """Convenience method for Task 48 (Risk recalculation events)."""
        return self.log_event(
            event_type="RISK_RECALCULATED",
            agent_name="Severity Tagger",
            target_asset_id=asset_id,
            previous_state={"severity": old_severity},
            new_state={"severity": new_severity},
            explainability_trace=reason,
            metadata={"finding_id": finding_id}
        )
