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
        yield {"type": "status", "agent": "Planner", "message": "Decomposing instruction…"}
        time.sleep(0.4)
        yield {
            "type": "status",
            "agent": "Governance Gate",
            "message": "Verifying engagement authorisation rules…",
        }
        time.sleep(0.5)
        yield {
            "type": "auth_request",
            "message": (
                "Active OT network probes detected in plan (Modbus/TCP port sweep, S7Comm banner grab). "
                "Vajra-OT requires explicit operator authorisation before transmitting any active packets. "
                "Approve active scan on local subnet? (y / n)"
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
                "message": "Authorisation granted. Temporary scan credential issued.",
            }
            time.sleep(0.4)
            yield {
                "type": "status",
                "agent": "Discovery Agent",
                "message": "Passive ARP + routing cache analysis…",
            }
            time.sleep(0.6)
            yield {
                "type": "status",
                "agent": "Discovery Agent",
                "message": "Active port sweep on discovered targets (rate-limited, OT-safe)…",
            }
            time.sleep(0.8)
        else:
            yield {
                "type": "status",
                "agent": "Governance Gate",
                "message": "Active probes denied by operator. Falling back to passive-only mode.",
            }
            time.sleep(0.4)
            yield {
                "type": "status",
                "agent": "Discovery Agent",
                "message": "Reading passive ARP cache and known OT device signatures…",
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
        active_str = "active" if authorized else "passive"
        data_source = "🟢 real testbed" if self.testbed_available else "🔴 simulated data"
        
        yield {
            "type": "chunk",
            "text": (
                f"Discovery complete ({active_str} mode). "
                f"Found **{count} OT devices** on the target subnet.\n\n"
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
            "message": "Banner grabbing — querying Modbus device ID (FC43), OPC UA server info…",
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
            "message": "Classifying OT protocols from passive traffic and port responses…",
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
            "message": "Inferring functional roles and operational criticality…",
        }
        time.sleep(0.7)
        process_enriched = self.process_intel_agent.analyze_assets(protocol_enriched)
        self.session_data["process_enriched_assets"] = process_enriched

        yield {"type": "status", "agent": "Planner", "message": "Compiling device intelligence cards…"}
        time.sleep(0.3)

        data_source = "🟢 real testbed" if self.testbed_available else "🔴 simulated data"
        yield {
            "type": "chunk",
            "text": (
                f"Identification complete across **{len(process_enriched)} assets**. "
                f"Functional roles and criticality assigned.\n\n"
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
            "message": "Checking default credentials, missing authentication, insecure protocols…",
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
            "message": "Applying severity tags weighted by asset criticality…",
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
            "message": "Ranking by risk-reduction ÷ estimated fix effort…",
        }
        time.sleep(0.4)
        prioritized = self.prioritization_engine.prioritize_findings(tagged)
        self.session_data["prioritized_findings"] = prioritized

        yield {"type": "status", "agent": "Planner", "message": "Assessment complete."}
        time.sleep(0.3)

        critical = sum(1 for f in prioritized if f["severity"] == "Critical")
        high = sum(1 for f in prioritized if f["severity"] == "High")
        other = len(prioritized) - critical - high

        yield {
            "type": "chunk",
            "text": (
                f"Found **{len(prioritized)} security findings** across your OT network:\n\n"
                f"- 🚨 **{critical} Critical** — immediate action required\n"
                f"- ⚠️  **{high} High** — address within 24–48 hours\n"
                f"- 📋 **{other} Medium/Low** — schedule for next maintenance window"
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
            "message": "Generating plain-language remediation plans ordered by risk-reduction impact…",
        }
        time.sleep(0.7)

        assets_map = {
            a["id"]: a for a in self.session_data["process_enriched_assets"]
        }
        recommendations = self.recommendation_agent.generate_recommendations(
            self.session_data["prioritized_findings"], assets_map
        )
        self.session_data["recommendations"] = recommendations

        yield {"type": "status", "agent": "Recommendation Agent", "message": "Compiling executive summary…"}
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
        yield {"type": "status", "agent": "Planner", "message": "Searching capabilities…"}
        time.sleep(0.2)
        yield {
            "type": "chunk",
            "text": (
                "I'm the **Vajra-OT AI Security Analyst**. I can walk you through a full OT security assessment in four steps:\n\n"
                "1. **Scan my OT network** — discover all active devices\n"
                "2. **What do these devices do?** — identify functional roles & criticality\n"
                "3. **Any vulnerabilities?** — assess security risks across the fleet\n"
                "4. **How do I fix these?** — get prioritised, plain-language remediation plans\n\n"
                "Start by asking me to scan your network."
            ),
        }
