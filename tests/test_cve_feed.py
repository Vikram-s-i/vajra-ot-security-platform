"""
Test suite for CISA ICS-CERT & Threat Intelligence Feed Integration (Task 26).
Run:  backend\\venv\\Scripts\\pytest.exe tests/test_cve_feed.py
"""

import sys
import os
import unittest
from unittest.mock import patch, MagicMock

# Force UTF-8 stdout so emoji print correctly on Windows terminals (cp1252 default)
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# Ensure project root is in sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from integrations.cve_feed import ThreatFeedManager, get_threat_feed
from agents.curated_cve_list import match_cves_for_asset
from agents.vulnerability_agent import VulnerabilityAssessmentAgent


def test_load_cached_feed():
    """Verify threat feed loads cached CISA advisories from disk."""
    manager = ThreatFeedManager()
    count = manager.load_cache()
    assert count > 0, "Threat feed should load at least 1 cached advisory"
    stats = manager.get_feed_statistics()
    assert stats["total_advisories"] >= count
    assert "siemens" in [v.lower() for v in stats["vendors"]] or "schneider electric" in [v.lower() for v in stats["vendors"]]


def test_asset_cve_matching_siemens():
    """Verify matching for a Siemens S7-1200 asset."""
    manager = ThreatFeedManager()
    matches = manager.match_advisories_for_asset("Siemens", "SIMATIC S7-1200", "V4.2")
    assert len(matches) > 0, "Siemens S7-1200 should match at least one CISA advisory"
    cve_ids = [m["cve_id"] for m in matches]
    assert any("CVE-" in c for c in cve_ids)


def test_asset_cve_matching_schneider():
    """Verify matching for a Schneider Modicon asset."""
    manager = ThreatFeedManager()
    matches = manager.match_advisories_for_asset("Schneider Electric", "Modicon M241", "1.6.2.0")
    assert len(matches) > 0, "Schneider Modicon should match at least one CISA advisory"


def test_deduplication_in_curated_integration():
    """Verify that match_cves_for_asset deduplicates between curated and CISA feed."""
    matches = match_cves_for_asset("OpenPLC", "OpenPLC Runtime", "v3")
    cve_ids = [m["cve_id"] for m in matches]
    # Check that CVE-2021-31664 appears exactly once
    assert cve_ids.count("CVE-2021-31664") == 1, f"Expected 1 occurrence of CVE-2021-31664, got {cve_ids.count('CVE-2021-31664')}"


def test_network_timeout_graceful_fallback():
    """Verify sync_live_feed degrades to offline cache on network failure."""
    manager = ThreatFeedManager()
    with patch("urllib.request.urlopen", side_effect=TimeoutError("Connection timed out")):
        result = manager.sync_live_feed(timeout_sec=0.1)
        assert result["status"] == "fallback_to_cache"
        assert result["source"] == "offline_cache"
        assert result["total_advisories"] > 0


def test_vulnerability_agent_cve_enrichment():
    """Verify VulnerabilityAssessmentAgent uses the threat feed."""
    agent = VulnerabilityAssessmentAgent()
    mock_asset = {
        "id": "asset-test-rockwell",
        "ip": "192.168.1.150",
        "vendor": "Rockwell Automation",
        "model": "ControlLogix",
        "firmware_version": "v32.011",
        "protocols": ["EtherNet/IP", "HTTP"],
        "criticality": "Critical"
    }
    findings = agent.assess_vulnerabilities([mock_asset])
    cve_findings = [f for f in findings if f.get("finding_type") == "cve_match"]
    assert len(cve_findings) > 0, "Should generate CVE match finding for vulnerable Rockwell ControlLogix asset"
    assert any("CVE-2023-3595" in f["title"] or "Rockwell" in f["title"] for f in cve_findings)


if __name__ == "__main__":
    print("Running CVE Threat Feed Unit Tests...")
    test_load_cached_feed()
    print("✅ test_load_cached_feed: PASS")
    test_asset_cve_matching_siemens()
    print("✅ test_asset_cve_matching_siemens: PASS")
    test_asset_cve_matching_schneider()
    print("✅ test_asset_cve_matching_schneider: PASS")
    test_deduplication_in_curated_integration()
    print("✅ test_deduplication_in_curated_integration: PASS")
    test_network_timeout_graceful_fallback()
    print("✅ test_network_timeout_graceful_fallback: PASS")
    test_vulnerability_agent_cve_enrichment()
    print("✅ test_vulnerability_agent_cve_enrichment: PASS")
    print("\n🎉 ALL CISA THREAT FEED TESTS PASSED!")
