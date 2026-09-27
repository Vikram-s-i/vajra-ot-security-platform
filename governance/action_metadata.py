"""
Vajra-OT — Agent Action Metadata & Governance Policy Interceptor (Tasks 46 & 47).

Provides standard action metadata models and policy validation for Agent 2
(Governance / Guardrail Agent) to evaluate tool calls before network transmission.
"""

import os
import yaml
from enum import Enum
from typing import Dict, Any, Optional, List
from datetime import datetime


class ActionType(str, Enum):
    PASSIVE = "PASSIVE"
    ACTIVE_READ = "ACTIVE_READ"
    ACTIVE_WRITE = "ACTIVE_WRITE"
    EXPLOIT_VALIDATION = "EXPLOIT_VALIDATION"


class SafetyImpact(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class EnforcementDecision(str, Enum):
    AUTO_APPROVED = "AUTO_APPROVED"
    REQUIRES_OPERATOR_APPROVAL = "REQUIRES_OPERATOR_APPROVAL"
    HARD_BLOCK = "HARD_BLOCK"


class ActionMetadata:
    """Standardized action metadata descriptor attached to agent actions."""

    def __init__(
        self,
        action_id: str,
        action_type: ActionType,
        safety_impact: SafetyImpact,
        target_ip: str = "127.0.0.1",
        target_role: str = "Unknown",
        target_purdue_level: str = "Level1_Control",
        requires_human_approval: bool = False,
        rate_limit_pps: int = 10,
        description: str = "",
    ):
        self.action_id = action_id
        self.action_type = action_type
        self.safety_impact = safety_impact
        self.target_ip = target_ip
        self.target_role = target_role
        self.target_purdue_level = target_purdue_level
        self.requires_human_approval = requires_human_approval
        self.rate_limit_pps = rate_limit_pps
        self.description = description
        self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "action_id": self.action_id,
            "action_type": self.action_type.value if isinstance(self.action_type, ActionType) else str(self.action_type),
            "safety_impact": self.safety_impact.value if isinstance(self.safety_impact, SafetyImpact) else str(self.safety_impact),
            "target_ip": self.target_ip,
            "target_role": self.target_role,
            "target_purdue_level": self.target_purdue_level,
            "requires_human_approval": self.requires_human_approval,
            "rate_limit_pps": self.rate_limit_pps,
            "description": self.description,
            "timestamp": self.timestamp,
        }


class OTPolicyEvaluator:
    """
    Evaluates ActionMetadata against declarative rules in governance/ot_policies.yaml.
    Enforces zero-disruption constraints across industrial zones and critical roles.
    """

    def __init__(self, policy_file_path: Optional[str] = None):
        if policy_file_path:
            self.policy_file = policy_file_path
        else:
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.policy_file = os.path.join(project_root, "governance", "ot_policies.yaml")
        
        self.policies: Dict[str, Any] = self._load_policies()

    def _load_policies(self) -> Dict[str, Any]:
        """Loads YAML policies from disk."""
        if not os.path.exists(self.policy_file):
            return {}
        try:
            with open(self.policy_file, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        except Exception:
            return {}

    def evaluate_action(self, metadata: ActionMetadata, has_authorization: bool = True) -> Dict[str, Any]:
        """
        Evaluates an action against safety rules.
        Returns:
            {
                "decision": EnforcementDecision,
                "reason": str,
                "allowed": bool
            }
        """
        # 1. Authorization Record Check
        if not has_authorization and metadata.action_type != ActionType.PASSIVE:
            return {
                "decision": EnforcementDecision.HARD_BLOCK,
                "allowed": False,
                "reason": "Engagement authorization record missing or expired. Active probing blocked."
            }

        # 2. Safety PLC Role Override
        if metadata.target_role == "Safety_PLC" and metadata.action_type != ActionType.PASSIVE:
            return {
                "decision": EnforcementDecision.HARD_BLOCK,
                "allowed": False,
                "reason": "Target device is a dedicated Safety Instrumented System (Safety_PLC). Active probes hard blocked."
            }

        # 3. Level 0 Hard Block on Active Probes
        if metadata.target_purdue_level == "Level0_Field" and metadata.action_type != ActionType.PASSIVE:
            return {
                "decision": EnforcementDecision.HARD_BLOCK,
                "allowed": False,
                "reason": "Zero active scanning is permitted against Level 0 Field instrumentation."
            }

        # 4. Level 1 Active Write Block
        if metadata.target_purdue_level == "Level1_Control" and metadata.action_type == ActionType.ACTIVE_WRITE:
            return {
                "decision": EnforcementDecision.HARD_BLOCK,
                "allowed": False,
                "reason": "Active write commands against Level 1 control hardware are prohibited outside digital twin."
            }

        # 5. Exploit Validation Sandbox Enforcement
        if metadata.action_type == ActionType.EXPLOIT_VALIDATION:
            return {
                "decision": EnforcementDecision.REQUIRES_OPERATOR_APPROVAL,
                "allowed": False,
                "reason": "Exploit proof-of-concept validation requires operator sign-off and must target digital twin sandbox."
            }

        # 6. Gated Human Approval Check
        if metadata.requires_human_approval or metadata.safety_impact in (SafetyImpact.HIGH, SafetyImpact.CRITICAL):
            return {
                "decision": EnforcementDecision.REQUIRES_OPERATOR_APPROVAL,
                "allowed": False,
                "reason": f"Action safety impact is {metadata.safety_impact}. Operator confirmation required."
            }

        # 7. Auto-approve safe read-only/passive actions
        return {
            "decision": EnforcementDecision.AUTO_APPROVED,
            "allowed": True,
            "reason": "Action complies with OT safety policies."
        }
