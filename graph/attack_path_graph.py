"""
Vajra-OT — Neo4j Attack-Path & Blast-Radius Graph + Zero Trust Advisor (Tasks 55, 56, 59)

Builds graph model of assets, network boundaries, and protocol trust to:
  1. Compute shortest attack paths from external/DMZ entry points to Level 1 Safety PLCs.
  2. Calculate blast radius for compromised workstations/servers.
  3. Formulate Zero Trust micro-segmentation policies (cross-zone trust violations).
"""

import logging
from typing import Dict, List, Any, Optional, Set
from collections import deque

logger = logging.getLogger(__name__)


class AttackPathGraph:
    """
    In-memory graph engine with optional Neo4j synchronisation.
    Models assets as nodes and protocol trust/network routes as edges.
    """

    def __init__(self, neo4j_uri: Optional[str] = None, neo4j_user: Optional[str] = None, neo4j_password: Optional[str] = None):
        self.neo4j_uri = neo4j_uri
        self.nodes: Dict[str, Dict[str, Any]] = {}
        self.edges: Dict[str, List[Dict[str, Any]]] = {}  # src_id -> list of edge dicts
        self.driver = None

        if neo4j_uri and neo4j_user and neo4j_password:
            try:
                from neo4j import GraphDatabase
                self.driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))
                logger.info("Connected to Neo4j instance at %s", neo4j_uri)
            except Exception as e:
                logger.warning("Neo4j driver init skipped (using high-performance in-memory graph): %s", e)

    def add_asset_node(
        self,
        asset_id: str,
        hostname: str,
        ip: str,
        purdue_level: str,
        criticality: str,
        role: str,
        is_dmz: bool = False
    ) -> None:
        """Add asset node to the graph."""
        self.nodes[asset_id] = {
            "id": asset_id,
            "hostname": hostname,
            "ip": ip,
            "purdue_level": purdue_level,
            "criticality": criticality,
            "role": role,
            "is_dmz": is_dmz
        }
        if asset_id not in self.edges:
            self.edges[asset_id] = []

    def add_connection(
        self,
        src_id: str,
        dst_id: str,
        protocol: str,
        port: int,
        is_authenticated: bool = False
    ) -> None:
        """Add directed network connection / trust relationship edge."""
        if src_id not in self.edges:
            self.edges[src_id] = []
        self.edges[src_id].append({
            "target": dst_id,
            "protocol": protocol,
            "port": port,
            "is_authenticated": is_authenticated
        })

    def find_shortest_attack_paths(self, target_asset_id: str) -> List[List[Dict[str, Any]]]:
        """
        Find shortest attack paths leading from DMZ/untrusted nodes to the target asset (Task 55).
        Uses BFS path traversal.
        """
        if target_asset_id not in self.nodes:
            return []

        # Find all candidate entry points (DMZ nodes or Purdue Level 3/External)
        entry_points = [
            nid for nid, data in self.nodes.items()
            if data.get("is_dmz") or data.get("purdue_level") in ("Level3_Operations", "Level4_Enterprise")
        ]

        valid_paths = []
        for entry_id in entry_points:
            queue = deque([(entry_id, [entry_id])])
            visited = set()

            while queue:
                curr_node, path = queue.popleft()
                if curr_node == target_asset_id and len(path) > 1:
                    valid_paths.append([self.nodes[n] for n in path])
                    break

                visited.add(curr_node)
                for edge in self.edges.get(curr_node, []):
                    next_node = edge["target"]
                    if next_node not in visited and next_node not in path:
                        queue.append((next_node, path + [next_node]))

        return valid_paths

    def calculate_blast_radius(self, asset_id: str) -> Dict[str, Any]:
        """
        Compute blast radius if an asset is compromised: reachable nodes,
        critical assets at risk, and affected Purdue zones (Task 55).
        """
        if asset_id not in self.nodes:
            return {"reachable_count": 0, "critical_assets_at_risk": [], "affected_zones": []}

        visited = set()
        queue = deque([asset_id])

        while queue:
            curr = queue.popleft()
            visited.add(curr)
            for edge in self.edges.get(curr, []):
                target = edge["target"]
                if target not in visited:
                    queue.append(target)

        reachable_nodes = [self.nodes[nid] for nid in visited if nid != asset_id]
        critical_assets = [n for n in reachable_nodes if n.get("criticality") in ("Critical", "High")]
        affected_zones = list(set(n.get("purdue_level", "Unknown") for n in reachable_nodes))

        return {
            "compromised_node": asset_id,
            "total_reachable": len(reachable_nodes),
            "critical_assets_at_risk": critical_assets,
            "affected_zones": affected_zones,
            "blast_score": round((len(critical_assets) * 2 + len(reachable_nodes)) / max(len(self.nodes), 1) * 10, 1)
        }

    def generate_zero_trust_recommendations(self) -> List[Dict[str, Any]]:
        """
        Zero Trust Architecture Advisor (Task 59).
        Flags flat-network trust across disparate Purdue levels or unauthenticated bridges.
        """
        recommendations = []
        for src_id, edge_list in self.edges.items():
            src_node = self.nodes.get(src_id, {})
            src_level = src_node.get("purdue_level", "")

            for edge in edge_list:
                dst_id = edge["target"]
                dst_node = self.nodes.get(dst_id, {})
                dst_level = dst_node.get("purdue_level", "")

                # 1. Purdue Zone Crossing Violation (e.g., Level 3 directly talking to Level 1)
                if (src_level == "Level3_Operations" and dst_level in ("Level1_Control", "Level0_Field")) or \
                   (src_node.get("is_dmz") and dst_level == "Level1_Control"):
                    recommendations.append({
                        "rule_violation": "DIRECT_CROSS_ZONE_COMMUNICATION",
                        "severity": "High",
                        "source": src_node.get("hostname", src_id),
                        "source_level": src_level,
                        "target": dst_node.get("hostname", dst_id),
                        "target_level": dst_level,
                        "protocol": edge.get("protocol"),
                        "port": edge.get("port"),
                        "remediation": (
                            f"Enforce micro-segmentation conduit: route {edge.get('protocol')} traffic "
                            f"through an OT DMZ jump host or industrial firewall inspection proxy."
                        )
                    })

                # 2. Unauthenticated Control Communications into Critical Assets
                if dst_node.get("criticality") == "Critical" and not edge.get("is_authenticated"):
                    recommendations.append({
                        "rule_violation": "UNAUTHENTICATED_CRITICAL_CONDUIT",
                        "severity": "Critical",
                        "source": src_node.get("hostname", src_id),
                        "target": dst_node.get("hostname", dst_id),
                        "protocol": edge.get("protocol"),
                        "remediation": f"Block direct unauthenticated {edge.get('protocol')} write access to critical safety/control controller."
                    })

        return recommendations
