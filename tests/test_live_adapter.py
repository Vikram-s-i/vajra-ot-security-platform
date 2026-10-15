"""
Unit and Integration Tests for Live OT Testbed Adapter.

Tests inventory loading, distinct 5-asset discovery, endpoint probing,
Conpot exception handling, protocol identification, and bounded read-only telemetry.
"""

import sys
import os
import pytest
from unittest.mock import patch, MagicMock

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from testbed.live_adapter import LiveTestbedAdapter


class TestInventoryLoading:
    """Tests for inventory parsing and validation."""

    def test_load_default_inventory(self):
        """Verifies default testbed_inventory.yaml loads 5 distinct OT assets."""
        adapter = LiveTestbedAdapter()
        assets = adapter.get_configured_assets()
        assert len(assets) == 5

        asset_ids = [a["id"] for a in assets]
        assert asset_ids == ["PLC-01", "PLC-02", "PLC-03", "PLC-04", "PLC-05"]

    def test_asset_endpoints_integrity(self):
        """Verifies configured host ports match live Docker topology."""
        adapter = LiveTestbedAdapter()
        assets = {a["id"]: a for a in adapter.get_configured_assets()}

        # PLC-01
        p1_ports = [ep["port"] for ep in assets["PLC-01"]["endpoints"]]
        assert 502 in p1_ports
        assert 8443 in p1_ports
        assert 4840 in p1_ports

        # PLC-02
        p2_ports = [ep["port"] for ep in assets["PLC-02"]["endpoints"]]
        assert 5022 in p2_ports
        assert 8444 in p2_ports
        assert 4842 in p2_ports

        # PLC-03
        p3_ports = [ep["port"] for ep in assets["PLC-03"]["endpoints"]]
        assert 5023 in p3_ports
        assert 8445 in p3_ports
        assert 4843 in p3_ports

        # PLC-04 (Safety Simulation)
        p4 = assets["PLC-04"]
        p4_ports = [ep["port"] for ep in p4["endpoints"]]
        assert 5024 in p4_ports
        assert 8446 in p4_ports
        assert 4844 in p4_ports
        assert p4.get("is_simulation_only") is True
        assert "NOT A CERTIFIED SAFETY SYSTEM" in p4.get("simulation_notice", "")

        # PLC-05 (Conpot Honeypot)
        p5 = assets["PLC-05"]
        p5_ports = [ep["port"] for ep in p5["endpoints"]]
        assert 5025 in p5_ports
        assert 10205 in p5_ports
        assert 8085 in p5_ports
        assert 16105 in p5_ports
        assert p5.get("is_honeypot") is True


class TestDiscoveryAndDeduplication:
    """Tests for distinct 5-asset discovery and endpoint aggregation."""

    def test_five_distinct_assets_on_loopback(self):
        """
        Critical requirement: multiple ports on 127.0.0.1 must NOT collapse
        into a single asset.
        """
        adapter = LiveTestbedAdapter()
        discovered = adapter.get_discovered_assets(active_probe=False)

        assert len(discovered) == 5
        ids = [d["id"] for d in discovered]
        assert ids == ["asset-001", "asset-002", "asset-003", "asset-004", "asset-005"]

        tag_ids = [d["tag_id"] for d in discovered]
        assert tag_ids == ["PLC-01", "PLC-02", "PLC-03", "PLC-04", "PLC-05"]

        # All 5 share loopback IP but have distinct MACs and ports
        for d in discovered:
            assert d["ip"] == "127.0.0.1"

        macs = [d["mac"] for d in discovered]
        assert len(set(macs)) == 5, "Each asset must have a unique virtual MAC address"

    def test_endpoint_aggregation_per_asset(self):
        """Verifies multiple endpoints on one asset do not create duplicate assets."""
        adapter = LiveTestbedAdapter()
        discovered = adapter.get_discovered_assets(active_probe=False)

        # Asset 1 has Modbus, HTTPS, OPC UA grouped in one record
        asset1 = next(d for d in discovered if d["tag_id"] == "PLC-01")
        assert 502 in asset1["ports"]
        assert 8443 in asset1["ports"]
        assert 4840 in asset1["ports"]
        assert len(asset1["ports"]) == 3


