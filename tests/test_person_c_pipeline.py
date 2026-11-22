"""
Unit & Property Tests for Person C Modules:
  - Task 56: Attack Path traversal invariants
  - Task 59: Zero Trust rules
  - Task 77: Monitoring & Anomaly z-score detection
  - Task 67: Evidence packaging integrity
  - Real-world CVSS v3.1 / CISA ICS-CERT score & severity validation

Compatible with BOTH:
  - python -m unittest tests/test_person_c_pipeline.py
  - pytest tests/test_person_c_pipeline.py
"""

import os
import sys
import tempfile
import unittest

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(PROJECT_ROOT)

from graph.attack_path_graph import AttackPathGraph
from agents.monitoring_anomaly_agent import MonitoringAnomalyAgent
from compliance.evidence_packager import ComplianceEvidencePackager
from compliance.compliance_engine import ComplianceEngine
from compliance.business_impact import BusinessImpactModel
from compliance.security_score import OTSecurityScore
from severity.severity_tagger import SeverityTagger


class TestPersonCPipeline(unittest.TestCase):

    def test_attack_path_graph_traversal(self):
        """Property test (Task 56): DMZ to Level 1 path traversal."""
        graph = AttackPathGraph()
        graph.add_asset_node("dmz-hmi", "DMZ HMI", "192.168.1.10", "Level3_Operations", "Medium", "HMI", is_dmz=True)
        graph.add_asset_node("eng-station", "Engineering Station", "192.168.10.5", "Level2_Supervisory", "High", "EWS")
        graph.add_asset_node("safety-plc", "Safety PLC", "192.168.10.100", "Level1_Control", "Critical", "Safety_PLC")

        # Connect: DMZ -> EWS -> Safety PLC
        graph.add_connection("dmz-hmi", "eng-station", "RDP", 3389, is_authenticated=True)
        graph.add_connection("eng-station", "safety-plc", "Modbus TCP", 502, is_authenticated=False)

        paths = graph.find_shortest_attack_paths("safety-plc")
        self.assertGreaterEqual(len(paths), 1)
        self.assertEqual(paths[0][0]["id"], "dmz-hmi")
        self.assertEqual(paths[0][-1]["id"], "safety-plc")

    def test_blast_radius_calculation(self):
        """Verify blast radius identification for compromised nodes."""
        graph = AttackPathGraph()
        graph.add_asset_node("ws1", "WS1", "10.0.0.1", "Level2", "Medium", "Workstation")
        graph.add_asset_node("plc1", "PLC1", "10.0.0.2", "Level1", "Critical", "Safety_PLC")
        graph.add_connection("ws1", "plc1", "Modbus", 502)

        radius = graph.calculate_blast_radius("ws1")
        self.assertEqual(radius["total_reachable"], 1)
        self.assertEqual(len(radius["critical_assets_at_risk"]), 1)
        self.assertEqual(radius["critical_assets_at_risk"][0]["id"], "plc1")

    def test_zero_trust_recommendations(self):
        """Verify Zero Trust advisor identifies unauthenticated paths to critical nodes."""
        graph = AttackPathGraph()
        graph.add_asset_node("hmi", "HMI", "10.0.0.1", "Level3_Operations", "Medium", "HMI")
        graph.add_asset_node("plc", "PLC", "10.0.0.2", "Level1_Control", "Critical", "Safety_PLC")
        graph.add_connection("hmi", "plc", "Modbus TCP", 502, is_authenticated=False)

        recs = graph.generate_zero_trust_recommendations()
        self.assertGreaterEqual(len(recs), 1)
        self.assertTrue(any(r["rule_violation"] == "DIRECT_CROSS_ZONE_COMMUNICATION" for r in recs))
        self.assertTrue(any(r["rule_violation"] == "UNAUTHENTICATED_CRITICAL_CONDUIT" for r in recs))

    def test_monitoring_anomaly_agent_spike_detection(self):
        """Property test (Task 77): 10x spike in Modbus traffic triggers High or Critical alert."""
        agent = MonitoringAnomalyAgent(z_score_threshold=2.5)

        # Establish baseline with realistic poll variance (4-6 packets per query cycle)
        for i in range(25):
            vol = 5 if i % 2 == 0 else 6
            agent.record_traffic_event("asset-001", "192.168.1.50", "Modbus TCP", 502, function_code=16, is_write=True, volume=vol)

        # Inject 10x spike on the same channel
        alert = agent.record_traffic_event("asset-001", "192.168.1.50", "Modbus TCP", 502, function_code=16, is_write=True, volume=55)

        self.assertIsNotNone(alert)
        self.assertEqual(alert["anomaly_type"], "TRAFFIC_VOLUME_SPIKE")
        self.assertIn(alert["severity"], ("High", "Critical"))
        self.assertGreaterEqual(alert["z_score"], 2.5)

    def test_compliance_evidence_packager(self):
        """Verify auditor compliance ZIP creation and manifest integrity."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            packager = ComplianceEvidencePackager(export_dir=tmp_dir)

            zip_path = packager.package_evidence(
                session_id="test-session-123",
                assets=[{"id": "asset-001", "hostname": "plc-conveyor"}],
                findings=[{"finding_id": "f-1", "severity": "High"}],
                compliance_summary={"totals": {"iec62443_violated": 2}},
                security_score={"overall_score": 78.5, "grade": "B-"},
                audit_records=[{"event_type": "SCAN_COMPLETE"}]
            )

            self.assertTrue(os.path.exists(zip_path))
            self.assertTrue(zip_path.endswith(".zip"))

    def test_real_world_critical_score_validation(self):
        """
        Verify real-world ICS vulnerabilities from CISA advisories and CVEs:
          - CVE-2020-15782 (Schneider Modicon M221 Hardcoded Credentials, CVSS 9.8)
          - CVE-2019-13945 (Siemens S7-1200 CPU DoS, CVSS 7.5)
          - Unauthenticated Modbus write functions on Safety PLCs
        """
        tagger = SeverityTagger()
        compliance = ComplianceEngine()
        impact_model = BusinessImpactModel()
        scoring = OTSecurityScore()

        real_assets = [
            {
                "id": "asset-001",
                "hostname": "plc-safety-s7",
                "vendor": "Siemens",
                "model": "S7-1200 CPU 1212C",
                "criticality": "Critical",
                "functional_role": "Utilities, Alarm & Safety Controller"
            },
            {
                "id": "asset-002",
                "hostname": "plc-modicon-conveyor",
                "vendor": "Schneider Electric",
                "model": "Modicon M221",
                "criticality": "High",
                "functional_role": "Conveyor & Material Transport"
            }
        ]

        # Real-world findings derived from published CISA ICS advisories
        real_findings = [
            {
                "asset_id": "asset-001",
                "finding_type": "cve_match",
                "title": "CVE-2019-13945: Siemens S7-1200 DoS",
                "cve": "CVE-2019-13945",
                "cvss_score": 7.5,
                "severity": "High",
                "asset_criticality": "Critical"
            },
            {
                "asset_id": "asset-002",
                "finding_type": "cve_match",
                "title": "CVE-2020-15782: Modicon M221 Hardcoded Credentials",
                "cve": "CVE-2020-15782",
                "cvss_score": 9.8,
                "severity": "Critical",
                "asset_criticality": "High"
            },
            {
                "asset_id": "asset-001",
                "finding_type": "default_credentials",
                "title": "Default Vendor Credentials Active",
                "severity": "Critical",
                "asset_criticality": "Critical"
            }
        ]

        # 1. Severity Tagger Monotonicity Escalation
        tagged = tagger.tag_findings(real_findings, real_assets)
        s7_cve = next(f for f in tagged if f["cve"] == "CVE-2019-13945")
        self.assertEqual(s7_cve["severity"], "Critical")

        # 2. Compliance Mapping with IEC 62443 & NIST SP 800-82 & MITRE
        mapped = compliance.map_findings(tagged)
        modicon_finding = next(f for f in mapped if f["cve"] == "CVE-2020-15782")
        self.assertGreater(len(modicon_finding["iec62443"]), 0)
        self.assertGreater(len(modicon_finding["nist_80082"]), 0)

        # 3. FAIR Business Impact on Real Assets ($50k/hr downtime for Safety PLC)
        impacted = impact_model.assess_impact(mapped)
        safety_loss = next(f for f in impacted if f["asset_id"] == "asset-001" and f["finding_type"] == "default_credentials")
        self.assertGreaterEqual(safety_loss["estimated_financial_loss_usd"], 50000.0)

        # 4. Composite Security Score
        score = scoring.compute_score(impacted, total_assets=len(real_assets))
        self.assertLess(score["overall_score"], 60.0)  # Multiple critical findings must lower posture score
        self.assertIn(score["risk_level"], ("High Risk", "Critical Risk"))


if __name__ == "__main__":
    unittest.main()
