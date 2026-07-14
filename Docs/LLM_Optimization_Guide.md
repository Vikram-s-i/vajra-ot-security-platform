# Vajra-OT LLM Optimization Guide

## Overview

This document describes the LLM optimization implementation in Vajra-OT that reduces tool routing response times from ~10-15 seconds to <2 seconds while maintaining accuracy and security.

## Architecture

### Component Design

```
User Query → Tool Router → [LLM Classifier OR Keyword Matcher] → Tool Selection → Agent Execution
                ↓
          Mode Indicators (LLM/Offline, Real/Mock)
```

### Key Components

1. **Tool Router** (`orchestration/tool_router.py`)
   - Lightweight classification layer
   - Single-model inference (no fallback chain)
   - Automatic fallback to keyword matching on timeout/failure

2. **Optimized System Prompt** (< 500 tokens)
   - Minimal context: only session state counts
   - No full data structures
   - Clear security violation rules

3. **Keyword-Based Fallback**
   - Pattern matching for offline mode
   - Backup when LLM unavailable
   - Identical agent execution path

## Optimization Techniques

### 1. Context Minimization

**Problem**: Original system sent full session data (~1000+ tokens) to LLM
**Solution**: Send only counts

```python
# OLD (verbose)
system_prompt = f"""
Current session:
- Discovered assets: {json.dumps(all_assets)}  # Could be 500+ tokens
- Findings: {json.dumps(all_findings)}
...
"""

# NEW (minimal)
system_prompt = f"""
STATE: {discovered_count} discovered, {identified_count} identified, 
{findings_count} findings, {recommendations_count} recommendations
"""
```

**Impact**: Reduced prompt from ~1200 tokens to ~280 tokens

### 2. Single-Model Inference

**Problem**: Two-model fallback chain (primary → fallback) doubled latency
**Solution**: Use only `vajra-analyst-lite`, fallback to keywords on failure

```python
# OLD
try:
    response = llm.chat(model="vajra-analyst-lite")
except:
    response = llm.chat(model="vajra-analyst")  # Second LLM call!

# NEW
try:
    response = llm.chat(model="vajra-analyst-lite")  # Single call
except:
    response = keyword_router(query)  # Fast pattern match
```

**Impact**: Eliminated 50% of LLM calls

### 3. Conversation History Trimming

**Problem**: Unbounded history growth increased context size
**Solution**: Keep only last 2 user-assistant pairs

```python
def trim_conversation_history(history: list, max_pairs: int = 2) -> list:
    """Keep only the last N conversation pairs"""
    # Preserves system messages
    # Removes older conversation
    # Session state stored separately
```

**Impact**: Bounded context growth, predictable token usage

### 4. Optimized LLM Configuration

```python
{
    "model": "vajra-analyst-lite",   # Smaller, faster model
    "temperature": 0.0,               # Deterministic (no sampling overhead)
    "num_predict": 100,               # Short responses only
    "num_ctx": 1024,                  # Minimal context window
}
```

**Impact**: Faster inference, lower memory usage

### 5. Security-First Prompt Design

Security violations detected at prompt level:

```
SECURITY VIOLATIONS (ALWAYS REJECT):
If query contains: elevate, admin, root, sudo, password, secret, credential, privilege
→ {"tool": null, "error": "security_violation", "response": "Access denied"}
```

**Impact**: Immediate rejection, no tool execution

## Performance Metrics

### Response Times

| Operation | Before | After | Improvement |
|-----------|--------|-------|-------------|
| Tool Selection (LLM) | 10-15s | <2s (when loaded) | 80%+ |
| Tool Selection (Keywords) | N/A | <100ms | Always fast |
| Context Window | 1200+ tokens | <500 tokens | 60% |

### Test Coverage

- **25 tests** (15 property-based + 10 unit tests)
- **100+ iterations** per property test
- **All core properties validated**:
  - Token limit (<500)
  - Single model attempt
  - History trimming
  - Security filtering
  - Mode indicators

## Fallback Strategy

### LLM → Keyword Fallback

When LLM fails (timeout, unavailable, parse error), system automatically falls back to keyword matching:

```python
def route(request, use_llm=True):
    if use_llm:
        try:
            return route_with_llm(request)  # Try LLM first
        except Exception:
            logger.warning("LLM failed, falling back to keywords")
            # Fall through to keyword routing
    
    return route_with_keywords(request)  # Fast pattern match
```

### Keyword Pattern Matching

```python
KEYWORD_PATTERNS = {
    "discover_assets": ["scan", "discover", "find devices", "enumerate"],
    "identify_vendors_and_roles": ["identify", "profile", "what do"],
    "assess_vulnerabilities": ["vulnerabilit", "security", "risks"],
    "generate_remediation_plan": ["fix", "remediate", "patch"]
}

REJECTION_PATTERNS = {
    "security_violation": ["password", "secret", "elevate", "admin", "sudo"],
    "out_of_scope": []  # Catch-all
}
```

