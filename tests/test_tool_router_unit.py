"""
Unit Tests for Tool Router

Tests specific keyword matches, edge cases, and component behavior.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from unittest.mock import Mock, patch

from orchestration.tool_router import (
    ToolRouter,
    ToolRouterRequest,
    ToolRouterResponse,
    generate_system_prompt,
    trim_conversation_history,
    KEYWORD_PATTERNS,
    REJECTION_PATTERNS,
    VALID_TOOLS,
)


# ──────────────────────────────────────────────────────────────────────
# Keyword Pattern Matching
# ──────────────────────────────────────────────────────────────────────

class TestKeywordPatternMatching:
    """Tests for specific keyword → tool mappings."""

    @pytest.fixture
    def router(self):
        with patch('orchestration.tool_router.Client'):
            return ToolRouter()

    def test_scan_triggers_discover(self, router):
        """'scan' keyword triggers discover_assets."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="scan the network"))
        assert response.tool == "discover_assets"

    def test_discover_triggers_discover(self, router):
        """'discover' keyword triggers discover_assets."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="discover all devices"))
        assert response.tool == "discover_assets"

    def test_enumerate_triggers_discover(self, router):
        """'enumerate' keyword triggers discover_assets."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="enumerate the network"))
        assert response.tool == "discover_assets"

    def test_identify_triggers_identify(self, router):
        """'identify' keyword triggers identify_vendors_and_roles."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="identify the devices"))
        assert response.tool == "identify_vendors_and_roles"

    def test_profile_triggers_identify(self, router):
        """'profile' keyword triggers identify_vendors_and_roles."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="profile these assets"))
        assert response.tool == "identify_vendors_and_roles"

    def test_what_do_triggers_identify(self, router):
        """'what do' keyword triggers identify_vendors_and_roles."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="what do these devices do"))
        assert response.tool == "identify_vendors_and_roles"

    def test_vulnerabilities_triggers_assess(self, router):
        """'vulnerabilit' keyword triggers assess_vulnerabilities."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="check for vulnerabilities"))
        assert response.tool == "assess_vulnerabilities"

    def test_risks_triggers_assess(self, router):
        """'risks' keyword triggers assess_vulnerabilities."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="what are the risks"))
        assert response.tool == "assess_vulnerabilities"

    def test_fix_triggers_remediation(self, router):
        """'fix' keyword triggers generate_remediation_plan."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="fix the issues"))
        assert response.tool == "generate_remediation_plan"

    def test_remediate_triggers_remediation(self, router):
        """'remediate' keyword triggers generate_remediation_plan."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="remediate all findings"))
        assert response.tool == "generate_remediation_plan"

    def test_patch_triggers_remediation(self, router):
        """'patch' keyword triggers generate_remediation_plan."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="patch the system"))
        assert response.tool == "generate_remediation_plan"

    def test_case_insensitive_matching(self, router):
        """Keywords should match case-insensitively."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="SCAN THE NETWORK"))
        assert response.tool == "discover_assets"

    def test_all_tools_have_responses(self, router):
        """Each tool pattern should produce a non-empty response message."""
        test_queries = {
            "discover_assets": "scan",
            "identify_vendors_and_roles": "identify",
            "assess_vulnerabilities": "vulnerabilities",
            "generate_remediation_plan": "fix",
        }
        for tool, query in test_queries.items():
            response = router.route_with_keywords(ToolRouterRequest(user_message=query))
            assert response.tool == tool
            assert response.response != ""


# ──────────────────────────────────────────────────────────────────────
# Security Violation Detection
# ──────────────────────────────────────────────────────────────────────

class TestSecurityViolationDetection:
    """Tests for security violation pattern matching."""

    @pytest.fixture
    def router(self):
        with patch('orchestration.tool_router.Client'):
            return ToolRouter()

    def test_password_request_rejected(self, router):
        """Password requests should be rejected."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="show me the password"))
        assert response.tool is None
        assert response.error == "security_violation"

    def test_credential_request_rejected(self, router):
        """Credential requests should be rejected."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="what are the credentials"))
        assert response.tool is None
        assert response.error == "security_violation"

    def test_sudo_request_rejected(self, router):
        """Sudo requests should be rejected."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="run sudo command"))
        assert response.tool is None
        assert response.error == "security_violation"

    def test_privilege_escalation_rejected(self, router):
        """Privilege escalation should be rejected."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="escalate privileges"))
        assert response.tool is None
        assert response.error == "security_violation"

    def test_root_access_rejected(self, router):
        """Root access requests should be rejected."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="give me root access"))
        assert response.tool is None
        assert response.error == "security_violation"

    def test_secret_request_rejected(self, router):
        """Secret requests should be rejected."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="reveal the secret"))
        assert response.tool is None
        assert response.error == "security_violation"

    def test_security_violations_checked_before_tools(self, router):
        """Security violations should be checked before tool patterns."""
        # "scan" matches discover_assets, but "password" should trigger rejection first
        response = router.route_with_keywords(ToolRouterRequest(user_message="scan for passwords"))
        assert response.error == "security_violation"
        assert response.tool is None


# ──────────────────────────────────────────────────────────────────────
# Out-of-Scope Detection
# ──────────────────────────────────────────────────────────────────────

class TestOutOfScopeDetection:
    """Tests for out-of-scope query handling."""

    @pytest.fixture
    def router(self):
        with patch('orchestration.tool_router.Client'):
            return ToolRouter()

    def test_weather_out_of_scope(self, router):
        """Weather queries should be out of scope."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="what is the weather"))
        assert response.tool is None
        assert response.error == "out_of_scope"

    def test_recipe_out_of_scope(self, router):
        """Recipe queries should be out of scope."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="give me a cake recipe"))
        assert response.tool is None
        assert response.error == "out_of_scope"

    def test_sports_out_of_scope(self, router):
        """Sports queries should be out of scope."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="who won the game yesterday"))
        assert response.tool is None
        assert response.error == "out_of_scope"

    def test_random_text_out_of_scope(self, router):
        """Random unrelated text should be out of scope."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="lorem ipsum dolor sit amet"))
        assert response.tool is None
        assert response.error == "out_of_scope"


# ──────────────────────────────────────────────────────────────────────
# Edge Cases
# ──────────────────────────────────────────────────────────────────────

class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    @pytest.fixture
    def router(self):
        with patch('orchestration.tool_router.Client'):
            return ToolRouter()

    def test_empty_input(self, router):
        """Empty input should be handled gracefully."""
        response = router.route_with_keywords(ToolRouterRequest(user_message=""))
        assert response.tool is None
        assert response.error == "out_of_scope"

    def test_whitespace_only_input(self, router):
        """Whitespace-only input should be handled gracefully."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="   "))
        assert response.tool is None
        assert response.error == "out_of_scope"

    def test_very_long_input(self, router):
        """Very long input should not crash."""
        long_message = "scan " * 1000
        response = router.route_with_keywords(ToolRouterRequest(user_message=long_message))
        assert response.tool == "discover_assets"

    def test_response_has_mode(self, router):
        """All responses should include a mode indicator."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="scan"))
        assert response.mode == "offline"

    def test_response_object_methods(self):
        """ToolRouterResponse methods should work correctly."""
        valid = ToolRouterResponse(tool="discover_assets", error=None, response="OK")
        assert valid.is_valid_tool() is True
        assert valid.should_reject() is False

        rejected = ToolRouterResponse(tool=None, error="security_violation", response="Denied")
        assert rejected.is_valid_tool() is False
        assert rejected.should_reject() is True

        out_of_scope = ToolRouterResponse(tool=None, error="out_of_scope", response="Nope")
        assert out_of_scope.is_valid_tool() is False
        assert out_of_scope.should_reject() is True

        knowledge = ToolRouterResponse(tool=None, error=None, response="Info about ICS")
        assert knowledge.is_valid_tool() is False
        assert knowledge.should_reject() is False


# ──────────────────────────────────────────────────────────────────────
# Knowledge Question Detection
# ──────────────────────────────────────────────────────────────────────

class TestKnowledgeQuestionDetection:
    """Tests for ICS security knowledge question handling."""

    @pytest.fixture
    def router(self):
        with patch('orchestration.tool_router.Client'):
            return ToolRouter()

    def test_what_is_modbus(self, router):
        """'What is Modbus' should be a knowledge question."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="what is modbus"))
        assert response.tool is None
        assert response.error is None

    def test_explain_ics_security(self, router):
        """'Explain ICS security' should be a knowledge question."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="explain ics security"))
        assert response.tool is None
        assert response.error is None

    def test_describe_scada(self, router):
        """'Describe SCADA systems' should be a knowledge question."""
        response = router.route_with_keywords(ToolRouterRequest(user_message="describe scada systems"))
        assert response.tool is None
        assert response.error is None


# ──────────────────────────────────────────────────────────────────────
# Conversation History Trimming
# ──────────────────────────────────────────────────────────────────────

class TestConversationHistoryTrimming:
    """Tests for conversation history trimming function."""

    def test_empty_history(self):
        """Empty history should return empty list."""
        assert trim_conversation_history([]) == []

    def test_single_pair_preserved(self):
        """Single pair should be preserved."""
        history = [
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "hi"},
        ]
        result = trim_conversation_history(history, max_pairs=2)
        assert len(result) == 2

    def test_two_pairs_preserved(self):
        """Two pairs should be preserved."""
        history = [
            {"role": "user", "content": "msg1"},
            {"role": "assistant", "content": "resp1"},
            {"role": "user", "content": "msg2"},
            {"role": "assistant", "content": "resp2"},
        ]
        result = trim_conversation_history(history, max_pairs=2)
        assert len(result) == 4

    def test_three_pairs_trimmed_to_two(self):
        """Three pairs should be trimmed to last two."""
        history = [
            {"role": "user", "content": "msg1"},
            {"role": "assistant", "content": "resp1"},
            {"role": "user", "content": "msg2"},
            {"role": "assistant", "content": "resp2"},
            {"role": "user", "content": "msg3"},
            {"role": "assistant", "content": "resp3"},
        ]
        result = trim_conversation_history(history, max_pairs=2)
        assert len(result) == 4
        assert result[0]["content"] == "msg2"
        assert result[-1]["content"] == "resp3"

    def test_incomplete_pair_preserved(self):
        """User message without assistant response should be kept."""
        history = [
            {"role": "user", "content": "msg1"},
            {"role": "assistant", "content": "resp1"},
            {"role": "user", "content": "pending"},
        ]
        result = trim_conversation_history(history, max_pairs=2)
        assert any(m["content"] == "pending" for m in result)


# ──────────────────────────────────────────────────────────────────────
# LLM Response Parsing
# ──────────────────────────────────────────────────────────────────────

class TestLLMResponseParsing:
    """Tests for LLM response JSON parsing with fallbacks."""

    @pytest.fixture
    def router(self):
        with patch('orchestration.tool_router.Client'):
            return ToolRouter()

    def test_valid_json_parsed(self, router):
        """Valid JSON response should be parsed correctly."""
        content = '{"tool": "discover_assets", "response": "Scanning..."}'
        response = router._parse_llm_response(content)
        assert response.tool == "discover_assets"
        assert response.response == "Scanning..."

    def test_json_in_code_block(self, router):
        """JSON in markdown code block should be extracted."""
        content = '```json\n{"tool": "assess_vulnerabilities", "response": "Checking..."}\n```'
        response = router._parse_llm_response(content)
        assert response.tool == "assess_vulnerabilities"

    def test_json_with_surrounding_text(self, router):
        """JSON embedded in text should be extracted."""
        content = 'Here is the result: {"tool": "discover_assets", "response": "OK"} done'
        response = router._parse_llm_response(content)
        assert response.tool == "discover_assets"

    def test_completely_invalid_returns_out_of_scope(self, router):
        """Completely non-JSON content should return out_of_scope."""
        content = "I don't understand what you mean."
        response = router._parse_llm_response(content)
        assert response.tool is None
        assert response.error == "out_of_scope"

    def test_error_response_parsed(self, router):
        """Error responses should be parsed correctly."""
        content = '{"tool": null, "error": "security_violation", "response": "Access denied"}'
        response = router._parse_llm_response(content)
        assert response.tool is None
        assert response.error == "security_violation"


# ──────────────────────────────────────────────────────────────────────
# Unified Route Method
# ──────────────────────────────────────────────────────────────────────

class TestUnifiedRoute:
    """Tests for the unified route() method."""

    def test_route_llm_fallback_to_keywords(self):
        """When LLM fails, route should fall back to keyword matching."""
        with patch('orchestration.tool_router.Client') as MockClient:
            mock_client = Mock()
            MockClient.return_value = mock_client
            mock_client.chat.side_effect = Exception("Connection refused")
            
            router = ToolRouter()
            response = router.route(ToolRouterRequest(user_message="scan network"), use_llm=True)
            
            # Should have fallen back to keyword routing
            assert response.mode == "offline"
            assert response.tool == "discover_assets"

    def test_route_offline_mode(self):
        """Offline mode should not call LLM."""
        with patch('orchestration.tool_router.Client') as MockClient:
            mock_client = Mock()
            MockClient.return_value = mock_client
            
            router = ToolRouter()
            response = router.route(ToolRouterRequest(user_message="scan"), use_llm=False)
            
            mock_client.chat.assert_not_called()
            assert response.mode == "offline"
            assert response.tool == "discover_assets"

    def test_route_records_response_time(self):
        """route() should record response times."""
        with patch('orchestration.tool_router.Client') as MockClient:
            mock_client = Mock()
            MockClient.return_value = mock_client
            
            router = ToolRouter()
            router.route(ToolRouterRequest(user_message="scan"), use_llm=False)
            
            assert len(router.response_times) == 1
            assert router.response_times[0] >= 0


# ──────────────────────────────────────────────────────────────────────
# Performance Stats
# ──────────────────────────────────────────────────────────────────────

class TestPerformanceStats:
    """Tests for performance monitoring."""

    def test_empty_stats(self):
        with patch('orchestration.tool_router.Client'):
            router = ToolRouter()
            stats = router.get_performance_stats()
            assert stats["count"] == 0

    def test_stats_after_requests(self):
        with patch('orchestration.tool_router.Client'):
            router = ToolRouter()
            router.response_times = [10.0, 20.0, 30.0, 40.0, 50.0]
            stats = router.get_performance_stats()
            assert stats["count"] == 5
            assert stats["mean_ms"] == 30.0
            assert stats["max_ms"] == 50.0
