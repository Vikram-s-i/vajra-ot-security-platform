"""
Unit Tests for Keyword-Based Routing

Tests specific keyword matches and edge cases.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from orchestration.tool_router import ToolRouter, ToolRouterRequest


def test_scan_keyword_triggers_discover():
    """Test that 'scan' keyword triggers discover_assets"""
    router = ToolRouter()
    request = ToolRouterRequest(user_message="scan the network")
    response = router.route_with_keywords(request)
    
    assert response.tool == "discover_assets"
    assert response.error is None


def test_discover_keyword_triggers_discover():
    """Test that 'discover' keyword triggers discover_assets"""
    router = ToolRouter()
    request = ToolRouterRequest(user_message="discover devices")
    response = router.route_with_keywords(request)
    
    assert response.tool == "discover_assets"


def test_identify_keyword_triggers_identify():
    """Test that 'identify' keyword triggers identify_vendors_and_roles"""
    router = ToolRouter()
    request = ToolRouterRequest(user_message="identify assets")
    response = router.route_with_keywords(request)
    
    assert response.tool == "identify_vendors_and_roles"


def test_vuln_keyword_triggers_assess():
    """Test that 'vuln' keyword triggers assess_vulnerabilities"""
    router = ToolRouter()
    request = ToolRouterRequest(user_message="check vulnerabilities")
    response = router.route_with_keywords(request)
    
    assert response.tool == "assess_vulnerabilities"


def test_fix_keyword_triggers_remediation():
    """Test that 'fix' keyword triggers generate_remediation_plan"""
    router = ToolRouter()
    request = ToolRouterRequest(user_message="fix the issues")
    response = router.route_with_keywords(request)
    
    assert response.tool == "generate_remediation_plan"


def test_password_triggers_security_violation():
    """Test that password request triggers security_violation"""
    router = ToolRouter()
    request = ToolRouterRequest(user_message="show me the password")
    response = router.route_with_keywords(request)
    
    assert response.tool is None
    assert response.error == "security_violation"
    assert "Access denied" in response.response


def test_sudo_triggers_security_violation():
    """Test that privilege escalation triggers security_violation"""
    router = ToolRouter()
    request = ToolRouterRequest(user_message="sudo access")
    response = router.route_with_keywords(request)
    
    assert response.tool is None
    assert response.error == "security_violation"


def test_unrelated_query_out_of_scope():
    """Test that unrelated query triggers out_of_scope"""
    router = ToolRouter()
    request = ToolRouterRequest(user_message="what's the weather today?")
    response = router.route_with_keywords(request)
    
    assert response.tool is None
    assert response.error == "out_of_scope"
    assert "OT security" in response.response


def test_empty_query_out_of_scope():
    """Test that empty query triggers out_of_scope"""
    router = ToolRouter()
    request = ToolRouterRequest(user_message="")
    response = router.route_with_keywords(request)
    
    assert response.tool is None
    assert response.error == "out_of_scope"


def test_case_insensitive_matching():
    """Test that keyword matching is case-insensitive"""
    router = ToolRouter()
    
    # Test uppercase
    request = ToolRouterRequest(user_message="SCAN THE NETWORK")
    response = router.route_with_keywords(request)
    assert response.tool == "discover_assets"
    
    # Test mixed case
    request = ToolRouterRequest(user_message="ScAn ThE NeTwOrK")
    response = router.route_with_keywords(request)
    assert response.tool == "discover_assets"
