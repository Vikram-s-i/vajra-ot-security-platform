"""
Vajra-OT — Live Backend Integration Test.

Validates genuine integration between the live 5-asset Docker testbed
(PLC-01 through PLC-05) and the Vajra-OT FastAPI backend + Planner orchestration.
"""

import os
import sys
import pytest
import asyncio
from fastapi.testclient import TestClient

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.main import app
from orchestration.planner import Planner
from testbed.live_adapter import LiveTestbedAdapter
from agents.testbed_detector import TestbedDetector


client = TestClient(app)


def test_fastapi_health_endpoint():
    """Verify backend liveness probe."""
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data


def test_fastapi_ready_endpoint_reports_live_testbed():
    """
    Verify readiness probe dynamically detects real testbed.
    Must report 'live' when containers are running, not hardcoded 'mocked'.
    """
    res = client.get("/ready")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ready"
    assert data["services"]["agents"] == "loaded"
    assert data["services"]["testbed"] == "live"
    assert data["services"]["open_services"] >= 10


def test_live_adapter_5_distinct_assets():
    """
    Verify LiveTestbedAdapter probes all 5 assets as discrete entities
    with non-overlapping ports and explicitly marked synthetic MACs.
    """
    adapter = LiveTestbedAdapter()
    assets = adapter.get_discovered_assets(active_probe=True)

    assert len(assets) == 5
    tag_ids = [a["tag_id"] for a in assets]
    assert tag_ids == ["PLC-01", "PLC-02", "PLC-03", "PLC-04", "PLC-05"]

    for a in assets:
        assert a["ip"] == "127.0.0.1"
        assert a.get("is_synthetic_mac") is True
        assert a.get("mac_type") == "synthetic_lab"
        assert a["status"] == "active"

    # PLC-01: OpenPLC Conveyor Controller
    p1 = next(a for a in assets if a["tag_id"] == "PLC-01")
    assert 502 in p1["ports"]
    assert 8443 in p1["ports"]
    assert 4840 in p1["ports"]
    assert p1["vendor"] == "OpenPLC Project"
    assert p1["firmware_version"] == "v4.2.4"
    assert p1["endpoint_results"]["modbus_tcp_502"]["status"] == "ONLINE"

    # PLC-04: Safety Controller Simulation Notice
    p4 = next(a for a in assets if a["tag_id"] == "PLC-04")
    assert p4["is_simulation_only"] is True
    assert "NOT A CERTIFIED SAFETY SYSTEM" in p4["simulation_notice"]
    assert p4["endpoint_results"]["modbus_tcp_5024"]["status"] == "ONLINE"
    # Live safety fault state verified in coils: Alarm and Fault_Lamp are active
    coils_p4 = p4["endpoint_results"]["modbus_tcp_5024"]["coils"]
    assert coils_p4[2] is True  # Alarm
    assert coils_p4[4] is True  # Fault_Lamp

    # PLC-05: Conpot Deception Framework
    p5 = next(a for a in assets if a["tag_id"] == "PLC-05")
    assert p5["is_honeypot"] is True
    assert 5025 in p5["ports"]
    assert 10205 in p5["ports"]
    assert 8085 in p5["ports"]
    # Verify Conpot Exception Code 2 is classified as active, not connection drop
    modbus_p5 = p5["endpoint_results"]["modbus_tcp_5025"]
    assert modbus_p5["status"] == "ONLINE"
    assert modbus_p5["exception_code"] == 2
    # Verify S7Comm COTP connection confirmation
    s7_p5 = p5["endpoint_results"]["s7comm_10205"]
    assert s7_p5["status"] == "ONLINE"
    assert s7_p5["verified"] is True


@pytest.mark.asyncio
async def test_planner_orchestration_workflow_with_live_testbed():
    """
    Verify complete 4-phase Planner workflow executing against live containers:
    1. Discovery (device_cards)
    2. Asset Intelligence (device_functionality_cards)
    3. Vulnerability Assessment (vulnerability_cards)
    4. Remediation Planning (recommendation_cards)
    """
    planner = Planner()
    assert planner.testbed_available is True

    # --- Phase 1: Authorized Discovery ---
    discovery_events = []
    async for event in planner._run_discovery(authorized=True):
        discovery_events.append(event)

    card_event = next((e for e in discovery_events if e["type"] == "device_cards"), None)
    assert card_event is not None
    devices = card_event["devices"]
    assert len(devices) == 5
    assert len(planner.session_data["discovered_assets"]) == 5

    # --- Phase 2: Asset Identification & Process Intelligence ---
    intel_events = []
    async for event in planner._run_identification_pipeline():
        intel_events.append(event)

    intel_card = next((e for e in intel_events if e["type"] == "device_functionality_cards"), None)
    assert intel_card is not None
    enriched = intel_card["devices"]
    assert len(enriched) == 5

    # --- Phase 3: Vulnerability Assessment & Prioritization ---
    vuln_events = []
    async for event in planner._run_vulnerability_pipeline():
        vuln_events.append(event)

    vuln_card = next((e for e in vuln_events if e["type"] == "vulnerability_cards"), None)
    assert vuln_card is not None
    findings = vuln_card["findings"]
    assert len(findings) > 0
    # Every finding must be linked to a valid asset
    asset_ids = {a["id"] for a in enriched}
    for f in findings:
        assert f["asset_id"] in asset_ids
        assert f["severity"] in ["Critical", "High", "Medium", "Low"]

    # --- Phase 4: Remediation Recommendations ---
    remediation_events = []
    async for event in planner._run_recommendation_pipeline():
        remediation_events.append(event)

    remediation_card = next((e for e in remediation_events if e["type"] == "recommendation_cards"), None)
    assert remediation_card is not None
    recs = remediation_card["recommendations"]
    assert len(recs) > 0
    for r in recs:
        assert "action" in r
        assert "steps" in r
