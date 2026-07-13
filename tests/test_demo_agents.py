"""
Test suite for Demo MVP agents — Phases 2-4.
Run:  python tests/test_demo_agents.py
"""

import sys
import os
from unittest.mock import patch, MagicMock

# Force UTF-8 stdout so emoji print correctly on Windows terminals (cp1252 default)
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.mocked_data import MOCKED_DISCOVERED_ASSETS, PLANTED_VULNERABILITIES
from agents.asset_identification_agent import AssetIdentificationAgent
from agents.protocol_detection_agent import ProtocolDetectionAgent
from agents.process_intelligence_agent import ProcessIntelligenceAgent, ProcessRole, CriticalityLevel
from agents.vulnerability_agent import VulnerabilityAssessmentAgent
from severity.severity_tagger import SeverityTagger, PrioritizationEngine
from agents.recommendation_agent import RecommendationAgent


def test_asset_identification():
    """Test Asset Identification Agent."""
    print("\n=== Testing Asset Identification Agent ===")
    
    agent = AssetIdentificationAgent()
    identified = agent.identify_assets(MOCKED_DISCOVERED_ASSETS)
    
    assert len(identified) == 5, f"Expected 5 assets, got {len(identified)}"
    
    # Check first asset
    asset = identified[0]
    assert "vendor" in asset, "Missing vendor field"
    assert "model" in asset, "Missing model field"
    assert "firmware_version" in asset, "Missing firmware_version field"
    
    # Property test: Deduplication
    duplicates = MOCKED_DISCOVERED_ASSETS + MOCKED_DISCOVERED_ASSETS
    deduplicated = agent.deduplicate_by_mac(duplicates)
    assert len(deduplicated) == 5, f"Deduplication failed: expected 5, got {len(deduplicated)}"
    
    print("✅ Asset Identification Agent: PASS")
    return identified


def test_protocol_detection(identified_assets):
    """Test Protocol Detection Agent."""
    print("\n=== Testing Protocol Detection Agent ===")
    
    agent = ProtocolDetectionAgent()
    protocol_enriched = agent.detect_protocols(identified_assets)
    
    assert len(protocol_enriched) == 5, f"Expected 5 assets, got {len(protocol_enriched)}"
    
    # Check protocols were detected
    asset = protocol_enriched[0]
    assert "protocols" in asset, "Missing protocols field"
    assert len(asset["protocols"]) > 0, "No protocols detected"
    
    print("✅ Protocol Detection Agent: PASS")
    return protocol_enriched


def test_process_intelligence(protocol_enriched_assets):
    """Test Process Intelligence Agent (Lite)."""
    print("\n=== Testing Process Intelligence Agent ===")
    
    agent = ProcessIntelligenceAgent()
    process_enriched = agent.analyze_assets(protocol_enriched_assets)
    
    assert len(process_enriched) == 5, f"Expected 5 assets, got {len(process_enriched)}"
    
    # Property test: Completeness invariant
    for asset in process_enriched:
        assert "functional_role" in asset, f"Missing functional_role for {asset.get('id')}"
        assert "criticality" in asset, f"Missing criticality for {asset.get('id')}"
        assert asset["functional_role"] is not None, f"Null functional_role for {asset.get('id')}"
        assert asset["criticality"] is not None, f"Null criticality for {asset.get('id')}"
    
    # Check Safety PLC is always Critical
    safety_plc = next((a for a in process_enriched if "safety" in a.get("hostname", "").lower()), None)
    if safety_plc:
        assert safety_plc["criticality"] == CriticalityLevel.CRITICAL.value, \
            f"Safety PLC should be Critical, got {safety_plc['criticality']}"
    
    print("✅ Process Intelligence Agent: PASS")
    return process_enriched


