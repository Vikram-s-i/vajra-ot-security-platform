"""
Unit Tests for Testbed Detection

Tests testbed detection scenarios: no ports, some ports, all ports.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from unittest.mock import patch, MagicMock

from agents.testbed_detector import TestbedDetector


class TestTestbedDetection:
    """Tests for testbed detection scenarios."""

    def test_no_ports_open(self):
        """When no ports are open, testbed should be unavailable."""
        with patch('agents.testbed_detector.socket.socket') as MockSocket:
            mock_sock = MagicMock()
            MockSocket.return_value = mock_sock
            # Simulate all ports closed (connect_ex returns non-zero)
            mock_sock.connect_ex.return_value = 1
            
            available, details = TestbedDetector.check_testbed_availability()
            
            assert available is False
            assert len(details["open_ports"]) == 0
            assert "No testbed detected" in details["reason"]

    def test_some_ports_open(self):
        """When some ports are open, testbed should be available."""
        with patch('agents.testbed_detector.socket.socket') as MockSocket:
            mock_sock = MagicMock()
            MockSocket.return_value = mock_sock
            
            # Simulate only Modbus port open (502 → 0, rest → 1)
            def mock_connect_ex(addr):
                ip, port = addr
                return 0 if port == 502 else 1
            
            mock_sock.connect_ex.side_effect = mock_connect_ex
            
            available, details = TestbedDetector.check_testbed_availability()
            
            assert available is True
            assert len(details["open_ports"]) >= 1
            assert "Real testbed detected" in details["reason"]

    def test_all_ports_open(self):
        """When all ports are open, testbed should be available with all services."""
        with patch('agents.testbed_detector.socket.socket') as MockSocket:
            mock_sock = MagicMock()
            MockSocket.return_value = mock_sock
            # Simulate all ports open
            mock_sock.connect_ex.return_value = 0
            
            available, details = TestbedDetector.check_testbed_availability()
            
            assert available is True
            assert len(details["open_ports"]) == len(TestbedDetector.TESTBED_PORTS)
            assert "Real testbed detected" in details["reason"]

    def test_socket_error_treated_as_unavailable(self):
        """Socket errors should be treated as port closed."""
        with patch('agents.testbed_detector.socket.socket') as MockSocket:
            mock_sock = MagicMock()
            MockSocket.return_value = mock_sock
            # Simulate socket error
            mock_sock.connect_ex.side_effect = OSError("Connection refused")
            
            available, details = TestbedDetector.check_testbed_availability()
            
            assert available is False
            assert len(details["open_ports"]) == 0

    def test_details_contain_target_ip(self):
        """Details should contain the target IP."""
        with patch('agents.testbed_detector.socket.socket') as MockSocket:
            mock_sock = MagicMock()
            MockSocket.return_value = mock_sock
            mock_sock.connect_ex.return_value = 1
            
            available, details = TestbedDetector.check_testbed_availability(target_ip="192.168.1.100")
            
            assert details["target_ip"] == "192.168.1.100"

    def test_testbed_available_flag_matches(self):
        """The testbed_available flag in details should match the return value."""
        with patch('agents.testbed_detector.socket.socket') as MockSocket:
            mock_sock = MagicMock()
            MockSocket.return_value = mock_sock
            mock_sock.connect_ex.return_value = 1
            
            available, details = TestbedDetector.check_testbed_availability()
            
            assert details["testbed_available"] == available