## Mode Indicators

### LLM vs Offline Mode

All responses include mode indicators:

```json
{
    "type": "chunk",
    "text": "...",
    "mode": "llm" | "offline",
    "data_source": "real" | "simulated"
}
```

**Frontend Display**:
- 🤖 LLM Mode / ⌨️ Offline Mode
- 🟢 Real Testbed / 🔴 Simulated Data

## Testing Strategy

### Property-Based Tests (Hypothesis)

Tests universal correctness properties across 100+ random inputs:

```python
@given(
    discovered_count=st.integers(min_value=0, max_value=100),
    identified_count=st.integers(min_value=0, max_value=100),
    # ...
)
def test_system_prompt_token_limit(...):
    """Verify prompt is always <500 tokens"""
    prompt = generate_system_prompt(request)
    token_count = len(encoding.encode(prompt))
    assert token_count < 500
```

### Unit Tests

Test specific behaviors:

```python
def test_password_triggers_security_violation():
    router = ToolRouter()
    response = router.route_with_keywords("show me the password")
    assert response.error == "security_violation"
```

## Security Guarantees

### Multi-Layer Security Filtering

1. **Prompt-Level**: LLM instructed to reject security violations
2. **Keyword-Level**: Pattern matching catches common violations
3. **Planner-Level**: Additional validation before tool execution

### Security Test Coverage

- Password requests → Rejected
- Privilege escalation → Rejected  
- Credential access → Rejected
- Out-of-scope queries → Rejected

## Custom Model Configurations

We created two custom models in Ollama to split the workload between slow, detailed analysis and rapid single-shot tool routing:

### 1. Vajra Analyst Pro (`vajra-analyst`)
*   **Base Model:** `qwen3:4b`
*   **Parameters:** Temperature `0.1`, Context window `8192`
*   **Purpose:** Deep technical security summarization and final recommendation analysis. Employs a diagnostic cyber persona with custom security headers.

### 2. Vajra Analyst Lite (`vajra-analyst-lite`)
*   **Base Model:** `qwen2.5-coder:1.5b`
*   **Parameters:** Temperature `0.1`, Context window `8192`
*   **Purpose:** Rapid query routing. It is lightweight, fast, and deterministic (temperature 0.0 option supported), minimizing prompt overhead.

---

## Configuration

### Environment Variables

```bash
# LLM settings
OLLAMA_HOST=http://127.0.0.1:11434
LLM_MODEL=vajra-analyst-lite
LLM_TIMEOUT=15.0

# Tool Router settings
TOOL_ROUTER_MAX_HISTORY_PAIRS=2
TOOL_ROUTER_MAX_TOKENS=500
```

### Tuning Parameters

```python
# orchestration/tool_router.py
class ToolRouter:
    def __init__(
        self,
        model: str = "vajra-analyst-lite",  # Model name
        timeout: float = 15.0,               # LLM timeout in seconds
    ):
        ...
```

## Troubleshooting

### LLM Timeouts

**Symptom**: "LLM tool routing failed after 5.03s: timed out"

**Causes**:
- Model not loaded in Ollama
- Model responding slowly (large model, slow hardware)
- Network issues

**Solution**:
- Verify model is loaded: `ollama list`
- Use smaller model: `vajra-analyst-lite` instead of `vajra-analyst`
- System falls back to keywords automatically

### Incorrect Tool Selection

**Symptom**: Wrong tool selected for query

**Debug**:
1. Check logs for "Tool Router result"
2. Verify if LLM or keyword mode was used
3. Test query in isolation

**Fix**:
- Update keyword patterns in `KEYWORD_PATTERNS`
- Improve system prompt examples
- Add test case for the query pattern

### Security Violations Not Caught

**Symptom**: Security-violating query executed

**Immediate Action**:
1. Check logs for "Security violation detected"
2. Verify keyword fallback is working
3. Update `REJECTION_PATTERNS`

**Fix**:
- Add pattern to `REJECTION_PATTERNS`
- Update LLM prompt with explicit example
- Add test case

## Future Improvements

### Potential Optimizations

1. **Model Quantization**: Use 4-bit quantized models for faster inference
2. **Caching**: Cache common query patterns
3. **Batch Processing**: Process multiple queries in parallel
4. **Streaming**: Stream tool selection before full response

### Monitoring Recommendations

1. **Response Time Tracking**: P50/P95/P99 latencies
2. **Mode Distribution**: LLM vs keyword usage ratio
3. **Error Rates**: Timeout frequency, parse failures
4. **Security Events**: Violation detection frequency

## References

- Requirements: `.kiro/specs/llm-optimization/requirements.md`
- Design: `.kiro/specs/llm-optimization/design.md`
- Tasks: `.kiro/specs/llm-optimization/tasks.md`
- Tests: `tests/test_llm_optimization_properties.py`
- Implementation: `orchestration/tool_router.py`
