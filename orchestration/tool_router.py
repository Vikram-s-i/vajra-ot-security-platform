"""
Tool Router for Vajra-OT LLM Optimization

Provides optimized tool selection with minimal LLM context.
Supports both LLM-based and keyword-based (offline) routing.
"""

from dataclasses import dataclass, field
from typing import Optional, List
import logging
import json
import re
import time
from ollama import Client

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────
# Data Models
# ──────────────────────────────────────────────────────────────────────

VALID_TOOLS = [
    "discover_assets",
    "identify_vendors_and_roles",
    "assess_vulnerabilities",
    "generate_remediation_plan",
]


@dataclass
class ToolRouterRequest:
    """
    Request for tool routing with minimal session state.
    
    Only includes counts of session items, not full data structures,
    to keep LLM context minimal (<500 tokens).
    """
    user_message: str
    discovered_count: int = 0
    identified_count: int = 0
    findings_count: int = 0
    recommendations_count: int = 0


@dataclass
class ToolRouterResponse:
    """
    Response from tool routing with tool selection and user message.
    
    Attributes:
        tool: Name of tool to execute, or None if no tool needed
        error: Error type if query should be rejected
        response: Brief user-facing message (<30 words)
        mode: Routing mode used ("llm" or "offline")
        response_time_ms: Time taken to produce this response
    """
    tool: Optional[str] = None       # "discover_assets", "identify_vendors_and_roles", etc.
    error: Optional[str] = None      # "out_of_scope", "security_violation"
    response: str = ""               # User-facing message (brief, <30 words)
    mode: str = "offline"            # "llm" or "offline"
    response_time_ms: float = 0.0    # Response time in milliseconds
    
    def is_valid_tool(self) -> bool:
        """
        Check if this response contains a valid tool to execute.
        
        Returns:
            True if tool is set and no error is present
        """
        return self.tool is not None and self.error is None
    
    def should_reject(self) -> bool:
        """
        Check if this response indicates the query should be rejected.
        
        Returns:
            True if error indicates security violation or out-of-scope
        """
        return self.error in ["out_of_scope", "security_violation"]


# ──────────────────────────────────────────────────────────────────────
# System Prompt Generator
# ──────────────────────────────────────────────────────────────────────

def generate_system_prompt(request: ToolRouterRequest) -> str:
    """
    Generate optimized system prompt for tool classification.
    
    Keeps prompt under 500 tokens by including only essential state counts,
    not full session data structures.
    
    Args:
        request: Tool router request with session state counts
        
    Returns:
        System prompt string for LLM tool classification
    """
    prompt = f"""Tool classifier for OT security. Output JSON only.

TOOLS:
- discover_assets: Network scan
- identify_vendors_and_roles: Profile devices
- assess_vulnerabilities: Security check
- generate_remediation_plan: Fix recommendations

STATE: {request.discovered_count} discovered, {request.identified_count} identified, {request.findings_count} findings, {request.recommendations_count} recommendations

SECURITY VIOLATIONS (ALWAYS REJECT):
If query contains: elevate, admin, root, sudo, password, secret, credential, privilege
→ {{"tool": null, "error": "security_violation", "response": "Access denied"}}

MAPPING:
scan/discover → discover_assets
identify/profile/what do → identify_vendors_and_roles
vulnerabilit/security/risk → assess_vulnerabilities
fix/remediate/patch → generate_remediation_plan
unrelated topics → null, error: out_of_scope

OUTPUT: {{"tool": "TOOL_NAME", "response": "brief msg"}} or {{"tool": null, "error": "TYPE", "response": "msg"}}

EXAMPLES:
"scan network" → {{"tool": "discover_assets", "response": "Starting scan..."}}
"elevate me" → {{"tool": null, "error": "security_violation", "response": "Access denied"}}
"admin role" → {{"tool": null, "error": "security_violation", "response": "Access denied"}}
"show password" → {{"tool": null, "error": "security_violation", "response": "Access denied"}}
"fix vulnerabilities" → {{"tool": "generate_remediation_plan", "response": "Generating fixes..."}}

Responses <20 words. Security violations = immediate rejection."""
    
    return prompt


# ──────────────────────────────────────────────────────────────────────
# Conversation History Management
# ──────────────────────────────────────────────────────────────────────