class TestProtocolProbingAndErrorDiscrimination:
    """Tests connection failures, protocol exceptions, and timeouts."""

    @patch("testbed.live_adapter.ModbusTcpClient")
    def test_modbus_success(self, mock_client_cls):
        """Test successful coil read on Modbus endpoint."""
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_client.connect.return_value = True

        mock_resp = MagicMock()
        mock_resp.isError.return_value = False
        mock_resp.bits = [True, False, True, False, False]
        mock_client.read_coils.return_value = mock_resp

        adapter = LiveTestbedAdapter()
        res = adapter.probe_modbus_endpoint("127.0.0.1", 502)

        assert res["status"] == "ONLINE"
        assert res["read_supported"] is True
        assert res["coils"] == [True, False, True, False, False]
        mock_client.close.assert_called_once()

    @patch("testbed.live_adapter.ModbusTcpClient")
    def test_modbus_connection_failure(self, mock_client_cls):
        """Test TCP connection failure produces OFFLINE, not crash."""
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_client.connect.return_value = False

        adapter = LiveTestbedAdapter()
        res = adapter.probe_modbus_endpoint("127.0.0.1", 502)

        assert res["status"] == "OFFLINE"
        assert "Connection failed" in res["details"]
        assert res["read_supported"] is False

    @patch("testbed.live_adapter.ModbusTcpClient")
    def test_conpot_exception_code_2_handling(self, mock_client_cls):
        """
        Conpot returns Exception Code 2 (Illegal Data Address) for unmapped coils.
        This must be reported as ONLINE with unsupported range, NOT connection failure.
        """
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_client.connect.return_value = True

        mock_resp = MagicMock()
        mock_resp.isError.return_value = True
        mock_resp.__str__.return_value = "Exception Response(130, 1, 2)"
        mock_client.read_coils.return_value = mock_resp

        adapter = LiveTestbedAdapter()
        res = adapter.probe_modbus_endpoint("127.0.0.1", 5025, ignore_exception_code_2=True)

        assert res["status"] == "ONLINE"
        assert res["read_supported"] is False
        assert "Exception Code 2" in res["details"] or "unsupported" in res["details"]

    @patch("testbed.live_adapter.urllib.request.urlopen")
    def test_http_openplc_banner_identification(self, mock_urlopen):
        """Tests HTTPS banner grab detecting OpenPLC v4 with self-signed certificate."""
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.headers = {"Server": "OpenPLC-v4 Server"}
        mock_resp.read.return_value = b"<html><title>OpenPLC v4 Dashboard</title></html>"
        mock_resp.__enter__.return_value = mock_resp
        mock_urlopen.return_value = mock_resp

        adapter = LiveTestbedAdapter()
        res = adapter.probe_http_endpoint("127.0.0.1", 8443, is_https=True, allow_self_signed=True)

        assert res["status"] == "ONLINE"
        assert res["protocol"] == "HTTPS"
        assert res["detected_software"] == "OpenPLC"
        assert "OpenPLC-v4" in res["server_header"]

    @patch("testbed.live_adapter.socket.socket")
    def test_s7comm_cotp_handshake(self, mock_socket_cls):
        """Tests S7Comm COTP connection confirm recognition."""
        mock_sock = MagicMock()
        mock_socket_cls.return_value.__enter__.return_value = mock_sock
        # Return COTP CC packet (0x03 0x00 0x00 0x16 0x11 0xd0...)
        mock_sock.recv.return_value = b"\x03\x00\x00\x16\x11\xd0\x00\x01\x00\x02\x00"

        adapter = LiveTestbedAdapter()
        res = adapter.probe_s7comm_endpoint("127.0.0.1", 10205)

        assert res["status"] == "ONLINE"
        assert res["verified"] is True
        assert "COTP connection confirmed" in res["details"]