def test_vulnerability_assessment(process_enriched_assets):
    """Test Vulnerability Assessment Agent."""
    print("\n=== Testing Vulnerability Assessment Agent ===")
    
    agent = VulnerabilityAssessmentAgent()
    findings = agent.assess_vulnerabilities(process_enriched_assets)
    
    assert len(findings) >= 3, f"Expected at least 3 findings, got {len(findings)}"
    
    # Verify all planted vulnerabilities were detected
    planted_types = {f["finding_type"] for f in PLANTED_VULNERABILITIES}
    found_types = {f["finding_type"] for f in findings}
    
    missing = planted_types - found_types
    assert not missing, f"Planted vulnerabilities not detected: {missing}"
    
    # Check finding structure
    finding = findings[0]
    assert "asset_id" in finding, "Missing asset_id"
    assert "severity" in finding, "Missing severity"
    assert "title" in finding, "Missing title"
    assert "description" in finding, "Missing description"
    
    print("✅ Vulnerability Assessment Agent: PASS")
    return findings


def test_severity_tagging(findings, process_enriched_assets):
    """Test Severity Tagger."""
    print("\n=== Testing Severity Tagger ===")
    
    tagger = SeverityTagger()
    tagged_findings = tagger.tag_findings(findings, process_enriched_assets)
    
    assert len(tagged_findings) == len(findings), "Finding count mismatch"
    
    # Check all findings have severity tags
    for finding in tagged_findings:
        assert "severity" in finding, "Missing severity"
        assert finding["severity"] in ["Critical", "High", "Medium", "Low"], \
            f"Invalid severity: {finding['severity']}"
    
    # Property test: Monotonicity
    # Higher asset criticality should not reduce severity
    critical_assets = [a for a in process_enriched_assets if a["criticality"] == "Critical"]
    if critical_assets:
        critical_asset_ids = {a["id"] for a in critical_assets}
        critical_findings = [f for f in tagged_findings if f["asset_id"] in critical_asset_ids]
        
        # Critical asset findings should have high severity
        for finding in critical_findings:
            severity_index = ["Low", "Medium", "High", "Critical"].index(finding["severity"])
            assert severity_index >= 1, \
                f"Critical asset finding has low severity: {finding['severity']}"
    
    print("✅ Severity Tagger: PASS")
    return tagged_findings


def test_prioritization(tagged_findings):
    """Test Prioritization Engine."""
    print("\n=== Testing Prioritization Engine ===")
    
    engine = PrioritizationEngine()
    prioritized = engine.prioritize_findings(tagged_findings)
    
    assert len(prioritized) == len(tagged_findings), "Finding count mismatch"
    
    # Check prioritization fields
    for finding in prioritized:
        assert "priority_score" in finding, "Missing priority_score"
        assert "priority_rank" in finding, "Missing priority_rank"
        assert "estimated_fix_hours" in finding, "Missing estimated_fix_hours"
    
    # Check ranking order
    for i, finding in enumerate(prioritized, 1):
        assert finding["priority_rank"] == i, f"Priority rank mismatch at position {i}"
    
    # Check priority scores are in descending order
    scores = [f["priority_score"] for f in prioritized]
    assert scores == sorted(scores, reverse=True), "Priority scores not in descending order"
    
    print("✅ Prioritization Engine: PASS")
    return prioritized


def test_recommendation_agent(prioritized_findings, process_enriched_assets):
    """Test Recommendation Agent."""
    print("\n=== Testing Recommendation Agent ===")
    
    agent = RecommendationAgent()
    
    # Build assets map
    assets_map = {asset["id"]: asset for asset in process_enriched_assets}
    
    recommendations = agent.generate_recommendations(prioritized_findings, assets_map)
    
    assert len(recommendations) == len(prioritized_findings), "Recommendation count mismatch"
    
    # Check recommendation structure
    rec = recommendations[0]
    required_fields = [
        "priority_rank", "severity", "title", "asset_id", "asset_name",
        "asset_role", "asset_criticality", "action", "description",
        "urgency", "steps", "tools_needed", "estimated_hours",
        "downtime_required", "safety_considerations"
    ]
    
    for field in required_fields:
        assert field in rec, f"Missing field: {field}"
    
    # Check executive summary
    summary = agent.format_executive_summary(recommendations, len(process_enriched_assets))
    assert "Executive Summary" in summary, "Missing executive summary"
    assert "Top 3 Priorities" in summary, "Missing priorities in summary"
    
    print("✅ Recommendation Agent: PASS")
    return recommendations


