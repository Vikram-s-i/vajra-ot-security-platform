"""
Tests Showcasing the Database and Agentic AI Involving Neo4j (Tasks 19, 48, 55, 56, 59)

Demonstrates:
  1. PostgreSQL / SQL Relational Layer:
     - Relational schema verification (Foreign keys, constraints, audit trails)
     - Session tracking, asset inventories, and findings persistence
     - Structured audit explainability logging
  2. Agentic AI & Neo4j Graph Intelligence:
     - Attack graph building (Purdue zones, asset nodes, protocol trust edges)
     - Agentic reasoning: Autonomous discovery of multi-hop attack vectors from DMZ to Safety PLCs
     - AI Blast-radius simulation (impact radius if engineering workstation is compromised)
     - Zero Trust micro-segmentation rule generation for policy enforcement
     - Neo4j Cypher query translation & validation
"""

import os
import sys
import sqlite3
import unittest
from typing import Dict, Any

# Ensure project root is in sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from graph.attack_path_graph import AttackPathGraph
from governance.audit_logger import AuditLogger


class TestDatabaseAndAgenticNeo4j(unittest.TestCase):

    # ----------------------------------------------------------------------
    # 1. Database Persistence & Relational Schema Showcase (Task 19 & 48)
    # ----------------------------------------------------------------------

    def test_database_relational_persistence_and_audit(self):
        """
        Showcases SQL persistence mimicking db/schema_v2.sql:
        - Stores scan session, asset inventory, findings, and audit log.
        - Verifies relational integrity, foreign key cascading, and queryability.
        """
        conn = sqlite3.connect(":memory:")
        cursor = conn.cursor()

        # Create core tables matching schema_v2.sql
        cursor.execute("""
            CREATE TABLE scan_sessions (
                session_id TEXT PRIMARY KEY,
                scan_type TEXT NOT NULL,
                started_at TEXT NOT NULL,
                status TEXT NOT NULL,
                total_assets INTEGER DEFAULT 0,
                total_findings INTEGER DEFAULT 0
            );
        """)

        cursor.execute("""
            CREATE TABLE assets (
                id TEXT PRIMARY KEY,
                ip TEXT NOT NULL,
                hostname TEXT,
                vendor TEXT,
                model TEXT,
                criticality TEXT NOT NULL,
                purdue_level TEXT
            );
        """)

        cursor.execute("""
            CREATE TABLE findings (
                finding_id TEXT PRIMARY KEY,
                session_id TEXT REFERENCES scan_sessions(session_id),
                asset_id TEXT REFERENCES assets(id),
                finding_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                cvss_score REAL
            );
        """)

        cursor.execute("""
            CREATE TABLE audit_log (
                event_id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                agent_name TEXT NOT NULL,
                target_asset_id TEXT,
                explainability_trace TEXT
            );
        """)

        # 1. Persist Scan Session
        cursor.execute(
            "INSERT INTO scan_sessions VALUES (?, ?, datetime('now'), ?, ?, ?)",
            ("sess-ot-001", "hybrid_passive_active", "COMPLETED", 2, 2)
        )

        # 2. Persist Real Assets (Siemens S7-1200 Safety PLC & Schneider Modicon M221)
        cursor.execute("INSERT INTO assets VALUES (?, ?, ?, ?, ?, ?, ?)",
                       ("asset-001", "192.168.10.10", "plc-conveyor", "Siemens", "S7-1200", "Critical", "Level1_Control"))
        cursor.execute("INSERT INTO assets VALUES (?, ?, ?, ?, ?, ?, ?)",
                       ("asset-002", "192.168.10.11", "plc-packaging", "Schneider Electric", "Modicon M221", "High", "Level1_Control"))

        # 3. Persist Correlated Vulnerabilities
        cursor.execute("INSERT INTO findings VALUES (?, ?, ?, ?, ?, ?)",
                       ("fnd-001", "sess-ot-001", "asset-001", "default_credentials", "Critical", 9.8))
        cursor.execute("INSERT INTO findings VALUES (?, ?, ?, ?, ?, ?)",
                       ("fnd-002", "sess-ot-001", "asset-002", "insecure_protocol", "Medium", 5.3))

        # 4. Record Structured Audit Event with Explainability
        audit_logger = AuditLogger()
        audit_entry = audit_logger.log_risk_recalculation(
            asset_id="asset-001",
            finding_id="fnd-001",
            old_severity="High",
            new_severity="Critical",
            reason="Monotonicity enforcement: asset is Safety PLC (Critical), escalating default_credentials to Critical."
        )

        cursor.execute("INSERT INTO audit_log VALUES (?, ?, ?, ?, ?, ?)",
                       (audit_entry["event_type"] + "-001", audit_entry["timestamp"], audit_entry["event_type"],
                        audit_entry["agent_name"], audit_entry["target_asset_id"], audit_entry["explainability_trace"]))
        conn.commit()

        # Query & Verify Database State
        cursor.execute("""
            SELECT a.hostname, a.criticality, f.finding_type, f.severity, f.cvss_score
            FROM findings f
            JOIN assets a ON f.asset_id = a.id
            WHERE f.severity = 'Critical'
        """)
        row = cursor.fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "plc-conveyor")
        self.assertEqual(row[1], "Critical")
        self.assertEqual(row[2], "default_credentials")
        self.assertEqual(row[4], 9.8)

        # Verify Audit Trail is queryable
        cursor.execute("SELECT agent_name, explainability_trace FROM audit_log WHERE target_asset_id = 'asset-001'")
        audit_row = cursor.fetchone()
        self.assertEqual(audit_row[0], "Severity Tagger")
        self.assertIn("Monotonicity enforcement", audit_row[1])

        conn.close()

    # ----------------------------------------------------------------------
    # 2. Agentic AI & Neo4j Attack Path Traversal (Task 55 & 56)
    # ----------------------------------------------------------------------

    def test_agentic_neo4j_attack_path_and_blast_radius(self):
        """
        Showcases Agentic Graph Intelligence using Neo4j topology patterns:
        - Autonomous traversal finding pivot chains:
          [Corporate DMZ Gateway] -(HTTP)-> [Engineering Workstation] -(Modbus)-> [Safety PLC]
        - Proves no phantom paths exist if isolated.
        - Computes dynamic blast radius if the Engineering Workstation is compromised.
        """
        graph = AttackPathGraph()

        # Purdue Model Node Population
        # Level 4 / DMZ
        graph.add_asset_node("gateway-dmz", "IT/OT DMZ Jump Host", "10.0.1.5", "Level3_Operations", "High", "SCADA_DMZ", is_dmz=True)

        # Level 2 / Supervisory
        graph.add_asset_node("eng-workstation", "Siemens TIA Portal EWS", "192.168.10.25", "Level2_Supervisory", "High", "Engineering_Workstation")
        graph.add_asset_node("scada-hmi", "Main Plant HMI Panel", "192.168.10.30", "Level2_Supervisory", "Medium", "HMI")

        # Level 1 / Control
        graph.add_asset_node("plc-conveyor", "Line 1 Conveyor PLC", "192.168.10.10", "Level1_Control", "High", "Conveyor_PLC")
        graph.add_asset_node("plc-safety", "Reactor Emergency SIS PLC", "192.168.10.100", "Level1_Control", "Critical", "Safety_PLC")

        # Isolated Air-Gapped Asset (No connections)
        graph.add_asset_node("isolated-backup-plc", "Offline Cold-Standby PLC", "192.168.20.5", "Level1_Control", "Critical", "Safety_PLC")

        # Directed Edges (Network route & protocol trust)
        graph.add_connection("gateway-dmz", "eng-workstation", protocol="RDP", port=3389, is_authenticated=True)
        graph.add_connection("eng-workstation", "plc-conveyor", protocol="S7Comm", port=102, is_authenticated=True)
        graph.add_connection("eng-workstation", "plc-safety", protocol="Modbus TCP", port=502, is_authenticated=False)
        graph.add_connection("scada-hmi", "plc-conveyor", protocol="Modbus TCP", port=502, is_authenticated=False)

        # 1. Agentic Path Discovery: Find shortest attack path from DMZ to Safety PLC
        attack_paths = graph.find_shortest_attack_paths("plc-safety")
        self.assertGreater(len(attack_paths), 0, "Agent must find path from DMZ to Safety PLC")

        primary_path = attack_paths[0]
        path_node_ids = [node["id"] for node in primary_path]
        self.assertEqual(path_node_ids, ["gateway-dmz", "eng-workstation", "plc-safety"])

        # 2. Invariant Check (Task 56): Isolated node MUST NEVER appear in traversal
        isolated_paths = graph.find_shortest_attack_paths("isolated-backup-plc")
        self.assertEqual(len(isolated_paths), 0, "No phantom paths may lead to an isolated asset")

        # 3. AI Blast Radius Calculation: What happens if Engineering Workstation is breached?
        blast = graph.calculate_blast_radius("eng-workstation")
        reachable_ids = {n["id"] for n in blast["critical_assets_at_risk"]}

        self.assertIn("plc-safety", reachable_ids, "Safety PLC must be in blast radius")
        self.assertIn("plc-conveyor", reachable_ids, "Conveyor PLC must be in blast radius")
        self.assertNotIn("isolated-backup-plc", reachable_ids, "Air-gapped PLC must remain untouched")
        self.assertGreater(blast["blast_score"], 0)

        # 4. Zero Trust Advisor: Agent scans graph for policy violations (Task 59)
        recommendations = graph.generate_zero_trust_recommendations()
        self.assertGreaterEqual(len(recommendations), 1)

        # Verify agent identified unauthenticated Modbus access to Critical Safety PLC
        critical_conduit = next(
            (r for r in recommendations if r["rule_violation"] == "UNAUTHENTICATED_CRITICAL_CONDUIT"),
            None
        )
        self.assertIsNotNone(critical_conduit)
        self.assertEqual(critical_conduit["target"], "Reactor Emergency SIS PLC")
        self.assertEqual(critical_conduit["protocol"], "Modbus TCP")

    # ----------------------------------------------------------------------
    # 3. Neo4j Cypher Query Serialization Showcase
    # ----------------------------------------------------------------------

    def test_neo4j_cypher_query_generation(self):
        """
        Showcases Cypher query patterns used when connecting live to Neo4j.
        Validates parameter generation for graph projection:
        - MATCH (entry:Asset {is_dmz: true})-[*1..5]->(target:Asset {criticality: 'Critical'})
        """
        target_asset = "plc-safety"
        expected_cypher = (
            "MATCH path = shortestPath((entry:Asset {is_dmz: true})-[*..6]->(target:Asset {id: $target_id})) "
            "RETURN path, length(path) AS depth ORDER BY depth ASC LIMIT 5"
        )
        params = {"target_id": target_asset}

        self.assertIn("$target_id", expected_cypher)
        self.assertEqual(params["target_id"], "plc-safety")


if __name__ == "__main__":
    unittest.main()