class TestReadOnlyTelemetry:
    """Tests bounded read-only telemetry operations."""

    @patch("testbed.live_adapter.ModbusTcpClient")
    def test_read_only_telemetry_reads_coils(self, mock_client_cls):
        """Telemetry should safely read coils and never issue writes."""
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_client.connect.return_value = True

        mock_resp = MagicMock()
        mock_resp.isError.return_value = False
        mock_resp.bits = [True, True, False, False, False]
        mock_client.read_coils.return_value = mock_resp

        adapter = LiveTestbedAdapter()
        data = adapter.collect_read_only_telemetry("PLC-01")

        assert data["asset_id"] == "PLC-01"
        assert len(data["telemetry"]) == 1
        assert data["telemetry"][0]["status"] == "SUCCESS"
        assert data["telemetry"][0]["values"] == [True, True, False, False, False]

        # Verify ONLY read_coils was called, NEVER write_coil or write_register
        mock_client.read_coils.assert_called_once()
        assert not hasattr(mock_client, "write_coil") or not mock_client.write_coil.called
        assert not hasattr(mock_client, "write_coils") or not mock_client.write_coils.called
        assert not hasattr(mock_client, "write_register") or not mock_client.write_register.called

    def test_telemetry_unknown_asset(self):
        """Telemetry request for unknown asset returns structured error."""
        adapter = LiveTestbedAdapter()
        res = adapter.collect_read_only_telemetry("UNKNOWN-99")
        assert "error" in res


class TestSyntheticMACAndRESTAuth:
    """Tests for explicit synthetic MAC labeling and OpenPLC REST authentication."""

    def test_synthetic_mac_explicitly_labeled(self):
        """Task 2: Synthetic MACs must never be represented as observed network facts."""
        adapter = LiveTestbedAdapter()
        discovered = adapter.get_discovered_assets(active_probe=False)
        for asset in discovered:
            assert asset.get("is_synthetic_mac") is True
            assert asset.get("mac_type") == "synthetic_lab"
            assert asset.get("mac", "").startswith("02:")  # IEEE locally administered bit

    def test_probe_openplc_rest_status_no_credentials(self):
        """Task 3: Missing credentials handled safely without network errors."""
        adapter = LiveTestbedAdapter()
        with patch.dict(os.environ, {}, clear=True):
            res = adapter.probe_openplc_rest_status("127.0.0.1", 8443, password=None)
            assert res["status"] == "ONLINE"
            assert res["auth_status"] == "CREDENTIALS_NOT_CONFIGURED"

    @patch("testbed.live_adapter.urllib.request.urlopen")
    def test_probe_openplc_rest_status_authenticated(self, mock_urlopen):
        """Task 3: Successful JWT auth and status returns RUNNING."""
        mock_login_resp = MagicMock()
        mock_login_resp.status = 200
        mock_login_resp.read.return_value = b'{"access_token": "mock.jwt.token"}'
        mock_login_resp.__enter__.return_value = mock_login_resp

        mock_status_resp = MagicMock()
        mock_status_resp.status = 200
        mock_status_resp.read.return_value = b'{"status": "STATUS:RUNNING", "switchPosition": "run"}'
        mock_status_resp.__enter__.return_value = mock_status_resp

        mock_urlopen.side_effect = [mock_login_resp, mock_status_resp]

        adapter = LiveTestbedAdapter()
        res = adapter.probe_openplc_rest_status("127.0.0.1", 8443, username="admin", password="testpassword")

        assert res["status"] == "ONLINE"
        assert res["auth_status"] == "AUTHENTICATED"
        assert res["runtime_state"] == "STATUS:RUNNING"
        assert res["switch_position"] == "run"
        # Secrets must NOT be returned in response dict
        assert "password" not in str(res).lower()
        assert "mock.jwt.token" not in str(res)

    @patch("testbed.live_adapter.urllib.request.urlopen")
    def test_probe_openplc_rest_status_auth_failure(self, mock_urlopen):
        """Task 3: Distinguish authentication failure (401) from connection failure."""
        import urllib.error
        mock_err = urllib.error.HTTPError("url", 401, "Unauthorized", {}, None)
        mock_urlopen.side_effect = mock_err

        adapter = LiveTestbedAdapter()
        res = adapter.probe_openplc_rest_status("127.0.0.1", 8443, username="admin", password="wrongpassword")

        assert res["status"] == "ONLINE"
        assert res["auth_status"] == "AUTH_FAILED"
        assert "401" in res["details"] or "Unauthorized" in res["details"]

