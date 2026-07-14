# Implementation Plan: LLM Optimization

## Overview

This implementation plan optimizes the Vajra-OT LLM integration to reduce tool routing response times from ~10-15 seconds to <2 seconds while adding brief user-facing responses. The plan follows a phased approach: first implement the optimized Tool Router, then add property-based testing, and finally integrate with the existing Planner.

## Tasks

- [x] 1. Create Tool Router data models and core logic
  - [x] 1.1 Define ToolRouterRequest and ToolRouterResponse dataclasses
    - Create Python dataclasses in `orchestration/tool_router.py`
    - Include validation methods (is_valid_tool, should_reject)
    - _Requirements: 2.1, 2.3_

  - [x] 1.2 Implement optimized system prompt generator
    - Function that generates <500 token prompts from session state
    - Include only essential counts (discovered, identified, findings, recommendations)
    - Add examples and rules for tool classification
    - _Requirements: 1.2, 2.1, 2.2_

  - [x] 1.3 Write property test for system prompt token limit
    - **Property 2: System prompt token limit**
    - **Validates: Requirements 1.2**

  - [x] 1.4 Implement LLM-based Tool Router
    - Single-model call (vajra-analyst-lite only, no fallback)
    - Parse JSON response with tool, error, and response fields
    - Handle malformed JSON with regex fallback
    - _Requirements: 1.5, 2.1, 2.3_

  - [x] 1.5 Write property test for single model attempt
    - **Property 5: Single model attempt**
    - **Validates: Requirements 1.5**

  - [x] 1.6 Write property test for structured output
    - **Property 6: Structured tool selection output**
    - **Validates: Requirements 2.1, 2.2, 2.3**

- [x] 2. Implement keyword-based offline router
  - [x] 2.1 Define keyword pattern dictionaries
    - Create KEYWORD_PATTERNS and REJECTION_PATTERNS with responses
    - Include tool names, patterns, and user-facing messages
    - _Requirements: 3.1, 6.1, 6.2, 6.3_

  - [x] 2.2 Implement pattern matching logic
    - Normalize queries, check security violations first
    - Match tool patterns, return appropriate responses
    - _Requirements: 3.1, 3.4_

  - [x] 2.3 Write property test for offline keyword routing
    - **Property 8: Offline mode keyword routing**
    - **Validates: Requirements 3.1**

  - [x] 2.4 Write unit tests for keyword patterns
    - Test specific keyword matches ("scan" → discover_assets)
    - Test security violation detection
    - Test out-of-scope detection
    - _Requirements: 3.1, 6.1, 6.2, 6.3_

- [x] 3. Add conversation history management
  - [x] 3.1 Implement history trimming function
    - Keep only last 2 user-assistant message pairs
    - Preserve session state separately
    - _Requirements: 1.3, 3.5_

  - [x] 3.2 Write property test for history trimming
    - **Property 3: Conversation history trimming**
    - **Validates: Requirements 1.3**

  - [x] 3.3 Write property test for state preservation
    - **Property 10: State preservation across mode switches**
    - **Validates: Requirements 3.5**

- [x] 4. Integrate Tool Router with Planner
  - [x] 4.1 Update Planner to use new Tool Router
    - Replace existing LLM chat logic with Tool Router calls
    - Pass minimal context (counts only, not full session data)
    - Use Tool Router response messages for user feedback
    - _Requirements: 1.1, 1.2, 2.1_

  - [x] 4.2 Add mode indicators to WebSocket events
    - Include "mode": "llm" | "offline" in all events
    - Include "data_source": "real" | "simulated" in device/finding cards
    - _Requirements: 3.3, 4.1, 4.2, 4.4_

  - [x] 4.3 Write property test for mode indicators
    - **Property 9: Mode indicator presence**
    - **Validates: Requirements 3.3**

  - [x] 4.4 Write property test for data source indicators
    - **Property 11: Data source indicator accuracy**
    - **Validates: Requirements 4.1, 4.2, 4.4**

  - [x] 4.5 Update error handling to use keyword fallback
    - LLM timeout → fall back to keyword router
    - LLM unavailable → fall back to keyword router
    - Log all fallback events with details
    - _Requirements: 3.1_

