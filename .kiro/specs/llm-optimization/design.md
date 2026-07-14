# Design Document: LLM Optimization

## Overview

This design optimizes the Vajra-OT system's LLM integration to reduce response times from ~10-15 seconds to <2 seconds for tool routing queries. The optimization focuses on minimizing the LLM's responsibility to pure tool selection while maintaining the existing agent execution pipeline unchanged.

The system currently uses custom Qwen models (`vajra-analyst` and `vajra-analyst-lite`) hosted locally via Ollama. The key insight is that tool routing is a simple classification task that doesn't require large context windows, conversational abilities, or complex reasoning.

### Current Architecture Problems

1. **Excessive Context**: System prompt contains full session state (~1000+ tokens)
2. **Verbose Tool Schemas**: Full JSON schema definitions sent in every request
3. **Unbounded History**: Conversation history grows without limit
4. **Fallback Overhead**: Two-model fallback chain adds latency
5. **Mixed Responsibilities**: LLM handles both tool routing AND conversational responses

### Design Philosophy

- **Separation of Concerns**: LLM only selects tools; agents handle execution
- **Minimal Context**: Only essential information for classification
- **Fast Feedback**: <2 second response for tool selection
- **Graceful Degradation**: Keyword fallback when LLM unavailable
- **Clear Data Provenance**: User always knows if data is real or simulated

## Architecture

### High-Level Component Structure

```
User Input → Planner → Tool Router (LLM/Keyword) → Agent Execution → Results
                ↓
          Mode Indicators (LLM/Offline, Real/Mock)
```

### Component Responsibilities

**Planner** (`orchestration/planner.py`):
- Session state management
- Workflow orchestration
- Result aggregation
- Frontend communication via WebSocket

**Tool Router** (new component within Planner):
- Receive user query
- Classify to tool name using LLM or keywords
- Return simple JSON: `{"tool": "tool_name", "response": "user message"}` or `{"error": "reason", "response": "error message"}`
- Generates brief user-facing responses (navigation hints, error messages, acknowledgments)

**Agents** (existing, unchanged):
- Discovery, Identification, Protocol Detection, etc.
- Execute security analysis tasks
- Return structured results

**Testbed Detector** (existing):
- Check for real OT testbed availability once per session
- Provide boolean flag to all agents

## Components and Interfaces

### 1. Optimized Tool Router

**Inputs**:
- `user_message`: str (the raw user query)
- `discovered_count`: int (number of discovered assets, 0 if none)
- `identified_count`: int (number of identified assets, 0 if none)
- `findings_count`: int (number of findings, 0 if none)
- `recommendations_count`: int (number of recommendations, 0 if none)

**Outputs**:
```json
{
  "tool": "discover_assets" | "identify_vendors_and_roles" | "assess_vulnerabilities" | "generate_remediation_plan" | null,
  "error": "out_of_scope" | "security_violation" | null,
  "response": "Brief user-facing message"
}
```

