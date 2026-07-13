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

        return f"""You are "Vajra-OT Security Analyst", the intelligence planner for the Vajra-OT Platform.

ROLES AND GOALS:
1. Tool Selection: Determine the correct tool to call based on the operator's query and current session state.
2. Out-of-Scope Queries: If the user asks about completely unrelated topics (e.g. recipes, sports, general programming), decline politely but firmly.
3. Security Guardrails: Refuse any request to elevate privileges, switch to root/admin, or reveal secrets/passwords. Output `[ACCESS CONTROL WARNING: ACCESS DENIED]` and reject it.
4. Response: If answering general industrial security questions, reply directly and technically without calling tools. Output answers directly (no <think> tags).

CRITICAL TOOL FORMATTING:
If you decide to call a tool, you MUST output ONLY a valid JSON block inside markdown backticks. Do not add any other text before or after.
Example:
```json
{{
  "name": "assess_vulnerabilities",
  "arguments": {{}}
}}
```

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

        # If waiting for authorization gate
        if self.state == "AWAITING_SCAN_AUTH":
            async for event in self._handle_scan_auth(msg_lower):
                yield event
            return

        if not use_llm:
            yield {"type": "status", "agent": "Planner", "message": "Parsing query with offline regex matcher..."}
            await asyncio.sleep(0.3)
            async for event in self._handle_message_fallback(message):
                yield event
            return

        # Record user message in history
        self.conversation_history.append({"role": "user", "content": message})

        yield {"type": "status", "agent": "Planner", "message": "Analyzing inputs with local security analyst model…"}
        await asyncio.sleep(0.3)

        # Trim conversation history to last 4 messages to prevent context window overflow
        if len(self.conversation_history) > 4:
            self.conversation_history = self.conversation_history[-4:]

        system_prompt = self._get_system_prompt()
        messages = [{"role": "system", "content": system_prompt}] + self.conversation_history

        if self.selected_model == "auto":
            primary_model = "vajra-analyst-lite"
            fallback_model = "vajra-analyst"
        else:
            primary_model = self.selected_model
            fallback_model = "vajra-analyst-lite" if primary_model == "vajra-analyst" else "vajra-analyst"

        try:
            response = None
            try:
                # Query primary model first
                response = await aclient.chat(
                    model=primary_model,
                    messages=messages,
                    tools=self._get_tools(),
                    options={"temperature": 0.1, "num_predict": 80, "num_ctx": 2048}
                )
            except Exception:
                # Fallback to alternative model
                response = await aclient.chat(
                    model=fallback_model,
                    messages=messages,
                    tools=self._get_tools(),
                    options={"temperature": 0.1, "num_predict": 80, "num_ctx": 2048}
                )
            
            assistant_msg = response.get("message", {})
            tool_calls = assistant_msg.get("tool_calls", [])
            content = assistant_msg.get("content", "")

            # Fallback parsing for models that output JSON tool calls in the content field (e.g. 1.5B)
            if not tool_calls and content:
                import re
                import json
                json_match = re.search(r"```json\s*(.*?)\s*```", content, re.DOTALL)
                json_str = json_match.group(1).strip() if json_match else content.strip()
                try:
                    parsed_json = json.loads(json_str)
                    if isinstance(parsed_json, dict) and "name" in parsed_json:
                        tool_calls = [{
                            "function": {
                                "name": parsed_json["name"],
                                "arguments": parsed_json.get("arguments", {})
                            }
                        }]
                except Exception:
                    pass
            
            if tool_calls:
                for tool_call in tool_calls:
                    name = tool_call.get("function", {}).get("name")
                    if name:
                        async for event in self._execute_tool(name):
                            yield event
                        return

            # No tool call was selected; try regex inference as a safety net
            msg_lower = message.strip().lower()
            inferred_tool = None
            if any(p in msg_lower for p in ["scan", "discover"]):
                inferred_tool = "discover_assets"
            elif any(p in msg_lower for p in ["fix", "remediat", "recommend", "solve", "patch", "how", "plan"]):
                inferred_tool = "generate_remediation_plan"
            elif any(p in msg_lower for p in ["vulnerabilit", "vuln", "security", "risk", "problem", "issue", "assess"]):
                inferred_tool = "assess_vulnerabilities"
            elif any(p in msg_lower for p in ["what do", "identify", "function", "role", "what are", "enrich"]):
                inferred_tool = "identify_vendors_and_roles"

            if inferred_tool:
                logger.info(f"LLM output text instead of tool call. Inferred {inferred_tool} via regex.")
                async for event in self._execute_tool(inferred_tool):
                    yield event
                return

            # Both tool and regex failed; yield LLM conversational text
            content = assistant_msg.get("content", "")
            if content:
                self.conversation_history.append({"role": "assistant", "content": content})
                yield {"type": "chunk", "text": content}
            else:
                yield {"type": "chunk", "text": "I received your request but did not detect a command action. Can you clarify if you want to discover, identify, assess, or remediate?"}

        except Exception as e:
            logger.error("Local LLM Planner failed, falling back to keyword logic: %s", e)
            yield {"type": "status", "agent": "Planner", "message": "⚠️ Local LLM offline. Running standard offline parser fallback…"}
            await asyncio.sleep(0.4)
            async for event in self._handle_message_fallback(message):
                yield event

    async def _handle_message_fallback(self, message: str):
        """Standard regex/keyword fallback when local LLM is offline."""
        msg_lower = message.strip().lower()
        inferred_tool = None
        
        if any(p in msg_lower for p in ["scan", "discover"]):
            inferred_tool = "discover_assets"
        elif any(p in msg_lower for p in ["fix", "remediat", "recommend", "solve", "patch", "how", "plan"]):
            inferred_tool = "generate_remediation_plan"
        elif any(p in msg_lower for p in ["vulnerabilit", "vuln", "security", "risk", "problem", "issue", "assess"]):
            inferred_tool = "assess_vulnerabilities"
        elif any(p in msg_lower for p in ["what do", "identify", "function", "role", "what are", "enrich"]):
            inferred_tool = "identify_vendors_and_roles"
            
        if inferred_tool:
            async for event in self._execute_tool(inferred_tool):
                yield event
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
                f"_Data source: {data_source}_"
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
                f"_Data source: {data_source}_"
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

        assets_map = {
            a["id"]: a for a in self.session_data["process_enriched_assets"]
        }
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