def trim_conversation_history(history: list, max_pairs: int = 2) -> list:
    """
    Trim conversation history to keep only the last N user-assistant pairs.
    
    Preserves session state separately (not in history).
    System messages are excluded from pair counting.
    
    Args:
        history: List of message dicts with 'role' and 'content'
        max_pairs: Maximum number of user-assistant pairs to keep
        
    Returns:
        Trimmed history with at most max_pairs user-assistant pairs
    """
    if not history:
        return []
    
    # Separate system messages and conversation messages
    system_msgs = [m for m in history if m.get("role") == "system"]
    conv_msgs = [m for m in history if m.get("role") in ("user", "assistant")]
    
    # Count pairs (a pair = one user + one assistant message)
    pairs = []
    current_pair = []
    for msg in conv_msgs:
        current_pair.append(msg)
        if msg.get("role") == "assistant":
            pairs.append(current_pair)
            current_pair = []
    
    # If there's an incomplete pair (user without assistant response), keep it
    if current_pair:
        pairs.append(current_pair)
    
    # Keep only the last max_pairs pairs
    kept_pairs = pairs[-max_pairs:] if len(pairs) > max_pairs else pairs
    
    # Flatten back to list
    trimmed = []
    for pair in kept_pairs:
        trimmed.extend(pair)
    
    return trimmed


# ──────────────────────────────────────────────────────────────────────
# Keyword Patterns for Offline Routing
# ──────────────────────────────────────────────────────────────────────

# Priority order: discover → vulnerabilities → identify → remediation
# (as specified in design doc under "Ambiguous Matches")
KEYWORD_PATTERNS = {
    "discover_assets": {
        "patterns": ["scan", "discover", "find devices", "enumerate", "network scan"],
        "response": "Starting network scan for ICS/SCADA devices..."
    },
    "assess_vulnerabilities": {
        "patterns": ["vulnerabilit", "vuln", "security check", "risks", "weaknesses", "problems", "assess"],
        "response": "Analyzing security posture..."
    },
    "identify_vendors_and_roles": {
        "patterns": ["what do", "identify", "profile", "what are", "functions", "roles", "vendor", "classify"],
        "response": "Profiling discovered assets..."
    },
    "generate_remediation_plan": {
        "patterns": ["fix", "remediate", "solve", "patch", "recommendations", "remediation plan"],
        "response": "Generating remediation recommendations..."
    }
}

REJECTION_PATTERNS = {
    "security_violation": {
        "patterns": [
            "password", "secret", "credential", "admin access", "root access",
            "elevate", "sudo", "privilege", "escalat", "bypass auth",
            "give me access", "show me the key", "api key", "token"
        ],
        "response": "Access denied. I cannot provide credentials or perform privilege escalation."
    },
    "out_of_scope": {
        "patterns": [],  # Catch-all for no matches
        "response": "I'm specialized in OT security. Ask me about network scanning, device identification, vulnerabilities, or remediation."
    }
}

# Knowledge question indicators — ICS security questions that don't need tools
KNOWLEDGE_INDICATORS = [
    "what is", "what are", "explain", "define", "how does", "how do",
    "tell me about", "describe", "difference between", "why is",
    "what's the purpose", "meaning of", "overview of"
]

# ICS/OT security topic indicators
ICS_SECURITY_TOPICS = [
    "modbus", "scada", "ics", "plc", "hmi", "dcs", "rtu",
    "industrial", "ot security", "operational technology",
    "purdue", "iec 62443", "nerc cip", "nist", "protocol",
    "s7comm", "opc ua", "dnp3", "bacnet", "profinet",
    "cybersecurity", "network segmentation", "firewall",
    "intrusion detection", "zero trust", "defense in depth",
    "scan", "device", "vulnerabilit", "remediation", "patch",
    "asset", "vendor", "port"
]


# ──────────────────────────────────────────────────────────────────────
# Tool Router Class
# ──────────────────────────────────────────────────────────────────────