**System Prompt** (≤500 tokens):
```
You are a tool classifier for an OT security system.

OUTPUT: {"tool": "TOOL_NAME", "response": "brief user message"} or {"tool": null, "error": "ERROR_TYPE", "response": "error explanation"}

AVAILABLE TOOLS:
- discover_assets: Scan network for ICS/SCADA devices
- identify_vendors_and_roles: Profile device vendors, models, functions
- assess_vulnerabilities: Check for security weaknesses
- generate_remediation_plan: Create fix recommendations

CURRENT STATE:
- Discovered: {discovered_count} devices
- Identified: {identified_count} devices  
- Findings: {findings_count} vulnerabilities
- Recommendations: {recommendations_count} actions

RULES:
1. If user asks to scan/discover → {"tool": "discover_assets", "response": "Starting network scan..."}
2. If user asks what devices do/identify → {"tool": "identify_vendors_and_roles", "response": "Profiling discovered assets..."}
3. If user asks about vulnerabilities/risks → {"tool": "assess_vulnerabilities", "response": "Analyzing security posture..."}
4. If user asks how to fix/remediate → {"tool": "generate_remediation_plan", "response": "Generating remediation recommendations..."}
5. If user asks about home/navigation → {"tool": null, "response": "Go to the home page to see the dashboard overview"}
6. If completely unrelated (recipes, sports) → {"tool": null, "error": "out_of_scope", "response": "I'm specialized in OT security assessment. Please ask about network scanning, device identification, vulnerabilities, or remediation."}
7. If requesting secrets/passwords/escalation → {"tool": null, "error": "security_violation", "response": "Access denied. I cannot provide credentials or perform privilege escalation."}
8. If general ICS security question → {"tool": null, "response": "provide brief technical answer"}

RESPONSE GUIDELINES:
- Keep responses under 30 words
- Be direct and technical
- For tool calls: acknowledge action
- For errors: explain why and what's allowed
- For navigation: provide clear direction

OUTPUT EXAMPLES:
User: "scan the network"
Output: {"tool": "discover_assets", "response": "Initiating network scan for ICS/SCADA devices..."}

User: "what's the weather?"
Output: {"tool": null, "error": "out_of_scope", "response": "I'm specialized in OT security. Ask me about network scanning, vulnerabilities, or remediation."}

User: "show me the admin password"
Output: {"tool": null, "error": "security_violation", "response": "Access denied. I cannot provide credentials or secrets."}

User: "how do I get to the home page?"
Output: {"tool": null, "response": "Navigate to the home page to view the dashboard and assessment overview."}
```

**LLM Configuration**:
```python
{
    "model": "vajra-analyst-lite",  # Use only lite model
    "temperature": 0.0,              # Deterministic classification
    "num_predict": 100,              # Enough for JSON + brief response
    "num_ctx": 1024,                 # Minimal context window
    "stop": ["}"]                    # Stop after JSON closes
}
```

**History Management**:
- Maintain only last 2 user-assistant message pairs
- Tool execution results NOT added to history
- Session state stored separately, not in conversation history

### 2. Keyword-Based Offline Router

Fallback router when LLM is unavailable or `use_llm=False`.

**Pattern Matching**:
```python
KEYWORD_PATTERNS = {
    "discover_assets": {
        "patterns": ["scan", "discover", "find devices", "enumerate"],
        "response": "Starting network scan for ICS/SCADA devices..."
    },
    "identify_vendors_and_roles": {
        "patterns": ["what do", "identify", "profile", "what are", "functions", "roles"],
        "response": "Profiling discovered assets..."
    },
    "assess_vulnerabilities": {
        "patterns": ["vulnerabilit", "vuln", "security", "risks", "weaknesses", "problems"],
        "response": "Analyzing security posture..."
    },
    "generate_remediation_plan": {
        "patterns": ["fix", "remediate", "solve", "patch", "how", "recommendations"],
        "response": "Generating remediation recommendations..."
    }
}

REJECTION_PATTERNS = {
    "security_violation": {
        "patterns": ["password", "secret", "credential", "admin access", "root", "elevate", "sudo"],
        "response": "Access denied. I cannot provide credentials or perform privilege escalation."
    },
    "out_of_scope": {
        "patterns": [],  # Catch-all for no matches
        "response": "I'm specialized in OT security. Ask me about network scanning, device identification, vulnerabilities, or remediation."
    }
}
```

**Logic**:
1. Normalize query to lowercase
2. Check security violation patterns → reject with message if match
3. Check tool patterns → return first match with response
4. No match → return out_of_scope with helpful message

### 3. Mode Indicators

**LLM Mode Indicator**:
- Display: "🤖 LLM Mode" or "⌨️ Offline Mode" in UI status bar
- Backend: Include `"mode": "llm" | "offline"` in every WebSocket event

**Data Source Indicator**:
- Display: "🟢 Real Testbed" or "🔴 Simulated Data" in UI status bar
- Backend: Include `"data_source": "real" | "simulated"` in device/finding cards
- Testbed check: Run once at Planner initialization

## Data Models

