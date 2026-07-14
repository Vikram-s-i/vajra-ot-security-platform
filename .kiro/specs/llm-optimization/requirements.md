# Requirements Document

## Introduction

This document specifies requirements for optimizing the LLM integration in Vajra-OT to reduce response times and clarify the system's behavior in both LLM-enabled and offline modes. The system currently experiences high response times when using custom Qwen models for simple tool routing tasks.

## Glossary

- **Planner**: The orchestration component that handles user messages and coordinates agent execution
- **Tool_Router**: The LLM-based component responsible for mapping user queries to agent function calls
- **Agent**: Specialized component (Discovery, Vulnerability Assessment, etc.) that performs specific security analysis tasks
- **Testbed**: Physical or virtual OT/ICS environment with real PLCs and industrial protocols
- **Mock_Mode**: Fallback operation using simulated data when no real testbed is available
- **Offline_Mode**: System operation without LLM, using keyword-based routing

## Requirements

### Requirement 1: LLM Response Time Optimization

**User Story:** As a security analyst, I want the system to respond quickly to my queries, so that I can efficiently conduct OT security assessments without waiting for LLM processing.

#### Acceptance Criteria

1. WHEN a user sends a simple tool routing query, THE System SHALL respond within 2 seconds for tool selection
2. WHEN the LLM processes a request, THE System SHALL use minimal context (system prompt under 500 tokens)
3. WHEN conversation history exceeds 2 messages, THE System SHALL maintain only the last 2 user-assistant pairs
4. WHEN tool definitions are needed, THE System SHALL send only tool names and descriptions without full schemas
5. THE System SHALL attempt only one model without fallback for tool routing queries

### Requirement 2: Simplified Tool Routing

**User Story:** As a developer, I want the LLM to focus only on tool selection with brief responses, so that response times are minimized and the system is more maintainable.

#### Acceptance Criteria

1. THE Tool_Router SHALL determine only which tool to call based on user input
2. THE Tool_Router SHALL generate brief responses (under 30 words) for user feedback
3. THE Tool_Router SHALL output simple JSON with tool name and response message
4. WHEN the query is out-of-scope, THE Tool_Router SHALL return a specific "out_of_scope" indicator with explanation
5. WHEN the query requests secrets or elevation, THE Tool_Router SHALL return a specific "security_violation" indicator with denial message

### Requirement 3: Offline Mode Clarity

**User Story:** As a security analyst, I want to understand how the system behaves in offline mode, so that I know what data sources are being used.

#### Acceptance Criteria

1. WHEN offline mode is active, THE System SHALL use keyword pattern matching for tool routing
2. WHEN offline mode executes tools, THE System SHALL use the same agent functions as LLM mode
3. THE System SHALL display clear indicators when operating in offline vs LLM mode
4. THE System SHALL support basic tool execution with offline mode only
5. WHEN switching between modes, THE System SHALL maintain session state consistency

### Requirement 4: Testbed vs Mock Data Clarity

**User Story:** As a security analyst, I want to clearly understand whether findings come from real testbed analysis or mock data, so that I can trust the assessment results.

#### Acceptance Criteria

1. WHEN no testbed is detected, THE System SHALL use mock data and display "🔴 MOCKED MODE" indicators
2. WHEN a real testbed is detected, THE System SHALL use live data and display "🟢 REAL MODE" indicators
3. THE System SHALL check for testbed availability at session initialization only
4. WHEN displaying findings, THE System SHALL indicate the data source (real vs simulated)
5. THE System SHALL log testbed detection results for troubleshooting

### Requirement 5: Vulnerability Detection Integration

**User Story:** As a security analyst, I want vulnerabilities to be detected from real testbed data when available, so that assessments reflect actual security posture.

#### Acceptance Criteria

1. WHEN a real testbed is available, THE Vulnerability_Agent SHALL query actual PLC responses
2. WHEN no testbed is available, THE Vulnerability_Agent SHALL use planted vulnerabilities from mock data
3. THE Vulnerability_Agent SHALL detect default credentials via actual authentication attempts
4. THE Vulnerability_Agent SHALL detect missing authentication by testing write operations
5. THE Vulnerability_Agent SHALL map detected vulnerabilities to CVEs when applicable

### Requirement 6: Security Query Filtering

**User Story:** As a system administrator, I want the system to reject inappropriate queries, so that security boundaries are enforced.

#### Acceptance Criteria

1. WHEN a user requests passwords or secrets, THE System SHALL reject the query with security warning
2. WHEN a user requests privilege escalation, THE System SHALL reject the query with access denial
3. WHEN a user asks completely unrelated questions, THE System SHALL politely decline
4. THE System SHALL allow general ICS security questions without calling tools
5. THE System SHALL distinguish between security knowledge queries and action requests
