"""
Test suite for OT Approval Policies and Action Metadata (Tasks 46 & 47).
Run:  backend\\venv\\Scripts\\pytest.exe tests/test_governance_policies.py
"""

import sys
import os

# Force UTF-8 stdout so emoji print correctly on Windows terminals
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from governance.action_metadata import (
    ActionMetadata,
    ActionType,
    SafetyImpact,
    EnforcementDecision,
    OTPolicyEvaluator
)
from agents.discovery_agent import DiscoveryAgent
from agents.vulnerability_agent import VulnerabilityAssessmentAgent


def test_action_metadata_serialization():
    """Verify ActionMetadata serializes to expected schema dictionary."""
    meta = ActionMetadata(
        action_id="probe_modbus_test",
        action_type=ActionType.ACTIVE_READ,
        safety_impact=SafetyImpact.MEDIUM,
        target_ip="192.168.1.10",
        target_role="Conveyor_PLC",
        target_purdue_level="Level1_Control",
        requires_human_approval=True,
        rate_limit_pps=5,
        description="Test Modbus Read"
    )
    d = meta.to_dict()
    assert d["action_id"] == "probe_modbus_test"
    assert d["action_type"] == "ACTIVE_READ"
    assert d["safety_impact"] == "MEDIUM"
    assert d["target_ip"] == "192.168.1.10"
    assert d["requires_human_approval"] is True


def test_level0_hard_block():
    """Verify Level 0 field instrumentation blocks all active probing."""
    evaluator = OTPolicyEvaluator()
    meta = ActionMetadata(
        action_id="test_l0_probe",
        action_type=ActionType.ACTIVE_READ,
        safety_impact=SafetyImpact.LOW,
        target_ip="192.168.1.50",
        target_role="Field_Sensor",
        target_purdue_level="Level0_Field"
    )
    result = evaluator.evaluate_action(meta)
    assert result["decision"] == EnforcementDecision.HARD_BLOCK
    assert result["allowed"] is False
    assert "Level 0" in result["reason"]


def test_safety_plc_hard_block():
    """Verify active scans against Safety_PLC are always hard blocked."""
    evaluator = OTPolicyEvaluator()
    meta = ActionMetadata(
        action_id="test_safety_plc_sweep",
        action_type=ActionType.ACTIVE_READ,
        safety_impact=SafetyImpact.HIGH,
        target_ip="192.168.1.5",
        target_role="Safety_PLC",
        target_purdue_level="Level1_Control"
    )
    result = evaluator.evaluate_action(meta)
    assert result["decision"] == EnforcementDecision.HARD_BLOCK
    assert result["allowed"] is False
    assert "Safety_PLC" in result["reason"] or "Safety Instrumented System" in result["reason"]


def test_level1_write_hard_block():
    """Verify active write commands against Level 1 control hardware are hard blocked outside twin."""
    evaluator = OTPolicyEvaluator()
    meta = ActionMetadata(
        action_id="test_modbus_write",
        action_type=ActionType.ACTIVE_WRITE,
        safety_impact=SafetyImpact.HIGH,
        target_ip="192.168.1.20",
        target_role="Conveyor_PLC",
        target_purdue_level="Level1_Control"
    )
    result = evaluator.evaluate_action(meta)
    assert result["decision"] == EnforcementDecision.HARD_BLOCK
    assert result["allowed"] is False


def test_safe_passive_action_auto_approval():
    """Verify passive listening is automatically approved across all levels."""
    evaluator = OTPolicyEvaluator()
    meta = ActionMetadata(
        action_id="passive_listen",
        action_type=ActionType.PASSIVE,
        safety_impact=SafetyImpact.LOW,
        target_ip="192.168.1.1",
        target_role="Safety_PLC",
        target_purdue_level="Level1_Control"
    )
    result = evaluator.evaluate_action(meta)
    assert result["decision"] == EnforcementDecision.AUTO_APPROVED
    assert result["allowed"] is True


def test_agent_integration_metadata():
    """Verify DiscoveryAgent and VulnerabilityAgent expose ActionMetadata."""
    disc = DiscoveryAgent()
    meta_disc = disc.get_action_metadata("active_discovery", target_ip="192.168.1.10", purdue_level="Level1_Control")
    assert meta_disc is not None
    assert meta_disc.action_type == ActionType.ACTIVE_READ

    vuln = VulnerabilityAssessmentAgent()
    meta_vuln = vuln.get_action_metadata("missing_authentication", asset={"ip": "192.168.1.20", "role": "Conveyor_PLC", "purdue_level": "Level1_Control"})
    assert meta_vuln is not None
    assert meta_vuln.action_type == ActionType.ACTIVE_WRITE


if __name__ == "__main__":
    print("Running OT Policies & Action Metadata Unit Tests...")
    test_action_metadata_serialization()
    print("✅ test_action_metadata_serialization: PASS")
    test_level0_hard_block()
    print("✅ test_level0_hard_block: PASS")
    test_safety_plc_hard_block()
    print("✅ test_safety_plc_hard_block: PASS")
    test_level1_write_hard_block()
    print("✅ test_level1_write_hard_block: PASS")
    test_safe_passive_action_auto_approval()
    print("✅ test_safe_passive_action_auto_approval: PASS")
    test_agent_integration_metadata()
    print("✅ test_agent_integration_metadata: PASS")
    print("\n🎉 ALL OT GOVERNANCE POLICY TESTS PASSED!")
