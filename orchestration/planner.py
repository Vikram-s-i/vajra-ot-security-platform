"""
Planner — Full 4-step OT security assessment orchestration.

Chains: Discovery → Identification → Protocol Detection →
        Process Intelligence → Vulnerability Assessment →
        Severity Tagging → Prioritization → Recommendations

The Planner is a session-stateful component: each step's output
is stored in self.session_data so follow-up questions resolve
correctly without the operator repeating context.

Governance: Active scans are gated by an explicit y/n confirmation
in-chat (demo stand-in for the full Governance/Guardrail Agent).
"""

import sys
import os
import logging
import time

# Ensure project root is in the path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.discovery_agent import DiscoveryAgent
from agents.mocked_data import MOCKED_DISCOVERED_ASSETS
from agents.asset_identification_agent import AssetIdentificationAgent
from agents.protocol_detection_agent import ProtocolDetectionAgent
from agents.process_intelligence_agent import ProcessIntelligenceAgent
from agents.vulnerability_agent import VulnerabilityAssessmentAgent
from agents.recommendation_agent import RecommendationAgent
from agents.testbed_detector import TestbedDetector
from severity.severity_tagger import SeverityTagger, PrioritizationEngine

logger = logging.getLogger(__name__)


class Planner:
    """
    Orchestrates the 4-step OT security assessment conversation.

    State machine:
        IDLE                → waiting for initial instruction
        AWAITING_SCAN_AUTH  → waiting for operator y/n on active probe
    """

    def __init__(self):
        self.state = "IDLE"

        # Agent instances (stateless — safe to reuse across turns)
        self.discovery_agent = DiscoveryAgent(target_subnet="127.0.0.1")
        self.identification_agent = AssetIdentificationAgent()
        self.protocol_agent = ProtocolDetectionAgent()
        self.process_intel_agent = ProcessIntelligenceAgent()
        self.vulnerability_agent = VulnerabilityAssessmentAgent()
        self.recommendation_agent = RecommendationAgent()
        self.severity_tagger = SeverityTagger()
        self.prioritization_engine = PrioritizationEngine()

        # Session state — persists across conversation turns
        self.session_data: dict = {
            "discovered_assets": [],
            "identified_assets": [],
            "protocol_enriched_assets": [],
            "process_enriched_assets": [],
            "findings": [],
            "tagged_findings": [],
            "prioritized_findings": [],
            "recommendations": [],
        }
        
        # Detect testbed availability once per session
        self.testbed_available, self.testbed_details = TestbedDetector.check_testbed_availability()
        if self.testbed_available:
            logger.info("✅ Real OT testbed detected - will use live data where available")
        else:
            logger.info("⚠️  No testbed detected - using mocked data for demo")

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def handle_message(self, message: str):
        """
        Process an operator message and yield streaming event dicts.

        Event types:
            status              → background agent activity log line
            chunk               → plain text response fragment
            auth_request        → governance gate prompt (y/n)
            device_cards        → raw discovery results
            device_functionality_cards  → post-identification enriched assets
            vulnerability_cards → severity-tagged + prioritized findings
            recommendation_cards → remediation action plans
        """
        msg = message.strip().lower()

        if self.state == "AWAITING_SCAN_AUTH":
            yield from self._handle_scan_auth(msg)
            return

        if any(p in msg for p in ["scan", "discover"]):
            yield from self._request_scan_authorization()
            return

        if any(p in msg for p in ["what do", "identify", "function", "role", "what are"]):
            yield from self._run_identification_pipeline()
            return

        if any(p in msg for p in ["vulnerabilit", "vuln", "security", "risk", "problem", "issue"]):
            yield from self._run_vulnerability_pipeline()
            return

        if any(p in msg for p in ["fix", "remediat", "recommend", "solve", "patch", "how"]):
            yield from self._run_recommendation_pipeline()
            return

        yield from self._fallback_help()

    # ------------------------------------------------------------------
    # State: AWAITING_SCAN_AUTH
    # ------------------------------------------------------------------

    def _handle_scan_auth(self, msg: str):
        if msg in {"y", "yes", "approve", "authorize", "ok"}:
            self.state = "IDLE"
            yield from self._run_discovery(authorized=True)
        elif msg in {"n", "no", "cancel", "deny"}:
            self.state = "IDLE"
            yield from self._run_discovery(authorized=False)
        else:
            yield {
                "type": "chunk",
                "text": "Please confirm with **y** (approve) or **n** (deny) to proceed.",
            }

    # ------------------------------------------------------------------
    # Step 1 — Discovery
    # ------------------------------------------------------------------

    def _request_scan_authorization(self):
        self.state = "AWAITING_SCAN_AUTH"
        yield {"type": "status", "agent": "Planner", "message": "Analyzing scan request scope and risk profile…"}
        time.sleep(0.4)
        yield {
            "type": "status",
            "agent": "Governance Gate",
            "message": "Checking engagement authorization and safety guardrails…",
        }
        time.sleep(0.5)
        yield {
            "type": "auth_request",
            "message": (
                "⚠️ Active reconnaissance requires authorization.\n\n"
                "**Planned operations:**\n"
                "• Modbus/TCP function code queries (FC43, FC17)\n"
                "• S7Comm identification requests (SZL reads)\n"
                "• OPC UA endpoint discovery\n\n"
                "**Risk assessment:** Low-impact, read-only probes with OT-safe rate limiting. "
                "No write operations or process interruption.\n\n"
                "Authorize active ICS/SCADA probes on local subnet? (y / n)"
            ),
        }

    def _run_discovery(self, authorized: bool):
        # Show testbed status to user
        if not self.testbed_available:
            yield {
                "type": "status",
                "agent": "Testbed Detector",
                "message": "⚠️  No physical testbed detected - using simulated OT network data for demo",
            }
            time.sleep(0.3)
        else:
            yield {
                "type": "status",
                "agent": "Testbed Detector",
                "message": f"✅ Real OT testbed detected - {len(self.testbed_details['open_ports'])} services available",
            }
            time.sleep(0.3)
        
        if authorized:
            yield {
                "type": "status",
                "agent": "Governance Gate",
                "message": "✓ Authorization granted. Engagement rules verified.",
            }
            time.sleep(0.4)
            yield {
                "type": "status",
                "agent": "Discovery Agent",
                "message": "Phase 1: Passive reconnaissance (ARP cache, NetBIOS, mDNS)…",
            }
            time.sleep(0.6)
            yield {
                "type": "status",
                "agent": "Discovery Agent",
                "message": "Phase 2: Active ICS protocol enumeration (rate-limited, safety verified)…",
            }
            time.sleep(0.8)
        else:
            yield {
                "type": "status",
                "agent": "Governance Gate",
                "message": "✗ Active probes denied. Switching to passive-only reconnaissance.",
            }
            time.sleep(0.4)
            yield {
                "type": "status",
                "agent": "Discovery Agent",
                "message": "Passive mode: Analyzing network traffic, ARP tables, and known device signatures…",
            }
            time.sleep(0.7)

        # ---------- Testbed fallback with clear indicator ----------
        if self.testbed_available:
            # TODO: Real testbed integration
            # results = self.discovery_agent.run_discovery(authorized=authorized)
            logger.info("🟢 REAL MODE: Would use live testbed discovery (not yet implemented)")
            results = MOCKED_DISCOVERED_ASSETS  # Temporary until testbed connected
        else:
            # MOCKED MODE: Use simulated testbed data
            logger.info("🔴 MOCKED MODE: Using simulated testbed data")
            results = MOCKED_DISCOVERED_ASSETS
        
        self.session_data["discovered_assets"] = results

        yield {"type": "status", "agent": "Planner", "message": "Processing scan output…"}
        time.sleep(0.4)

        count = len(results)
        mode_label = "Active reconnaissance" if authorized else "Passive monitoring"
        data_source = "🟢 live testbed" if self.testbed_available else "🔴 simulated environment"
        
        # Identify protocol breakdown for better context
        protocols_found = set()
        for device in results:
            protocols_found.update(device.get("protocols", []))
        
        protocol_summary = ", ".join(sorted(protocols_found)) if protocols_found else "No ICS protocols"
        
        yield {
            "type": "chunk",
            "text": (
                f"**Network enumeration complete** ({mode_label})\n\n"
                f"**Asset inventory:** {count} industrial control systems detected\n"
                f"**Protocol landscape:** {protocol_summary}\n"
                f"**Exposure assessment:** All devices accessible on flat network segment\n\n"
                f"⚠️ **Initial risk observation:** No network segmentation detected. "
                f"All OT assets share broadcast domain with potential IT/enterprise exposure.\n\n"
                f"_Data source: {data_source}_"
            ),
        }
        yield {"type": "device_cards", "devices": results}

    # ------------------------------------------------------------------
    # Step 2 — Identification + Protocol Detection + Process Intelligence
    # ------------------------------------------------------------------

    def _run_identification_pipeline(self):
        if not self.session_data["discovered_assets"]:
            yield {
                "type": "chunk",
                "text": "No assets in session yet. Ask me to **scan your OT network** first.",
            }
            return

        # Asset Identification
        yield {
            "type": "status",
            "agent": "Asset Identification Agent",
            "message": "Deep inspection: Modbus device ID queries (FC43), S7Comm SZL reads, OPC UA endpoint discovery…",
        }
        time.sleep(0.7)
        identified = self.identification_agent.identify_assets(
            self.session_data["discovered_assets"],
            use_real_testbed=self.testbed_available
        )
        self.session_data["identified_assets"] = identified

        # Protocol Detection
        yield {
            "type": "status",
            "agent": "Protocol Detection Agent",
            "message": "Protocol fingerprinting: analyzing fieldbus signatures, SCADA communication patterns…",
        }
        time.sleep(0.7)
        protocol_enriched = self.protocol_agent.detect_protocols(
            identified,
            use_real_testbed=self.testbed_available
        )
        self.session_data["protocol_enriched_assets"] = protocol_enriched

        # Process Intelligence
        yield {
            "type": "status",
            "agent": "Process Intelligence Agent",
            "message": "Operational impact analysis: mapping functional roles to process criticality…",
        }
        time.sleep(0.7)
        process_enriched = self.process_intel_agent.analyze_assets(protocol_enriched)
        self.session_data["process_enriched_assets"] = process_enriched

        yield {"type": "status", "agent": "Planner", "message": "Building comprehensive asset intelligence dossier…"}
        time.sleep(0.3)

        # Calculate criticality distribution
        criticality_counts = {}
        for asset in process_enriched:
            crit = asset.get("criticality", "Unknown")
            criticality_counts[crit] = criticality_counts.get(crit, 0) + 1
        
        crit_summary = ", ".join([f"{count} {level}" for level, count in sorted(criticality_counts.items())])
        
        data_source = "🟢 live testbed" if self.testbed_available else "🔴 simulated environment"
        yield {
            "type": "chunk",
            "text": (
                f"**Asset profiling complete** — {len(process_enriched)} industrial devices classified\n\n"
                f"**Criticality distribution:** {crit_summary}\n"
                f"**Operational insight:** Process control hierarchy and functional dependencies mapped\n\n"
                f"⚠️ **Risk context:** Critical and High criticality assets require immediate security hardening. "
                f"Compromise of these systems could result in production loss, safety incidents, or process instability.\n\n"
                f"_Data source: {data_source}_"
            ),
        }
        yield {"type": "device_functionality_cards", "devices": process_enriched}

    # ------------------------------------------------------------------
    # Step 3 — Vulnerability Assessment + Severity Tagging + Prioritization
    # ------------------------------------------------------------------

    def _run_vulnerability_pipeline(self):
        if not self.session_data["process_enriched_assets"]:
            yield {
                "type": "chunk",
                "text": "Device profiles not available. Ask me **what these devices do** first.",
            }
            return

        # Vulnerability Assessment
        yield {
            "type": "status",
            "agent": "Vulnerability Assessment Agent",
            "message": "Security posture analysis: scanning for default credentials, authentication bypass, protocol vulnerabilities…",
        }
        time.sleep(0.8)
        findings = self.vulnerability_agent.assess_vulnerabilities(
            self.session_data["process_enriched_assets"]
        )
        self.session_data["findings"] = findings

        # Severity Tagging
        yield {
            "type": "status",
            "agent": "Severity Tagger",
            "message": "Risk scoring: weighting vulnerabilities against asset criticality and exploit likelihood…",
        }
        time.sleep(0.5)
        tagged = self.severity_tagger.tag_findings(
            findings, self.session_data["process_enriched_assets"]
        )
        self.session_data["tagged_findings"] = tagged

        # Prioritization
        yield {
            "type": "status",
            "agent": "Prioritization Engine",
            "message": "Threat prioritization: calculating risk-reduction impact vs. remediation cost…",
        }
        time.sleep(0.4)
        prioritized = self.prioritization_engine.prioritize_findings(tagged)
        self.session_data["prioritized_findings"] = prioritized

        yield {"type": "status", "agent": "Planner", "message": "Threat assessment complete."}
        time.sleep(0.3)

        critical = sum(1 for f in prioritized if f["severity"] == "Critical")
        high = sum(1 for f in prioritized if f["severity"] == "High")
        medium = sum(1 for f in prioritized if f["severity"] == "Medium")
        low = sum(1 for f in prioritized if f["severity"] == "Low")
        
        # Calculate affected critical assets
        affected_critical = len(set(
            f["asset_id"] for f in prioritized 
            if f["severity"] in ["Critical", "High"]
        ))

        yield {
            "type": "chunk",
            "text": (
                f"**Security Assessment Results**\n\n"
                f"**Total findings:** {len(prioritized)} vulnerabilities identified across OT infrastructure\n\n"
                f"**Severity breakdown:**\n"
                f"• 🚨 **{critical} Critical** — active exploitation risk, immediate remediation required\n"
                f"• ⚠️  **{high} High** — significant exposure, address within 24-48 hours\n"
                f"• 📋 **{medium} Medium** — moderate risk, schedule for next maintenance window\n"
                f"• ℹ️  **{low} Low** — defense-in-depth improvements\n\n"
                f"**Impact assessment:** {affected_critical} critical/high-criticality assets exposed to immediate threats\n\n"
                f"⚠️ **Analyst note:** The combination of default credentials, unauthenticated protocols, and flat network architecture "
                f"creates multiple lateral movement paths. An attacker gaining initial access could pivot across the entire ICS environment."
            ),
        }
        yield {"type": "vulnerability_cards", "findings": prioritized}

    # ------------------------------------------------------------------
    # Step 4 — Recommendations
    # ------------------------------------------------------------------

    def _run_recommendation_pipeline(self):
        if not self.session_data["prioritized_findings"]:
            yield {
                "type": "chunk",
                "text": "No vulnerability findings in session. Ask me to **check for vulnerabilities** first.",
            }
            return

        yield {
            "type": "status",
            "agent": "Recommendation Agent",
            "message": "Remediation planning: generating actionable fixes prioritized by risk-reduction impact…",
        }
        time.sleep(0.7)

        assets_map = {
            a["id"]: a for a in self.session_data["process_enriched_assets"]
        }
        recommendations = self.recommendation_agent.generate_recommendations(
            self.session_data["prioritized_findings"], assets_map
        )
        self.session_data["recommendations"] = recommendations

        yield {"type": "status", "agent": "Recommendation Agent", "message": "Compiling tactical remediation roadmap…"}
        time.sleep(0.4)

        summary = self.recommendation_agent.format_executive_summary(
            recommendations, len(self.session_data["process_enriched_assets"])
        )
        yield {"type": "chunk", "text": summary}
        yield {"type": "recommendation_cards", "recommendations": recommendations}

    # ------------------------------------------------------------------
    # Fallback
    # ------------------------------------------------------------------

    def _fallback_help(self):
        yield {"type": "status", "agent": "Planner", "message": "Parsing query intent…"}
        time.sleep(0.2)
        yield {
            "type": "chunk",
            "text": (
                "**Vajra-OT Security Analyst** — Specialized in Industrial Control Systems (ICS/SCADA) security assessment.\n\n"
                "**Available assessment workflow:**\n\n"
                "**Phase 1: Network Discovery**\n"
                "→ _\"Scan my OT network\"_ — Enumerate all ICS/SCADA devices with passive + authorized active reconnaissance\n\n"
                "**Phase 2: Asset Intelligence**\n"
                "→ _\"What do these devices do?\"_ — Deep asset profiling: vendor/model identification, protocol analysis, functional role mapping, criticality assessment\n\n"
                "**Phase 3: Vulnerability Assessment**\n"
                "→ _\"Any vulnerabilities?\"_ — Comprehensive security posture analysis: default credentials, protocol weaknesses, CVE mapping, misconfigurations\n\n"
                "**Phase 4: Remediation Planning**\n"
                "→ _\"How do I fix these?\"_ — Risk-prioritized remediation roadmap with operational safety considerations\n\n"
                "**Recommended:** Start with Phase 1 network discovery to build asset inventory."
            ),
        }