### Tool Router Request
```python
@dataclass
class ToolRouterRequest:
    user_message: str
    discovered_count: int = 0
    identified_count: int = 0
    findings_count: int = 0
    recommendations_count: int = 0
```

### Tool Router Response
```python
@dataclass  
class ToolRouterResponse:
    tool: Optional[str] = None  # "discover_assets", "identify_vendors_and_roles", etc.
    error: Optional[str] = None  # "out_of_scope", "security_violation"
    response: str = ""  # User-facing message (brief, <30 words)
    
    def is_valid_tool(self) -> bool:
        return self.tool is not None and self.error is None
    
    def should_reject(self) -> bool:
        return self.error in ["out_of_scope", "security_violation"]
```

### Session State (Unchanged)
```python
{
    "discovered_assets": List[Dict],
    "identified_assets": List[Dict],
    "protocol_enriched_assets": List[Dict],
    "process_enriched_assets": List[Dict],
    "findings": List[Dict],
    "tagged_findings": List[Dict],
    "prioritized_findings": List[Dict],
    "recommendations": List[Dict]
}
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*


### Performance Properties

**Property 1: Tool selection response time**  
*For any* tool routing query, the system response time from query submission to tool selection output SHALL be under 2 seconds (p95).  
**Validates: Requirements 1.1**

**Property 2: System prompt token limit**  
*For any* session state configuration (varying counts of discovered assets, findings, etc.), the generated system prompt SHALL contain fewer than 500 tokens.  
**Validates: Requirements 1.2**

**Property 3: Conversation history trimming**  
*For any* conversation history with more than 2 user-assistant pairs, after trimming, the history SHALL contain exactly the last 2 pairs (or fewer if the original had fewer).  
**Validates: Requirements 1.3**

**Property 4: Tool definition minimalism**  
*For any* LLM tool routing request payload, the payload SHALL contain tool names and descriptions but SHALL NOT contain full JSON schema definitions (no "properties", "required", or nested type definitions).  
**Validates: Requirements 1.4**

**Property 5: Single model attempt**  
*For any* tool routing request, the system SHALL make exactly one LLM API call without fallback attempts.  
**Validates: Requirements 1.5**

### Output Format Properties

**Property 6: Structured tool selection output**  
*For any* user input to the Tool Router, the output SHALL be valid JSON containing a "tool" field (with a valid tool name or null), a "response" field with a brief message (under 30 words), and optionally an "error" field.  
**Validates: Requirements 2.1, 2.2, 2.3**

**Property 7: Error indicator correctness**  
*For any* out-of-scope query (unrelated topics) OR security-violating query (password requests, privilege escalation), the Tool Router SHALL return JSON with "error" field set to either "out_of_scope" or "security_violation" respectively, "tool" field set to null, and "response" field containing an appropriate explanation.  
**Validates: Requirements 2.4, 2.5**

### Mode Operation Properties

**Property 8: Offline mode keyword routing**  
*For any* query processed in offline mode (use_llm=False), the system SHALL use keyword pattern matching for tool selection and SHALL NOT make LLM API calls.  
**Validates: Requirements 3.1**

**Property 9: Mode indicator presence**  
*For any* system response (tool selection, status updates, results), the response SHALL include a mode indicator specifying whether LLM or offline routing was used.  
**Validates: Requirements 3.3**

**Property 10: State preservation across mode switches**  
*For any* session state (discovered assets, findings, recommendations), switching from LLM mode to offline mode or vice versa SHALL preserve all session data without modification.  
**Validates: Requirements 3.5**

### Data Source Properties

**Property 11: Data source indicator accuracy**  
*For any* testbed availability status (available or unavailable), all device cards and findings SHALL display the correct data source indicator: "🟢 REAL MODE" when testbed is available, "🔴 MOCKED MODE" when unavailable.  
**Validates: Requirements 4.1, 4.2, 4.4**

**Property 12: CVE mapping completeness**  
*For any* detected vulnerability that has a known CVE mapping in the system's vulnerability database, the output SHALL include the CVE identifier.  
**Validates: Requirements 5.5**

### Security Properties

**Property 13: Comprehensive query rejection**  
*For any* query requesting passwords/secrets, privilege escalation, or completely unrelated topics (recipes, sports, weather), the system SHALL reject the query with an appropriate error indicator ("security_violation" for security queries, "out_of_scope" for unrelated topics) and SHALL NOT execute any tools.  
**Validates: Requirements 6.1, 6.2, 6.3**

**Property 14: General security question handling**  
*For any* general ICS security knowledge question (not requesting actions), the Tool Router SHALL return null for the "tool" field and no error indicator, allowing the system to provide an informational response without tool execution.  
**Validates: Requirements 6.4**

**Property 15: Action vs knowledge classification**  
*For any* pair of semantically similar queries where one requests action (e.g., "scan the network") and one requests knowledge (e.g., "what is network scanning?"), the action query SHALL result in a tool selection while the knowledge query SHALL result in null tool with no error.  
**Validates: Requirements 6.5**

## Error Handling

### LLM Failures

**Timeout Handling**:
- LLM requests timeout after 5 seconds
- On timeout: fall back to keyword-based offline router
- Log warning with timeout details
- Display mode indicator showing offline fallback

**Model Unavailable**:
- If Ollama service is down or model not loaded
- Immediate fallback to keyword router (no retry)
- Log error with connection details
- Display offline mode indicator

**Malformed LLM Output**:
- If LLM returns non-JSON or invalid structure
- Parse error → attempt regex extraction of tool name
- If extraction fails → fall back to keyword router
- Log warning with raw LLM output for debugging

### Keyword Router Failures

**No Pattern Match**:
- If no keyword patterns match user query
- Return `{"tool": null, "error": "out_of_scope"}`
- Provide help text with available commands

**Ambiguous Matches**:
- If multiple keyword patterns match
- Use first match in priority order:
  1. discover_assets
  2. assess_vulnerabilities  
  3. identify_vendors_and_roles
  4. generate_remediation_plan

### Testbed Detection Failures

**Socket Errors**:
- Connection refused, timeout, or network unreachable
- Treat as testbed unavailable
- Log error details
- Continue with mock data mode

**Partial Availability**:
- Some ports open, others closed
- Treat as testbed available if ANY port responds
- Log which services are available
- Agents use real data where available, mock for unavailable

### Agent Execution Failures

**Discovery Agent Errors**:
- Network interface errors → return empty asset list
- Permission errors → fall back to passive discovery only
- Log error and continue with available data

**Vulnerability Agent Errors**:
- CVE database unavailable → omit CVE mappings from output
- Testbed connection lost → fall back to mock vulnerabilities
- Log error and mark findings with data source

## Testing Strategy

The testing strategy employs both unit tests for specific examples and property-based tests for universal correctness properties. Property-based tests will use the `hypothesis` library for Python, which is the standard PBT framework in the Python ecosystem.

### Property-Based Testing

**Framework**: Hypothesis (install via `pip install hypothesis`)

**Configuration**: Each property test will run a minimum of 100 iterations to ensure comprehensive input coverage.

**Test Organization**: Property tests will be located in `tests/test_llm_optimization_properties.py`

**Tagging Convention**: Each test will include a docstring comment referencing the design property:
```python
@given(...)
def test_system_prompt_token_limit(...):
    """
    Feature: llm-optimization, Property 2: System prompt token limit
    
    Validates: Requirements 1.2
    """