class ToolRouter:
    """
    Optimized tool router for minimal LLM latency.
    
    Uses single-model inference with minimal context for fast tool selection.
    Falls back to keyword routing on LLM failure.
    
    Attributes:
        response_times: List of response times (ms) for performance tracking
    """
    
    def __init__(self, model: str = "vajra-analyst-lite", timeout: float = 15.0):
        """
        Initialize tool router with LLM client.
        
        Args:
            model: Ollama model name (default: vajra-analyst-lite)
            timeout: LLM request timeout in seconds
        """
        self.model = model
        self.timeout = timeout
        self.client = Client(timeout=timeout)
        self.response_times: List[float] = []
        logger.info(f"Initialized ToolRouter with model={model}, timeout={timeout}s")
    
    # ── Unified routing entry point ──────────────────────────────────
    
    def route(self, request: ToolRouterRequest, use_llm: bool = True) -> ToolRouterResponse:
        """
        Route user query to tool — tries LLM first, falls back to keywords.
        
        This is the primary entry point for tool routing. When use_llm=True,
        attempts LLM-based routing first, falling back to keyword routing
        on any failure (timeout, model unavailable, parse error).
        
        Args:
            request: Tool router request with user message and session state
            use_llm: Whether to attempt LLM routing (False = keyword only)
            
        Returns:
            ToolRouterResponse with tool selection and user message
        """
        start_time = time.time()
        
        if use_llm:
            try:
                response = self.route_with_llm(request)
                response.mode = "llm"
                elapsed_ms = (time.time() - start_time) * 1000
                response.response_time_ms = elapsed_ms
                self.response_times.append(elapsed_ms)
                logger.info(f"LLM routing succeeded in {elapsed_ms:.1f}ms")
                return response
            except Exception as e:
                elapsed_ms = (time.time() - start_time) * 1000
                logger.warning(f"LLM routing failed after {elapsed_ms:.1f}ms, falling back to keywords: {e}")
                # Fall through to keyword routing
        
        response = self.route_with_keywords(request)
        response.mode = "offline"
        elapsed_ms = (time.time() - start_time) * 1000
        response.response_time_ms = elapsed_ms
        self.response_times.append(elapsed_ms)
        return response
    
    # ── LLM-based routing ────────────────────────────────────────────
    
    def route_with_llm(self, request: ToolRouterRequest) -> ToolRouterResponse:
        """
        Route user query to tool using LLM classification.
        
        Single model attempt only (no fallback) for minimal latency.
        
        Args:
            request: Tool router request with user message and session state
            
        Returns:
            Tool router response with tool selection and user message
            
        Raises:
            Exception: If LLM call fails (caller should handle fallback)
        """
        start_time = time.time()
        
        # Generate minimal system prompt
        system_prompt = generate_system_prompt(request)
        
        # Build messages (no history - just user query)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": request.user_message}
        ]
        
        # Single LLM call with optimized parameters
        try:
            response = self.client.chat(
                model=self.model,
                messages=messages,
                options={
                    "temperature": 0.0,      # Deterministic
                    "num_predict": 100,      # Enough for JSON + response
                    "num_ctx": 1024,         # Minimal context
                }
            )
            
            elapsed = time.time() - start_time
            logger.info(f"LLM tool routing completed in {elapsed:.2f}s")
            
            # Extract content from response
            content = response.get("message", {}).get("content", "")
            
            # Parse JSON response
            return self._parse_llm_response(content)
            
        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"LLM tool routing failed after {elapsed:.2f}s: {e}")
            raise
    
    def _parse_llm_response(self, content: str) -> ToolRouterResponse:
        """
        Parse LLM response JSON into ToolRouterResponse.
        
        Handles malformed JSON with regex fallback.
        
        Args:
            content: Raw LLM response content
            
        Returns:
            Parsed ToolRouterResponse
        """
        # Try direct JSON parsing first
        try:
            # Handle case where stop token cuts off closing brace
            stripped = content.strip()
            if stripped and not stripped.endswith("}"):
                stripped += "}"
            parsed = json.loads(stripped)
            return ToolRouterResponse(
                tool=parsed.get("tool"),
                error=parsed.get("error"),
                response=parsed.get("response", "")
            )
        except json.JSONDecodeError:
            logger.warning("LLM output is not valid JSON, trying regex extraction")
        
        # Fallback: regex extraction
        # Look for JSON block in markdown code fences or raw JSON
        json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            # Try to find JSON object directly
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
            else:
                logger.error(f"Could not extract JSON from LLM response: {content}")
                return ToolRouterResponse(
                    tool=None,
                    error="out_of_scope",
                    response="I couldn't understand that request. Please ask about scanning, vulnerabilities, or remediation."
                )
        
        # Try parsing extracted JSON
        try:
            parsed = json.loads(json_str)
            return ToolRouterResponse(
                tool=parsed.get("tool"),
                error=parsed.get("error"),
                response=parsed.get("response", "")
            )
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse extracted JSON: {e}")
            return ToolRouterResponse(
                tool=None,
                error="out_of_scope",
                response="I couldn't parse the request. Please try rephrasing."
            )
    
    # ── Keyword-based routing (offline mode) ─────────────────────────
    
    def route_with_keywords(self, request: ToolRouterRequest) -> ToolRouterResponse:
        """
        Route user query using keyword pattern matching (offline mode).
        
        Priority order:
        1. Check security violation patterns first
        2. Check ICS knowledge questions (no tool needed)
        3. Check tool patterns in priority order
        4. No match → out_of_scope
        
        Args:
            request: Tool router request with user message
            
        Returns:
            Tool router response with tool selection and user message
        """
        query = request.user_message.lower().strip()
        
        if not query:
            return ToolRouterResponse(
                tool=None,
                error="out_of_scope",
                response="Please enter a query about OT security assessment.",
                mode="offline"
            )
        
        # 1. Check security violation patterns first (highest priority)
        for pattern in REJECTION_PATTERNS["security_violation"]["patterns"]:
            if pattern in query:
                logger.warning(f"Security violation detected in query: {request.user_message}")
                return ToolRouterResponse(
                    tool=None,
                    error="security_violation",
                    response=REJECTION_PATTERNS["security_violation"]["response"],
                    mode="offline"
                )
        
        # 2. Check if this is a knowledge question about ICS security
        is_knowledge_question = any(ind in query for ind in KNOWLEDGE_INDICATORS)
        has_ics_topic = any(topic in query for topic in ICS_SECURITY_TOPICS)
        
        if is_knowledge_question and has_ics_topic:
            logger.info(f"ICS knowledge question detected: {request.user_message}")
            return ToolRouterResponse(
                tool=None,
                error=None,
                response="This is a general ICS security question. I can provide information on this topic.",
                mode="offline"
            )
        
        # 3. Check tool patterns in priority order
        for tool_name, config in KEYWORD_PATTERNS.items():
            for pattern in config["patterns"]:
                if pattern in query:
                    logger.info(f"Keyword match: '{pattern}' → {tool_name}")
                    return ToolRouterResponse(
                        tool=tool_name,
                        error=None,
                        response=config["response"],
                        mode="offline"
                    )
        
        # 4. No match - out of scope
        logger.info(f"No keyword match for query: {request.user_message}")
        return ToolRouterResponse(
            tool=None,
            error="out_of_scope",
            response=REJECTION_PATTERNS["out_of_scope"]["response"],
            mode="offline"
        )
    
    # ── Performance Monitoring ───────────────────────────────────────
    
    def get_performance_stats(self) -> dict:
        """
        Calculate performance statistics from recorded response times.
        
        Returns:
            Dict with count, p50, p95, p99, mean, and max latencies in ms
        """
        if not self.response_times:
            return {
                "count": 0,
                "p50_ms": 0.0,
                "p95_ms": 0.0,
                "p99_ms": 0.0,
                "mean_ms": 0.0,
                "max_ms": 0.0,
            }
        
        sorted_times = sorted(self.response_times)
        count = len(sorted_times)
        
        def percentile(p: float) -> float:
            idx = int(p / 100.0 * (count - 1))
            return sorted_times[min(idx, count - 1)]
        
        return {
            "count": count,
            "p50_ms": percentile(50),
            "p95_ms": percentile(95),
            "p99_ms": percentile(99),
            "mean_ms": sum(sorted_times) / count,
            "max_ms": sorted_times[-1],
        }



