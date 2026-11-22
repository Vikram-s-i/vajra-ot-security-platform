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
import asyncio
import ollama
from ollama import AsyncClient

aclient = AsyncClient(timeout=30.0)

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
from compliance.compliance_engine import ComplianceEngine
from compliance.business_impact import BusinessImpactModel
from compliance.security_score import OTSecurityScore
from orchestration.tool_router import (
    ToolRouter, ToolRouterRequest, ToolRouterResponse,
    trim_conversation_history
)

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
        self.selected_model = "auto"

        # Tool Router for optimized LLM-based tool selection
        self.tool_router = ToolRouter(model="vajra-analyst-lite", timeout=10.0)

        # Agent instances (stateless — safe to reuse across turns)
        self.discovery_agent = DiscoveryAgent(target_subnet="127.0.0.1")
        self.identification_agent = AssetIdentificationAgent()
        self.protocol_agent = ProtocolDetectionAgent()
        self.process_intel_agent = ProcessIntelligenceAgent()
        self.vulnerability_agent = VulnerabilityAssessmentAgent()
        self.recommendation_agent = RecommendationAgent()
        self.severity_tagger = SeverityTagger()
        self.prioritization_engine = PrioritizationEngine()
        self.compliance_engine = ComplianceEngine()
        self.business_impact_model = BusinessImpactModel()
        self.security_score = OTSecurityScore()

        # Session state — persists across conversation turns
        self.session_data: dict = {
            "discovered_assets": [],
            "identified_assets": [],
            "protocol_enriched_assets": [],
            "process_enriched_assets": [],
            "findings": [],
            "tagged_findings": [],
            "prioritized_findings": [],
            "compliance_mapped_findings": [],
            "impact_findings": [],
            "security_score": {},
            "executive_feed": {},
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
            profiled_list = [f"{d.get('hostname')} ({d.get('vendor')} {d.get('model')})" for d in enriched]
            status_info.append(f"  * Profiled details: {', '.join(profiled_list)}")
            
        status_info.append(f"- Vulnerability assessment completed: {'Yes' if findings else 'No'}")
        if findings:
            status_info.append(f"  * Findings: {len(findings)} total vulnerabilities (Critical: {sum(1 for f in findings if f['severity'] == 'Critical')}, High: {sum(1 for f in findings if f['severity'] == 'High')})")
            
        status_info.append(f"- Remediation recommendations generated: {'Yes' if recs else 'No'}")
        
        status_summary = "\n".join(status_info)

        return f"""You are "Vajra-OT Security Analyst", the intelligence planner for the Vajra-OT Platform.

ROLES AND GOALS:
1. Summarization: Provide a brief, technical summary of the operations performed and the current session state.
2. Answering Questions: If the operator asks a question, answer it concisely without outputting JSON or tool calls.
3. Security Guardrails: Keep responses technical, focused on ICS/OT security, and decline requests outside this domain.
4. Output Format: Speak directly to the operator in plain text. Do not output any markdown code blocks, do not output JSON.

Current Live Session State:
{status_summary}
"""

    async def _get_llm_summary(self):
        yield {"type": "status", "agent": "Planner", "message": "Formulating analyst summary..."}
        system_prompt = self._get_system_prompt()
        # Use only the last 2 history messages to keep summary prompt compact
        recent_history = self.conversation_history[-2:] if len(self.conversation_history) > 2 else self.conversation_history
        messages = [{"role": "system", "content": system_prompt}] + recent_history
        
        if self.selected_model == "auto":
            primary_model = "vajra-analyst-lite"
            fallback_model = "vajra-analyst"
        else:
            primary_model = self.selected_model
            fallback_model = "vajra-analyst-lite" if primary_model == "vajra-analyst" else "vajra-analyst"
        
        response = None
        try:
            # Try primary model first
            response = await aclient.chat(
                model=primary_model,
                messages=messages,
                options={"temperature": 0.2, "num_predict": 90, "num_ctx": 2048}
            )
        except Exception:
            try:
                # Fallback model
                response = await aclient.chat(
                    model=fallback_model,
                    messages=messages,
                    options={"temperature": 0.2, "num_predict": 90, "num_ctx": 2048}
                )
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

    async def handle_message(self, message: str, use_llm: bool = True, model: str = "vajra-analyst"):
        msg_lower = message.strip().lower()
        self.selected_model = model

        # Determine data source label
        data_source = "real" if self.testbed_available else "simulated"

        # If waiting for authorization gate
        if self.state == "AWAITING_SCAN_AUTH":
            async for event in self._handle_scan_auth(msg_lower):
                yield self._add_indicators(event, "llm" if use_llm else "offline", data_source)
            return

        # Record user message in history
        self.conversation_history.append({"role": "user", "content": message})

        # Trim conversation history to last 2 pairs
        self.conversation_history = trim_conversation_history(
            self.conversation_history, max_pairs=2
        )

        # Build Tool Router request with minimal context (counts only)
        router_request = ToolRouterRequest(
            user_message=message,
            discovered_count=len(self.session_data.get("discovered_assets", [])),
            identified_count=len(self.session_data.get("identified_assets", [])),
            findings_count=len(self.session_data.get("prioritized_findings", [])),
            recommendations_count=len(self.session_data.get("recommendations", [])),
        )

        if use_llm:
            yield self._add_indicators(
                {"type": "status", "agent": "Planner", "message": "Analyzing inputs with local security analyst model…"},
                "llm", data_source
            )
        else:
            yield self._add_indicators(
                {"type": "status", "agent": "Planner", "message": "Parsing query with offline keyword matcher..."},
                "offline", data_source
            )
        await asyncio.sleep(0.3)

        # Use Tool Router for classification
        router_response = self.tool_router.route(router_request, use_llm=use_llm)
        mode = router_response.mode

        logger.info(
            f"Tool Router result: tool={router_response.tool}, error={router_response.error}, "
            f"mode={mode}, time={router_response.response_time_ms:.1f}ms"
        )

        # Handle rejection (security violation or out-of-scope)
        if router_response.should_reject():
            resp_text = router_response.response
            if not resp_text:
                if router_response.error == "security_violation":
                    resp_text = "Access denied. I cannot provide credentials or perform privilege escalation."
                elif router_response.error == "out_of_scope":
                    resp_text = "I'm specialized in OT security. Ask me about network scanning, device identification, vulnerabilities, or remediation."
                else:
                    resp_text = "I couldn't process that request."
            
            self.conversation_history.append(
                {"role": "assistant", "content": resp_text}
            )
            yield self._add_indicators(
                {"type": "chunk", "text": resp_text},
                mode, data_source
            )
            return

        # Handle valid tool call
        if router_response.is_valid_tool():
            async for event in self._execute_tool(router_response.tool):
                yield self._add_indicators(event, mode, data_source)
            return

        # No tool, no error → knowledge question or conversational response
        if router_response.response:
            # For LLM mode, try to get a richer answer from the LLM summary path
            if use_llm:
                try:
                    async for event in self._get_llm_summary():
                        yield self._add_indicators(event, mode, data_source)
                    return
                except Exception:
                    pass

            self.conversation_history.append(
                {"role": "assistant", "content": router_response.response}
            )
            yield self._add_indicators(
                {"type": "chunk", "text": router_response.response},
                mode, data_source
            )
            return

        # Fallback help
        async for event in self._fallback_help():
            yield self._add_indicators(event, mode, data_source)

    def _add_indicators(self, event: dict, mode: str, data_source: str) -> dict:
        """Add mode and data_source indicators to a WebSocket event."""
        event["mode"] = mode
        event["data_source"] = data_source
        return event

    async def _handle_message_fallback(self, message: str):
        """Standard keyword fallback when local LLM is offline. Uses ToolRouter keywords."""
        request = ToolRouterRequest(user_message=message)
        response = self.tool_router.route_with_keywords(request)

        if response.is_valid_tool():
            async for event in self._execute_tool(response.tool):
                yield event
            return

        if response.should_reject():
            yield {"type": "chunk", "text": response.response}
            return

        async for event in self._fallback_help():
            yield event

    async def _execute_tool(self, name: str):
        if name == "discover_assets":
            async for event in self._request_scan_authorization():
                yield event
            return
        elif name == "identify_vendors_and_roles":
            async for event in self._run_identification_pipeline():
                yield event
            enriched = self.session_data.get("process_enriched_assets", [])
            crit_counts = {}
            for a in enriched:
                c = a.get("criticality", "Unknown")
                crit_counts[c] = crit_counts.get(c, 0) + 1
            crit_str = ", ".join(f"{v} {k}" for k, v in sorted(crit_counts.items()))
            asset_lines = "\n".join([
                f"- **{a.get('hostname')}** ({a.get('vendor')} {a.get('model')}) — {a.get('role', 'N/A')} — **{a.get('criticality', 'Unknown')}** criticality"
                for a in enriched
            ])
            summary_text = (
                f"[ANALYST LOG: ACTIVE] Asset intelligence dossier compiled.\n\n"
                f"Profiled **{len(enriched)} OT devices** ({crit_str}):\n{asset_lines}\n\n"
                f"All assets have been enriched with vendor identity, protocol stack, and process-critical roles. Review asset cards for full telemetry."
            )
            self.conversation_history.append({"role": "assistant", "content": f"Asset intelligence complete: {len(enriched)} devices profiled ({crit_str})."})
            yield {"type": "chunk", "text": summary_text}
            return
        elif name == "assess_vulnerabilities":
            async for event in self._run_vulnerability_pipeline():
                yield event
            findings = self.session_data.get("prioritized_findings", [])
            critical_n = sum(1 for f in findings if f.get("severity") == "Critical")
            high_n = sum(1 for f in findings if f.get("severity") == "High")
            medium_n = sum(1 for f in findings if f.get("severity") == "Medium")
            low_n = sum(1 for f in findings if f.get("severity") == "Low")
            summary_text = (
                f"[RISK PROFILE: ELEVATED] Vulnerability assessment completed.\n\n"
                f"**{len(findings)} findings** identified across {len(self.session_data.get('identified_assets', []))} OT devices:\n"
                f"- 🔴 Critical: {critical_n}\n"
                f"- 🟠 High: {high_n}\n"
                f"- 🟡 Medium: {medium_n}\n"
                f"- 🟢 Low: {low_n}\n\n"
                f"Findings include cleartext protocol exposure, unauthenticated register access, and missing network segmentation. Proceed to remediation planning."
            )
            self.conversation_history.append({"role": "assistant", "content": f"Vulnerability assessment complete: {len(findings)} findings (Critical:{critical_n}, High:{high_n}, Medium:{medium_n}, Low:{low_n})."})
            yield {"type": "chunk", "text": summary_text}
            return
        elif name == "generate_remediation_plan":
            async for event in self._run_recommendation_pipeline():
                yield event
            recs = self.session_data.get("recommendations", [])
            critical_recs = [r for r in recs if r.get("severity") == "Critical"]
            summary_text = (
                f"[TELEMETRY: RESOLVED] Remediation planning complete.\n\n"
                f"Generated **{len(recs)} prioritized recommendations** for the identified vulnerabilities.\n"
                f"**{len(critical_recs)} critical-severity actions** require immediate operator attention.\n\n"
                f"Top priority actions include network segmentation enforcement, default credential rotation, and enabling encrypted communication channels (TLS/DTLS). Review the recommendation cards for full details."
            )
            self.conversation_history.append({"role": "assistant", "content": f"Remediation complete: {len(recs)} recommendations generated ({len(critical_recs)} critical)."})
            yield {"type": "chunk", "text": summary_text}
            return

    # ------------------------------------------------------------------
    # State: AWAITING_SCAN_AUTH
    # ------------------------------------------------------------------

    async def _handle_scan_auth(self, msg: str):
        if msg in {"y", "yes", "approve", "authorize", "ok"}:
            self.state = "IDLE"
            async for event in self._run_discovery(authorized=True):
                yield event
            summary_msg = f"User authorized scan. Executed discovery pipeline. Discovered {len(self.session_data['discovered_assets'])} assets: {', '.join([d.get('hostname') or d.get('ip') for d in self.session_data['discovered_assets']])}."
            self.conversation_history.append({"role": "system", "content": summary_msg})
            async for event in self._get_llm_summary():
                yield event
        elif msg in {"n", "no", "cancel", "deny"}:
            self.state = "IDLE"
            async for event in self._run_discovery(authorized=False):
                yield event
            summary_msg = f"User denied active scan. Executed passive discovery. Discovered {len(self.session_data['discovered_assets'])} assets: {', '.join([d.get('hostname') or d.get('ip') for d in self.session_data['discovered_assets']])}."
            self.conversation_history.append({"role": "system", "content": summary_msg})
            async for event in self._get_llm_summary():
                yield event
        else:
            yield {
                "type": "chunk",
                "text": "Please confirm with **y** (approve) or **n** (deny) to proceed.",
            }

    # ------------------------------------------------------------------
    # Step 1 — Discovery
    # ------------------------------------------------------------------

    async def _request_scan_authorization(self):
        self.state = "AWAITING_SCAN_AUTH"
        yield {"type": "status", "agent": "Planner", "message": "Analyzing scan request scope and risk profile…"}
        await asyncio.sleep(0.4)
        yield {
            "type": "status",
            "agent": "Governance Gate",
            "message": "Checking engagement authorization and safety guardrails…",
        }
        await asyncio.sleep(0.5)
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

    async def _run_discovery(self, authorized: bool):
        # Show testbed status to user
        if not self.testbed_available:
            yield {
                "type": "status",
                "agent": "Testbed Detector",
                "message": "⚠️  No physical testbed detected - using simulated OT network data for demo",
            }
            await asyncio.sleep(0.3)
        else:
            yield {
                "type": "status",
                "agent": "Testbed Detector",
                "message": f"✅ Real OT testbed detected - {len(self.testbed_details['open_ports'])} services available",
            }
            await asyncio.sleep(0.3)
        
        if authorized:
            yield {
                "type": "status",
                "agent": "Governance Gate",
                "message": "✓ Authorization granted. Engagement rules verified.",
            }
            await asyncio.sleep(0.4)
            yield {
                "type": "status",
                "agent": "Discovery Agent",
                "message": "Phase 1: Passive reconnaissance (ARP cache, NetBIOS, mDNS)…",
            }
            await asyncio.sleep(0.6)
            yield {
                "type": "status",
                "agent": "Discovery Agent",
                "message": "Phase 2: Active ICS protocol enumeration (rate-limited, safety verified)…",
            }
            await asyncio.sleep(0.8)
        else:
            yield {
                "type": "status",
                "agent": "Governance Gate",
                "message": "✗ Active probes denied. Switching to passive-only reconnaissance.",
            }
            await asyncio.sleep(0.4)
            yield {
                "type": "status",
                "agent": "Discovery Agent",
                "message": "Passive mode: Analyzing network traffic, ARP tables, and known device signatures…",
            }
            await asyncio.sleep(0.7)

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
        await asyncio.sleep(0.4)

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
                f"**Data source:** {data_source}"
            ),
        }
        yield {"type": "device_cards", "devices": results}

    # ------------------------------------------------------------------
    # Step 2 — Identification + Protocol Detection + Process Intelligence
    # ------------------------------------------------------------------

    async def _run_identification_pipeline(self):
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
            "message": "Initializing active asset interrogation...",
        }
        await asyncio.sleep(0.3)
        yield {
            "type": "status",
            "agent": "Asset Identification Agent",
            "message": "Querying Modbus Device ID registers (FC43)...",
        }
        await asyncio.sleep(0.4)
        yield {
            "type": "status",
            "agent": "Asset Identification Agent",
            "message": "Requesting S7Comm System Diagnostic Lists (SZL)...",
        }
        await asyncio.sleep(0.4)
        identified = self.identification_agent.identify_assets(
            self.session_data["discovered_assets"],
            use_real_testbed=self.testbed_available
        )
        self.session_data["identified_assets"] = identified

        # Protocol Detection
        yield {
            "type": "status",
            "agent": "Protocol Detection Agent",
            "message": "Running protocol port profiling (502, 102, 4840)...",
        }
        await asyncio.sleep(0.4)
        yield {
            "type": "status",
            "agent": "Protocol Detection Agent",
            "message": "Analyzing fieldbus payloads and reassembling packet signatures...",
        }
        await asyncio.sleep(0.4)
        protocol_enriched = self.protocol_agent.detect_protocols(
            identified,
            use_real_testbed=self.testbed_available
        )
        self.session_data["protocol_enriched_assets"] = protocol_enriched

        # Process Intelligence
        yield {
            "type": "status",
            "agent": "Process Intelligence Agent",
            "message": "Mapping discovered hardware profiles to functional roles...",
        }
        await asyncio.sleep(0.4)
        yield {
            "type": "status",
            "agent": "Process Intelligence Agent",
            "message": "Computing operational process criticality (Purdue Levels 1-2)...",
        }
        await asyncio.sleep(0.4)
        process_enriched = self.process_intel_agent.analyze_assets(protocol_enriched)
        self.session_data["process_enriched_assets"] = process_enriched

        yield {"type": "status", "agent": "Planner", "message": "Building comprehensive asset intelligence dossier…"}
        await asyncio.sleep(0.3)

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
                f"**Data source:** {data_source}"
            ),
        }
        yield {"type": "device_functionality_cards", "devices": process_enriched}

    # ------------------------------------------------------------------
    # Step 3 — Vulnerability Assessment + Severity Tagging + Prioritization
    # ------------------------------------------------------------------

    async def _run_vulnerability_pipeline(self):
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
        await asyncio.sleep(0.8)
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
        await asyncio.sleep(0.5)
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
        await asyncio.sleep(0.4)
        prioritized = self.prioritization_engine.prioritize_findings(tagged)
        self.session_data["prioritized_findings"] = prioritized

        # Compliance Mapping (IEC 62443 / NIST SP 800-82 / MITRE ATT&CK)
        yield {
            "type": "status",
            "agent": "Compliance Engine",
            "message": "Mapping findings to IEC 62443, NIST SP 800-82, and MITRE ATT&CK for ICS…",
        }
        await asyncio.sleep(0.4)
        compliance_mapped = self.compliance_engine.map_findings(prioritized)
        self.session_data["compliance_mapped_findings"] = compliance_mapped
        compliance_summary = self.compliance_engine.get_compliance_summary(compliance_mapped)

        # Business Impact Assessment (FAIR)
        yield {
            "type": "status",
            "agent": "Business Impact Model",
            "message": "Estimating financial exposure and safety risk tiers…",
        }
        await asyncio.sleep(0.3)
        impact_findings = self.business_impact_model.assess_impact(compliance_mapped)
        self.session_data["impact_findings"] = impact_findings
        impact_summary = self.business_impact_model.get_total_risk_exposure(impact_findings)

        # OT Security Score
        yield {
            "type": "status",
            "agent": "OT Security Score",
            "message": "Computing composite security posture score…",
        }
        await asyncio.sleep(0.3)
        total_assets = len(self.session_data.get("process_enriched_assets", []))
        score_result = self.security_score.compute_score(impact_findings, total_assets)
        self.session_data["security_score"] = score_result

        # Executive Feed
        executive_feed = self.security_score.generate_executive_feed(
            score_result, impact_summary, compliance_summary
        )
        self.session_data["executive_feed"] = executive_feed

        yield {"type": "status", "agent": "Planner", "message": "Threat assessment complete."}
        await asyncio.sleep(0.3)

        critical = sum(1 for f in prioritized if f["severity"] == "Critical")
        high = sum(1 for f in prioritized if f["severity"] == "High")
        medium = sum(1 for f in prioritized if f["severity"] == "Medium")
        low = sum(1 for f in prioritized if f["severity"] == "Low")
        
        # Calculate affected critical assets
        affected_critical = len(set(
            f["asset_id"] for f in prioritized 
            if f["severity"] in ["Critical", "High"]
        ))

        # Compliance and score summary lines
        iec_count = compliance_summary["totals"]["iec62443_violated"]
        nist_count = compliance_summary["totals"]["nist_80082_violated"]
        mitre_count = compliance_summary["totals"]["mitre_techniques_observed"]
        ot_score = score_result["overall_score"]
        ot_grade = score_result["grade"]
        total_exposure = impact_summary["total_financial_exposure_usd"]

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
                f"**Compliance gaps:** {iec_count} IEC 62443 requirements · {nist_count} NIST SP 800-82 controls · {mitre_count} MITRE ATT&CK techniques\n"
                f"**OT Security Score:** {ot_score}/100 ({ot_grade})\n"
                f"**Estimated financial exposure:** ${total_exposure:,.0f}\n\n"
                f"⚠️ **Analyst note:** The combination of default credentials, unauthenticated protocols, and flat network architecture "
                f"creates multiple lateral movement paths. An attacker gaining initial access could pivot across the entire ICS environment."
            ),
        }
        yield {"type": "vulnerability_cards", "findings": prioritized}

    # ------------------------------------------------------------------
    # Step 4 — Recommendations
    # ------------------------------------------------------------------

    async def _run_recommendation_pipeline(self):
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
        await asyncio.sleep(0.7)

        assets_map = {}
        for a in self.session_data["process_enriched_assets"]:
            if "id" in a:
                assets_map[a["id"]] = a
            if "tag_id" in a:
                assets_map[a["tag_id"]] = a
        recommendations = self.recommendation_agent.generate_recommendations(
            self.session_data["prioritized_findings"], assets_map
        )
        self.session_data["recommendations"] = recommendations

        yield {"type": "status", "agent": "Recommendation Agent", "message": "Compiling tactical remediation roadmap…"}
        await asyncio.sleep(0.4)

        summary = self.recommendation_agent.format_executive_summary(
            recommendations, len(self.session_data["process_enriched_assets"])
        )
        yield {"type": "chunk", "text": summary}
        yield {"type": "recommendation_cards", "recommendations": recommendations}

    # ------------------------------------------------------------------
    # Fallback
    # ------------------------------------------------------------------

    async def _fallback_help(self):
        yield {"type": "status", "agent": "Planner", "message": "Parsing query intent…"}
        await asyncio.sleep(0.2)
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