- [x] 5. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 6. Add security filtering and error handling
  - [x] 6.1 Implement comprehensive rejection logic in Tool Router
    - Detect password/secret requests → security_violation
    - Detect privilege escalation → security_violation
    - Detect out-of-scope queries → out_of_scope
    - Return appropriate error messages
    - _Requirements: 6.1, 6.2, 6.3_

  - [ ] 6.2 Write property test for query rejection
    - **Property 13: Comprehensive query rejection**
    - **Validates: Requirements 6.1, 6.2, 6.3**

  - [x] 6.3 Implement general security question handling
    - Detect knowledge questions vs action requests
    - Return null tool for knowledge questions
    - Provide brief technical responses
    - _Requirements: 6.4, 6.5_

  - [x] 6.4 Write property test for security question handling
    - **Property 14: General security question handling**
    - **Validates: Requirements 6.4**

  - [x] 6.5 Write property test for action vs knowledge classification
    - **Property 15: Action vs knowledge classification**
    - **Validates: Requirements 6.5**

- [x] 7. Add performance monitoring and optimization
  - [x] 7.1 Add response time tracking to Tool Router
    - Instrument LLM calls with timing
    - Log p95/p99 latencies
    - Track timeout frequency
    - _Requirements: 1.1_

  - [x] 7.2 Write property test for response time
    - **Property 1: Tool selection response time**
    - **Validates: Requirements 1.1**

  - [x] 7.3 Optimize LLM configuration for speed
    - Set num_predict=100, num_ctx=1024
    - Use temperature=0.0 for deterministic output
    - Add stop token after JSON closes
    - _Requirements: 1.1, 1.5_

  - [x] 7.4 Write property test for tool definition minimalism
    - **Property 4: Tool definition minimalism**
    - **Validates: Requirements 1.4**

- [x] 8. Add testbed integration enhancements
  - [x] 8.1 Update agents to pass testbed status in responses
    - Include data source in all device cards
    - Include data source in all finding cards
    - Add clear visual indicators (🟢 REAL / 🔴 MOCKED)
    - _Requirements: 4.1, 4.2, 4.4_

  - [x] 8.2 Write unit tests for testbed detection
    - Test detection when no ports open
    - Test detection when some ports open
    - Test detection when all ports open
    - _Requirements: 4.3, 4.5_

  - [x] 8.3 Add CVE mapping to vulnerability output
    - Map detected vulnerabilities to CVE database
    - Include CVE IDs in finding cards when available
    - _Requirements: 5.5_

  - [x] 8.4 Write property test for CVE mapping
    - **Property 12: CVE mapping completeness**
    - **Validates: Requirements 5.5**

- [x] 9. Final checkpoint - Integration testing
  - Ensure all tests pass, ask the user if questions arise.

- [x] 10. Update frontend for mode indicators
  - [ ] 10.1 Add mode status bar to UI
    - Display "🤖 LLM Mode" or "⌨️ Offline Mode"
    - Display "🟢 Real Testbed" or "🔴 Simulated Data"
    - Update in real-time based on WebSocket events
    - _Requirements: 3.3, 4.1, 4.2_

  - [x] 10.2 Add data source badges to cards
    - Show data source on device cards
    - Show data source on finding cards
    - Use consistent visual styling
    - _Requirements: 4.4_

## Notes

- All test tasks are now required and integrated with feature implementation
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties using Hypothesis framework
- Unit tests validate specific examples and edge cases
- The Tool Router is implemented as a new component within the Planner
- Existing agent logic remains unchanged - only the orchestration layer is modified
- Performance optimization focuses on reducing LLM context and using single-model inference
- All tests should be run after implementing each feature group to catch issues early