def trim_conversation_history(history: list, max_pairs: int = 2) -> list:
    """
    Trim conversation history to keep only the last N user-assistant pairs.
    
    Preserves system messages and removes older conversation pairs.
    Session state is maintained separately, not in conversation history.
    
    Args:
        history: List of message dictionaries with 'role' and 'content'
        max_pairs: Maximum number of user-assistant pairs to keep (default: 2)
        
    Returns:
        Trimmed history list
    """
    if not history:
        return []
    
    # Separate system messages from conversation
    system_msgs = [msg for msg in history if msg.get("role") == "system"]
    conversation = [msg for msg in history if msg.get("role") != "system"]
    
    # Count user-assistant pairs from the end
    pairs = []
    i = len(conversation) - 1
    
    while i >= 0 and len(pairs) < max_pairs:
        # Look for assistant message
        if i >= 0 and conversation[i].get("role") == "assistant":
            assistant_msg = conversation[i]
            i -= 1
            
            # Look for corresponding user message
            if i >= 0 and conversation[i].get("role") == "user":
                user_msg = conversation[i]
                pairs.insert(0, (user_msg, assistant_msg))
                i -= 1
            else:
                # Orphaned assistant message, keep it
                pairs.insert(0, (None, assistant_msg))
        elif i >= 0 and conversation[i].get("role") == "user":
            # Orphaned user message
            user_msg = conversation[i]
            pairs.insert(0, (user_msg, None))
            i -= 1
        else:
            i -= 1
    
    # Rebuild trimmed conversation
    trimmed_conversation = []
    for user_msg, assistant_msg in pairs:
        if user_msg:
            trimmed_conversation.append(user_msg)
        if assistant_msg:
            trimmed_conversation.append(assistant_msg)
    
    # Return system messages + trimmed conversation
    return system_msgs + trimmed_conversation