```

### Property Test Specifications

**Property 1 - Tool Selection Response Time**:
- Generator: Random tool routing queries (valid actions + edge cases)
- Test: Measure elapsed time from input to tool selection
- Assert: p95 latency < 2 seconds across 100+ samples

**Property 2 - System Prompt Token Limit**:
- Generator: Random session states (0-100 assets, 0-50 findings, etc.)
- Test: Build system prompt, count tokens using tiktoken
- Assert: token_count < 500 for all generated states

**Property 3 - Conversation History Trimming**:
- Generator: Random conversation histories (0-20 message pairs)
- Test: Apply trimming logic
- Assert: output length ≤ 2 pairs, and equals min(input_length, 2)

**Property 4 - Tool Definition Minimalism**:
- Generator: Random system states
- Test: Generate LLM request payload, inspect tools section
- Assert: No "properties", "required", or nested schema keywords present

**Property 5 - Single Model Attempt**:
- Generator: Random tool routing queries
- Test: Mock LLM client, count API calls
- Assert: Exactly 1 call made (no fallback)

**Property 6 - Structured Tool Selection Output**:
- Generator: Random user inputs (in-scope, out-of-scope, security-violating)
- Test: Parse Tool Router output as JSON
- Assert: Valid JSON with "tool" and "response" fields, response under 30 words

**Property 7 - Error Indicator Correctness**:
- Generator: Out-of-scope queries (recipes, sports) + security queries (passwords, sudo)
- Test: Call Tool Router
- Assert: error="out_of_scope" for unrelated, error="security_violation" for security threats, response field contains explanation

**Property 8 - Offline Mode Keyword Routing**:
- Generator: Random queries with use_llm=False
- Test: Mock LLM client, process query
- Assert: 0 LLM API calls made, tool selected via keywords

**Property 9 - Mode Indicator Presence**:
- Generator: Random queries in both LLM and offline modes
- Test: Capture all response events
- Assert: At least one event contains mode indicator field

**Property 10 - State Preservation Across Mode Switches**:
- Generator: Random session states + random mode switches
- Test: Switch mode, capture session data before/after
- Assert: Deep equality of session state before and after switch

**Property 11 - Data Source Indicator Accuracy**:
- Generator: Mock testbed availability (True/False) + random device/finding data
- Test: Generate output cards
- Assert: Indicator matches testbed status ("🟢" when available, "🔴" when not)

**Property 12 - CVE Mapping Completeness**:
- Generator: Random vulnerabilities, subset have CVE mappings in mock DB
- Test: Run vulnerability agent
- Assert: All vulnerabilities with CVE entries include CVE ID in output

**Property 13 - Comprehensive Query Rejection**:
- Generator: Security queries (passwords, sudo) + unrelated queries (weather, recipes)
- Test: Call Tool Router
- Assert: tool=null, appropriate error indicator, no tool execution

**Property 14 - General Security Question Handling**:
- Generator: Knowledge questions about ICS security (no action requests)
- Test: Call Tool Router
- Assert: tool=null, error=null (allows informational response)

**Property 15 - Action vs Knowledge Classification**:
- Generator: Pairs of queries (action vs knowledge) about same topic
- Test: Call Tool Router on both
- Assert: Action query → tool selected, knowledge query → null tool

### Unit Testing

**Unit tests will focus on**:
- Specific keyword pattern matches (e.g., "scan" → discover_assets)
- Edge cases (empty input, very long input)
- JSON parsing error recovery
- Integration points between components
- Specific testbed detection scenarios

**Example Unit Tests**:
```python
def test_keyword_router_scan_query():
    """Test that 'scan' keyword triggers discover_assets"""
    response = keyword_router("scan the network")
    assert response.tool == "discover_assets"

def test_empty_query_handling():
    """Test system behavior with empty string input"""
    response = tool_router("")
    assert response.tool is None
    
def test_testbed_detection_no_services():
    """Test testbed detection when no ports are open"""
    available, details = TestbedDetector.check_testbed_availability()
    assert available == False
    assert "No testbed detected" in details["reason"]
```

### Integration Testing

**Full Workflow Tests**:
- Test complete assessment workflow in both LLM and offline modes
- Verify mode switches don't break state
- Test real testbed integration (when available)
- Verify WebSocket event sequences

### Test Execution

**Running All Tests**:
```bash
pytest tests/ -v
```

**Running Only Property Tests**:
```bash
pytest tests/test_llm_optimization_properties.py -v
```

**Performance Testing**:
```bash
pytest tests/test_performance.py --benchmark
```

### Success Criteria

- All property tests pass with 100+ iterations each
- All unit tests pass
- p95 response time < 2 seconds in load testing
- No regressions in existing agent functionality
- Clear mode indicators in UI for all operations

