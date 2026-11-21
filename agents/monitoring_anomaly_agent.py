"""
Agent 10: Monitoring & Anomaly Detection Agent (Tasks 76 & 77)

Maintains continuous passive traffic telemetry baselines and computes
statistical z-scores to detect anomalies (e.g., function code spikes, unauthorized peers).
"""

import math
import logging
from typing import Dict, List, Optional
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class MonitoringAnomalyAgent:
    """
    Monitors OT network traffic patterns, establishes baselines,
    and flags anomalies using statistical thresholding (z-scores).
    """

    def __init__(self, z_score_threshold: float = 3.0):
        self.name = "Monitoring & Anomaly Agent"
        self.z_score_threshold = z_score_threshold
        # In-memory baseline: { (asset_id, protocol, function_code): {"count": n, "mean": m, "m2": s} }
        self.baselines: Dict[str, Dict] = {}
        # Authorized peer pairs: set of (asset_id, peer_ip)
        self.known_peers: set = set()
        logger.info("%s initialized (threshold=%.1f)", self.name, self.z_score_threshold)

    def record_traffic_event(
        self,
        asset_id: str,
        peer_ip: str,
        protocol: str,
        port: int,
        function_code: Optional[int] = None,
        is_write: bool = False,
        volume: int = 1
    ) -> Optional[Dict]:
        """
        Record a traffic observation and test for anomalous behavior.

        Returns:
            Dict containing anomaly event details if threshold exceeded, else None.
        """
        now = datetime.now(timezone.utc).isoformat()
        channel_key = f"{asset_id}:{protocol}:{port}:{function_code or 0}"
        peer_key = (asset_id, peer_ip)

        # 1. Check for Unknown/Unobserved Communicating Peer
        is_new_peer = peer_key not in self.known_peers
        if is_new_peer and len(self.known_peers) > 0:
            self.known_peers.add(peer_key)
            logger.warning("Anomaly: New unobserved peer %s communicating with %s", peer_ip, asset_id)
            return {
                "timestamp": now,
                "asset_id": asset_id,
                "anomaly_type": "UNOBSERVED_COMMUNICATION_PEER",
                "severity": "High" if is_write else "Medium",
                "peer_ip": peer_ip,
                "protocol": protocol,
                "port": port,
                "function_code": function_code,
                "details": f"First communication observed between {peer_ip} and {asset_id} on port {port} ({protocol}).",
                "anomaly_score": 4.5
            }
        self.known_peers.add(peer_key)

        # 2. Update Statistical Distribution (Welford's running variance algorithm)
        stats = self.baselines.setdefault(channel_key, {"n": 0, "mean": 0.0, "m2": 0.0})
        n_prev = stats["n"]

        # 3. Z-Score Anomaly Evaluation against existing baseline (before assimilating the spike)
        if n_prev >= 5:
            variance = stats["m2"] / (n_prev - 1) if n_prev > 1 else 0.0
            std_dev = math.sqrt(variance)
            # If historical traffic was completely invariant (std_dev == 0), any significant departure is anomalous
            is_anomaly = False
            z_score = 0.0

            if std_dev > 0.0:
                z_score = (volume - stats["mean"]) / std_dev
                if z_score >= self.z_score_threshold:
                    is_anomaly = True
            elif volume > stats["mean"] * 2 and volume > stats["mean"] + 5:
                # Direct step-change anomaly on zero-variance baseline
                z_score = float(volume - stats["mean"])
                is_anomaly = True

            if is_anomaly:
                severity = "Critical" if is_write else "High"
                logger.warning(
                    "Traffic anomaly on %s: score=%.2f (volume=%d, mean=%.1f)",
                    channel_key, z_score, volume, stats["mean"]
                )
                return {
                    "timestamp": now,
                    "asset_id": asset_id,
                    "anomaly_type": "TRAFFIC_VOLUME_SPIKE",
                    "severity": severity,
                    "peer_ip": peer_ip,
                    "protocol": protocol,
                    "port": port,
                    "function_code": function_code,
                    "is_write": is_write,
                    "observed_volume": volume,
                    "baseline_mean": round(stats["mean"], 2),
                    "z_score": round(z_score, 2),
                    "details": (
                        f"Traffic volume ({volume}) exceeded baseline mean "
                        f"({stats['mean']:.1f}) by {z_score:.2f} standard deviations."
                    ),
                    "anomaly_score": round(z_score, 2)
                }

        # Update running baseline stats with observation
        stats["n"] += 1
        n = stats["n"]
        delta = volume - stats["mean"]
        stats["mean"] += delta / n
        delta2 = volume - stats["mean"]
        stats["m2"] += delta * delta2

        return None