def test_real_testbed_mode():
    """Test agents in real testbed mode using mocks to simulate network protocols."""
    print("\n=== Testing Real Testbed Mode (Active Probes) ===")
    
    mock_socket = MagicMock()
    
    def connect_ex_mock(addr):
        ip, port = addr
        if port in [5020, 1020, 8080]:
            return 0
        return 1
        
    mock_socket.connect_ex.side_effect = connect_ex_mock
    
    # Mock Modbus MEI response structure or HTTP banner responses
    def recv_mock(num_bytes):
        # Return a simulated HTTP OpenPLC response if scanned or Modbus bytes
        return b"HTTP/1.1 200 OK\r\nServer: Conpot\r\n\r\nconpot"
        
    mock_socket.recv.side_effect = recv_mock
    
    with patch('socket.socket', return_value=mock_socket):
        # 1. Test active discovery
        from agents.discovery_agent import DiscoveryAgent
        discovery = DiscoveryAgent(target_subnet="127.0.0.1")
        discovered = discovery.run_discovery(authorized=True)
        assert len(discovered) > 0, "Should discover hosts"
        assert "id" in discovered[0], "Missing ID in discovered hosts"
        
        # 2. Test live asset identification
        from agents.asset_identification_agent import AssetIdentificationAgent
        id_agent = AssetIdentificationAgent()
        identified = id_agent.identify_assets(discovered, use_real_testbed=True)
        assert identified[0]["vendor"] == "Siemens", f"Expected Siemens, got {identified[0]['vendor']}"
        assert identified[0]["_data_source"] == "real_testbed"
        
        # 3. Test protocol detection
        from agents.protocol_detection_agent import ProtocolDetectionAgent
        proto_agent = ProtocolDetectionAgent()
        protocol_enriched = proto_agent.detect_protocols(identified, use_real_testbed=True)
        assert "protocols" in protocol_enriched[0]
        assert protocol_enriched[0]["_data_source"] == "real_testbed"
        
        # 4. Test vulnerability assessment
        from agents.vulnerability_agent import VulnerabilityAssessmentAgent
        vuln_agent = VulnerabilityAssessmentAgent()
        
        # Mock HTTP responses for default credentials
        mock_resp = MagicMock()
        mock_resp.read.return_value = b"Dashboard"
        mock_resp.geturl.return_value = "http://127.0.0.1:8080/login"
        
        with patch('urllib.request.urlopen', return_value=mock_resp):
            findings = vuln_agent.assess_vulnerabilities(protocol_enriched, use_real_testbed=True)
            assert len(findings) > 0, "Should find live vulnerabilities"
            
    print("✅ Real Testbed Mode: PASS")


def run_all_tests():
    """Run all agent tests in pipeline order."""
    print("=" * 60)
    print("VAJRA-OT DEMO MVP - AGENT TEST SUITE")
    print("=" * 60)
    
    try:
        # Phase 2: Identification & Protocol Layer
        identified = test_asset_identification()
        protocol_enriched = test_protocol_detection(identified)
        process_enriched = test_process_intelligence(protocol_enriched)
        
        # Phase 3: Vulnerability Assessment
        findings = test_vulnerability_assessment(process_enriched)
        tagged_findings = test_severity_tagging(findings, process_enriched)
        prioritized = test_prioritization(tagged_findings)
        
        # Phase 4: Recommendations
        recommendations = test_recommendation_agent(prioritized, process_enriched)
        
        # Test active real testbed flow code paths
        test_real_testbed_mode()
        
        print("\n" + "=" * 60)
        print("✅ ALL TESTS PASSED")
        print("=" * 60)
        print(f"\n📊 Test Summary:")
        print(f"  - {len(identified)} assets identified")
        print(f"  - {len(protocol_enriched)} protocols detected")
        print(f"  - {len(process_enriched)} devices enriched with process intelligence")
        print(f"  - {len(findings)} vulnerabilities found")
        print(f"  - {len(prioritized)} findings prioritized")
        print(f"  - {len(recommendations)} recommendations generated")
        print("\n🎉 Demo MVP Agents Ready!")
        
        return True
        
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False
    except Exception as e:
        print(f"\n❌ UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
