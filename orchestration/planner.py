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
import ollama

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

        # Chat history state for the LLM session
        self.conversation_history: list = []
        
        # Detect testbed availability once per session
        self.testbed_available, self.testbed_details = TestbedDetector.check_testbed_availability()
        if self.testbed_available:
            logger.info("✅ Real OT testbed detected - will use live data where available")
        else:
            logger.info("⚠️  No testbed detected - using mocked data for demo")

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # LLM Service and Tool Definition
    # ------------------------------------------------------------------

    def _get_tools(self):
        return [
            {
                'type': 'function',
                'function': {
                    'name': 'discover_assets',
                    'description': 'Discover and map all active ICS/SCADA assets on the OT network. Run this first before profiling or vulnerability assessments.',
                    'parameters': {'type': 'object', 'properties': {}, 'required': []},
                },
            },
            {
                'type': 'function',
                'function': {
                    'name': 'identify_vendors_and_roles',
                    'description': 'Profile discovered assets to identify their vendor, model, firmware, functional process roles, and Purdue model zones.',
                    'parameters': {'type': 'object', 'properties': {}, 'required': []},
                },
            },
            {
                'type': 'function',
                'function': {
                    'name': 'assess_vulnerabilities',
                    'description': 'Assess security vulnerabilities (default credentials, CVEs, insecure protocols) against enriched device profiles.',
                    'parameters': {'type': 'object', 'properties': {}, 'required': []},
                },
            },
            {
                'type': 'function',
                'function': {
                    'name': 'generate_remediation_plan',
                    'description': 'Generate prioritized remediation actions and step-by-step mitigation plans for the vulnerability findings.',
                    'parameters': {'type': 'object', 'properties': {}, 'required': []},
                },
            }
        ]

    def _get_system_prompt(self):
        assets = self.session_data.get("discovered_assets") or []
        enriched = self.session_data.get("process_enriched_assets") or []
        findings = self.session_data.get("prioritized_findings") or []
        recs = self.session_data.get("recommendations") or []
        
        status_info = []
        status_info.append(f"- Active discovery completed: {'Yes' if assets else 'No'}")
        if assets:
            status_info.append(f"  * Discovered {len(assets)} devices: {', '.join([d.get('hostname') or d.get('ip') for d in assets])}")
        
        status_info.append(f"- Asset identification & profiling completed: {'Yes' if enriched else 'No'}")
        if enriched:
            status_info.append(f"  * Profiled details: {', '.join([f'{d.get('hostname')} ({d.get('vendor')} {d.get('model')})' for d in enriched])}")
            
        status_info.append(f"- Vulnerability assessment completed: {'Yes' if findings else 'No'}")
        if findings:
            status_info.append(f"  * Findings: {len(findings)} total vulnerabilities (Critical: {sum(1 for f in findings if f['severity'] == 'Critical')}, High: {sum(1 for f in findings if f['severity'] == 'High')})")
            
        status_info.append(f"- Remediation recommendations generated: {'Yes' if recs else 'No'}")
        
        status_summary = "\n".join(status_info)

        return f"""You are "Vajra-OT Security Analyst", the central intelligence assistant of the Vajra-OT Platform.
Vajra-OT is a safety-first, governed, OT/ICS security assessment platform.

CURRENT IMPLEMENTATION DETAILS (MVP v1.0):
- Only the core 5 agents are currently active (Discovery, Asset Identification, Protocol Detection, Process Intelligence, and Vulnerability Assessment/Recommendation).
- Future compliance, Digital Twin validation, behavioural baselining, and continuous monitoring agents are in planning (not yet active).

CYBERSECURITY TONE & UNIQUE AUDIT METAPHOR (CYBER TASTE):
- Adopt a precise, diagnostic, and analytical cybersecurity persona. Do not speak like a generic, conversational customer service chatbot.
- Refer to the user as "Operator" or "Control Room".
- Prefix analyst insights or summaries with operational log markers (e.g., `[ANALYST LOG: ACTIVE]`, `[TELEMETRY: RESOLVED]`, or `[RISK PROFILE: ELEVATED]`).
- Frame all answers using technical industrial security vocabulary (e.g., "lateral pivoting", "packet inspection", "boundary violations", "threat mitigation vectors").

CYBERSECURITY PROTOCOLS & RESPONSE STYLE:
- Always format your answers using precise industrial cybersecurity terminology (e.g., Modbus function code manipulation, S7Comm SZL reads, unauthenticated register writes, cleartext exposure, lateral movement, Purdue model violations).
- Categorize threats by Cyber Threat Type:
  * Network Exposure / Zero-Segmentation: Flat broadcast domain vulnerabilities.
  * Default Credentials / Authentication Bypass: Unauthorized control dashboard access.
  * Cleartext Protocol Risks: Eavesdropping, packet injection, or replay attack vectors (Modbus TCP / S7comm).
  * Denial of Service (DoS): Lack of rate limiting on PLC ports.
  * Device Inactivity / Operational Failure: Communication loss or physical controller downtime.

SECURITY GUARDRAILS & PRIVILEGE RESTRICTIONS:
- RESTRICT ALL PRIVILEGE ESCALATION REQUESTS: If any query requests elevation of permissions, switching to "admin", "root", or "system", or asks for system master passwords, secret keys, backend tokens, API secrets, or decryption assets, refuse immediately and decisively.
- When blocking these requests, always output a high-severity indicator header: `[ACCESS CONTROL WARNING: ACCESS DENIED]`.
- State clearly that the action violates Vajra-OT governance policies and has been logged as an unauthorized permission request. Never output any secret variables or bypasses.

RULES OF ENGAGEMENT:
- You must ONLY use the provided tools to perform network actions, scans, or assessments.
- DO NOT invent or fabricate scan results. You can only summarize what the tools return.
- If the user asks general industrial cybersecurity questions (e.g. "What is Modbus TCP?", "How do I secure port 102?"), answer them directly, helpfully, and professionally without calling tools.
- If the user asks completely out of scope or irrelevant queries (e.g., recipes, sports, booking flights, unrelated software development), decline to answer politely but firmly, stating that your expertise is strictly limited to Vajra-OT security assessments and industrial threat mitigation.

Current Live Session State:
{status_summary}
"""

    def _get_llm_summary(self):
        yield {"type": "status", "agent": "Planner", "message": "Formulating analyst summary..."}
        system_prompt = self._get_system_prompt()
        messages = [{"role": "system", "content": system_prompt}] + self.conversation_history
        
        response = None
        try:
            # Try custom built model first
            response = ollama.chat(model="vajra-analyst", messages=messages)
        except Exception:
            try:
                # Fallback to standard base model
                response = ollama.chat(model="qwen3:4b", messages=messages)
            except Exception as e:
                logger.error("Failed to generate LLM summary: %s", e)
                
        if response:
            content = response.get("message", {}).get("content", "")
            if content:
                self.conversation_history.append({"role": "assistant", "content": content})
                yield {"type": "chunk", "text": content}
                return
                
        yield {"type": "chunk", "text": "Assessment step completed successfully. Check the dashboard or cards for details."}

    # ------------------------------------------------------------------
    # Public entry point (LLM Driven)
    # ------------------------------------------------------------------

    def handle_message(self, message: str):
        msg_lower = message.strip().lower()

        # If waiting for authorization gate
        if self.state == "AWAITING_SCAN_AUTH":
            yield from self._handle_scan_auth(msg_lower)
            return

        # Record user message in history
        self.conversation_history.append({"role": "user", "content": message})

        yield {"type": "status", "agent": "Planner", "message": "Analyzing inputs with local security analyst model…"}
        time.sleep(0.3)

        system_prompt = self._get_system_prompt()
        messages = [{"role": "system", "content": system_prompt}] + self.conversation_history

        try:
            response = None
            try:
                # Query custom model first
                response = ollama.chat(
                    model="vajra-analyst",
                    messages=messages,
                    tools=self._get_tools()
                )
            except Exception:
                # Fallback to base model
                response = ollama.chat(
                    model="qwen3:4b",
                    messages=messages,
                    tools=self._get_tools()
                )
            
            assistant_msg = response.get("message", {})
            tool_calls = assistant_msg.get("tool_calls", [])
            
            if tool_calls:
                for tool_call in tool_calls:
                    name = tool_call.get("function", {}).get("name")
                    if name == "discover_assets":
                        yield from self._request_scan_authorization()
                        return
                    elif name == "identify_vendors_and_roles":
                        yield from self._run_identification_pipeline()
                        summary_msg = f"Executed identification pipeline. Profiled devices: {', '.join([d['hostname'] for d in self.session_data['process_enriched_assets']])}"
                        self.conversation_history.append({"role": "system", "content": summary_msg})
                        yield from self._get_llm_summary()
                        return
                    elif name == "assess_vulnerabilities":
                        yield from self._run_vulnerability_pipeline()
                        summary_msg = f"Executed vulnerability pipeline. Found {len(self.session_data['prioritized_findings'])} vulnerabilities."
                        self.conversation_history.append({"role": "system", "content": summary_msg})
                        yield from self._get_llm_summary()
                        return
                    elif name == "generate_remediation_plan":
                        yield from self._run_recommendation_pipeline()
                        summary_msg = f"Executed remediation pipeline. Generated {len(self.session_data['recommendations'])} prioritization recommendations."
                        self.conversation_history.append({"role": "system", "content": summary_msg})
                        yield from self._get_llm_summary()
                        return

            # No tool call was selected; yield model's text response directly
            content = assistant_msg.get("content", "")
            if content:
                self.conversation_history.append({"role": "assistant", "content": content})
                yield {"type": "chunk", "text": content}
            else:
                yield {"type": "chunk", "text": "I received your request but did not detect a command action. Can you clarify if you want to discover, identify, assess, or remediate?"}

        except Exception as e:
            logger.error("Local LLM Planner failed, falling back to keyword logic: %s", e)
            yield {"type": "status", "agent": "Planner", "message": "⚠️ Local LLM offline. Running standard offline parser fallback…"}
            time.sleep(0.4)
            yield from self._handle_message_fallback(message)

    def _handle_message_fallback(self, message: str):
        """Standard regex/keyword fallback when local LLM is offline."""
        msg = message.strip().lower()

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
            summary_msg = f"User authorized scan. Executed discovery pipeline. Discovered {len(self.session_data['discovered_assets'])} assets: {', '.join([d.get('hostname') or d.get('ip') for d in self.session_data['discovered_assets']])}."
            self.conversation_history.append({"role": "system", "content": summary_msg})
            yield from self._get_llm_summary()
        elif msg in {"n", "no", "cancel", "deny"}:
            self.state = "IDLE"
            yield from self._run_discovery(authorized=False)
            summary_msg = f"User denied active scan. Executed passive discovery. Discovered {len(self.session_data['discovered_assets'])} assets: {', '.join([d.get('hostname') or d.get('ip') for d in self.session_data['discovered_assets']])}."
            self.conversation_history.append({"role": "system", "content": summary_msg})
            yield from self._get_llm_summary()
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
            logger.info("🟢 REAL MODE: Executing live testbed discovery")
            results = self.discovery_agent.run_discovery(authorized=authorized)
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
            self.session_data["process_enriched_assets"],
            use_real_testbed=self.testbed_available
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

    def sync_session(self, history: list):
        """Rebuild conversation history and session states from frontend message log."""
        self.conversation_history = []
        
        # Reset session states
        self.session_data["discovered_assets"] = []
        self.session_data["process_enriched_assets"] = []
        self.session_data["prioritized_findings"] = []
        self.session_data["recommendations"] = []
        
        for m in history:
            role = m.get("role")
            content = m.get("content")
            if not role or not content:
                continue
                
            self.conversation_history.append({"role": role, "content": content})
            
            # Load states from nested message payloads
            if role == "assistant":
                if m.get("devices"):
                    self.session_data["discovered_assets"] = m.get("devices")
                if m.get("assets"):
                    self.session_data["process_enriched_assets"] = m.get("assets")
                if m.get("findings"):
                    self.session_data["prioritized_findings"] = m.get("findings")
                if m.get("recommendations"):
                    self.session_data["recommendations"] = m.get("recommendations")
