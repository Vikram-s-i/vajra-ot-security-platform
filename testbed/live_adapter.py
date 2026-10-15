"""
Vajra-OT — Live OT Testbed Adapter.

Provides configuration-driven live asset discovery, connectivity testing,
protocol-specific non-destructive probing, and bounded read-only telemetry
for the 5-asset Docker OT testbed (and future physical PLC deployments).
"""

import os
import sys
import yaml
import json
import socket
import ssl
import logging
import urllib.request
import urllib.error
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple

logger = logging.getLogger("LiveTestbedAdapter")

# Safe PyModbus import
try:
    from pymodbus.client import ModbusTcpClient
    from pymodbus.exceptions import ModbusException
    PYMODBUS_AVAILABLE = True
except ImportError:
    PYMODBUS_AVAILABLE = False
    ModbusTcpClient = None
    ModbusException = Exception


class LiveTestbedAdapter:
    """
    Adapter interfacing Vajra-OT with live OT lab environments.
    
    Reads asset definitions from a declarative inventory YAML, probes
    endpoints using safe read-only operations, normalizes telemetry,
    and returns structured results without merging assets sharing 127.0.0.1.
    """

    DEFAULT_INVENTORY_PATH = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "testbed",
        "testbed_inventory.yaml"
    )

    def __init__(self, inventory_path: Optional[str] = None):
        self.inventory_path = inventory_path or os.getenv(
            "VAJRA_TESTBED_INVENTORY", self.DEFAULT_INVENTORY_PATH
        )
        self.inventory_data: Dict[str, Any] = self._load_inventory()
        self.assets_config: List[Dict[str, Any]] = self.inventory_data.get("assets", [])
        self.settings: Dict[str, Any] = self.inventory_data.get("settings", {})
        self.telemetry_config: Dict[str, Any] = self.inventory_data.get("telemetry", {})

    def _load_inventory(self) -> Dict[str, Any]:
        """Loads and parses the YAML inventory configuration."""
        if not os.path.exists(self.inventory_path):
            logger.warning("Inventory file not found at %s. Using empty inventory.", self.inventory_path)
            return {"assets": [], "settings": {}, "telemetry": {"enabled": False}}
        try:
            with open(self.inventory_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
                return data
        except Exception as e:
            logger.error("Failed to parse inventory file %s: %s", self.inventory_path, e)
            return {"assets": [], "settings": {}, "telemetry": {"enabled": False}}

    def get_configured_assets(self) -> List[Dict[str, Any]]:
        """Returns the raw list of configured assets."""
        return self.assets_config

    # ----------------------------------------------------------------------
    # Connectivity and Endpoint Probing
    # ----------------------------------------------------------------------

    def probe_tcp_port(self, host: str, port: int, timeout: float = 0.5) -> Tuple[bool, str]:
        """
        Tests if a TCP port is open. Returns (is_open, details).
        """
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(timeout)
                res = s.connect_ex((host, port))
                if res == 0:
                    return True, "Port open"
                return False, f"Connection refused or closed (code {res})"
        except socket.timeout:
            return False, "Connection timed out"
        except Exception as e:
            return False, f"Socket error: {str(e)}"

    def probe_udp_port(self, host: str, port: int, timeout: float = 0.5) -> Tuple[bool, str]:
        """
        Tests reachability of a UDP port with a benign probe packet.
        """
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.settimeout(timeout)
                # Benign probe
                s.sendto(b"\x00", (host, port))
                return True, "UDP socket ready"
        except Exception as e:
            return False, f"UDP error: {str(e)}"

    # ----------------------------------------------------------------------
    # Protocol-Specific Probing (Non-Destructive)
    # ----------------------------------------------------------------------

    def probe_modbus_endpoint(
        self,
        host: str,
        port: int,
        unit_id: int = 1,
        timeout: float = 2.0,
        ignore_exception_code_2: bool = False
    ) -> Dict[str, Any]:
        """
        Safely probes a Modbus TCP endpoint using read_coils(0, count=5).
        Handles Conpot Exception Code 2 as reachable with unsupported range.
        """
        if not PYMODBUS_AVAILABLE:
            # Fallback to TCP socket check if pymodbus is not installed
            is_open, msg = self.probe_tcp_port(host, port, timeout)
            return {
                "protocol": "Modbus/TCP",
                "port": port,
                "status": "ONLINE" if is_open else "OFFLINE",
                "details": f"TCP {msg} (PyModbus not loaded)",
                "read_supported": False,
                "coils": []
            }

        client = None
        try:
            client = ModbusTcpClient(host, port=port, timeout=timeout)
            connected = client.connect()
            if not connected:
                return {
                    "protocol": "Modbus/TCP",
                    "port": port,
                    "status": "OFFLINE",
                    "details": "Connection failed",
                    "read_supported": False,
                    "coils": []
                }

            # PyModbus 3.5+ keyword argument syntax
            response = client.read_coils(0, count=5)

            if response is None:
                return {
                    "protocol": "Modbus/TCP",
                    "port": port,
                    "status": "ONLINE",
                    "details": "Connected, received empty response",
                    "read_supported": False,
                    "coils": []
                }

            if response.isError():
                resp_str = str(response)
                # Check for Modbus Exception Code 2 (Illegal Data Address - common on Conpot)
                if ignore_exception_code_2 or "Exception Response(130, 1, 2)" in resp_str or "code 2" in resp_str.lower():
                    return {
                        "protocol": "Modbus/TCP",
                        "port": port,
                        "status": "ONLINE",
                        "details": "Modbus reachable; requested register/coil range unsupported (Exception Code 2)",
                        "read_supported": False,
                        "exception_code": 2,
                        "coils": []
                    }
                return {
                    "protocol": "Modbus/TCP",
                    "port": port,
                    "status": "ONLINE",
                    "details": f"Modbus reachable, read exception: {resp_str}",
                    "read_supported": False,
                    "coils": []
                }

            # Successful coil read
            coils = list(response.bits[:5]) if hasattr(response, "bits") else []
            return {
                "protocol": "Modbus/TCP",
                "port": port,
                "status": "ONLINE",
                "details": f"Coils [0..4] = {coils}",
                "read_supported": True,
                "coils": coils
            }
        except Exception as e:
            return {
                "protocol": "Modbus/TCP",
                "port": port,
                "status": "OFFLINE",
                "details": f"Modbus probe error: {str(e)}",
                "read_supported": False,
                "coils": []
            }
        finally:
            if client:
                try:
                    client.close()
                except Exception:
                    pass

    def probe_http_endpoint(
        self,
        host: str,
        port: int,
        is_https: bool = False,
        allow_self_signed: bool = True,
        timeout: float = 2.0
    ) -> Dict[str, Any]:
        """
        Safely probes an HTTP/HTTPS endpoint for banners and native API status.
        Handles self-signed certificates safely in lab environments without
        altering global SSL settings.
        """
        scheme = "https" if is_https else "http"
        base_url = f"{scheme}://{host}:{port}"
        
        ctx = None
        if is_https:
            if allow_self_signed and self.settings.get("allow_self_signed_certs", True):
                # Lab context: unverified SSL context scoped strictly to this request
                ctx = ssl._create_unverified_context()
            else:
                ctx = ssl.create_default_context()

        # Step 1: Probe base URL or API version for OpenPLC
        url = f"{base_url}/"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Vajra-OT-Scanner/0.1"}
        )

        detected_software = "Generic HMI"
        server_hdr = "Unknown"
        status_code = None
        details = ""

        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                headers = dict(resp.headers)
                server_hdr = headers.get("Server", "Unknown")
                status_code = resp.status
                body_sample = resp.read(2048).decode("utf-8", errors="ignore")

                is_openplc = "openplc" in body_sample.lower() or "openplc" in server_hdr.lower()
                is_conpot = "conpot" in body_sample.lower() or "siemens" in body_sample.lower()
                if is_openplc:
                    detected_software = "OpenPLC"
                elif is_conpot:
                    detected_software = "Conpot"
                details = f"HTTP {status_code} - Server: {server_hdr}"
        except urllib.error.HTTPError as e:
            headers = dict(e.headers)
            server_hdr = headers.get("Server", "Unknown")
            status_code = e.code
            details = f"HTTP {e.code} ({e.reason}) - Server: {server_hdr}"
        except urllib.error.URLError as e:
            return {
                "protocol": "HTTPS" if is_https else "HTTP",
                "port": port,
                "status": "OFFLINE",
                "details": f"Connection error: {str(e.reason)}"
            }
        except Exception as e:
            return {
                "protocol": "HTTPS" if is_https else "HTTP",
                "port": port,
                "status": "OFFLINE",
                "details": f"Request failed: {str(e)}"
            }

        # Step 2: If port is HTTPS or server header indicates Werkzeug/Python, probe OpenPLC unauthenticated /api/version
        openplc_version = None
        if is_https or port in (8443, 8444, 8445, 8446) or "werkzeug" in server_hdr.lower():
            try:
                ver_req = urllib.request.Request(f"{base_url}/api/version", headers={"User-Agent": "Vajra-OT-Scanner/0.1"})
                with urllib.request.urlopen(ver_req, timeout=timeout, context=ctx) as ver_resp:
                    if ver_resp.status == 200:
                        ver_data = json.loads(ver_resp.read().decode("utf-8"))
                        openplc_version = ver_data.get("version")
                        detected_software = "OpenPLC"
                        details = f"OpenPLC Runtime {openplc_version} confirmed via REST API (/api/version)"
            except Exception:
                pass

        # Step 3: Check authenticated status if credentials provided via environment (Task 3)
        rest_auth_status = "NOT_CONFIGURED"
        runtime_state = None
        openplc_pw = os.getenv("OPENPLC_PASSWORD")
        if detected_software == "OpenPLC" and openplc_pw:
            openplc_user = os.getenv("OPENPLC_USERNAME", "admin")
            auth_result = self.probe_openplc_rest_status(host, port, openplc_user, openplc_pw, timeout=timeout)
            rest_auth_status = auth_result.get("auth_status", "UNKNOWN")
            runtime_state = auth_result.get("runtime_state")
            if auth_result.get("status") == "ONLINE" and rest_auth_status == "AUTHENTICATED":
                details += f" | Authenticated: State {runtime_state}"
            elif rest_auth_status == "AUTH_FAILED":
                details += " | Authentication failed (invalid credentials)"

        result = {
            "protocol": "HTTPS" if is_https else "HTTP",
            "port": port,
            "status": "ONLINE",
            "status_code": status_code,
            "server_header": server_hdr,
            "detected_software": detected_software,
            "details": details
        }
        if openplc_version:
            result["openplc_version"] = openplc_version
        if rest_auth_status != "NOT_CONFIGURED":
            result["rest_auth_status"] = rest_auth_status
        if runtime_state:
            result["runtime_state"] = runtime_state

        return result

    def probe_openplc_rest_status(
        self,
        host: str,
        port: int,
        username: Optional[str] = None,
        password: Optional[str] = None,
        timeout: float = 2.0
    ) -> Dict[str, Any]:
        """
        Tests authenticated REST status access on OpenPLC v4 management endpoint.
        Distinguishes connection failures, authentication failures, and operational states.
        Secrets (passwords and JWTs) are strictly protected and never logged or stored.
        """
        username = username or os.getenv("OPENPLC_USERNAME", "admin")
        password = password or os.getenv("OPENPLC_PASSWORD")

        if not password:
            return {
                "status": "ONLINE",
                "auth_status": "CREDENTIALS_NOT_CONFIGURED",
                "details": "No credentials supplied via environment (OPENPLC_PASSWORD)"
            }

        ctx = ssl._create_unverified_context() if self.settings.get("allow_self_signed_certs", True) else ssl.create_default_context()
        login_url = f"https://{host}:{port}/api/login"
        login_body = json.dumps({"username": username, "password": password}).encode("utf-8")
        login_req = urllib.request.Request(
            login_url,
            data=login_body,
            headers={"Content-Type": "application/json", "User-Agent": "Vajra-OT-Scanner/0.1"},
            method="POST"
        )

        try:
            with urllib.request.urlopen(login_req, timeout=timeout, context=ctx) as login_resp:
                if login_resp.status != 200:
                    return {
                        "status": "ONLINE",
                        "auth_status": "AUTH_FAILED",
                        "details": f"Login returned HTTP {login_resp.status}"
                    }
                resp_json = json.loads(login_resp.read().decode("utf-8"))
                token = resp_json.get("access_token")
                if not token:
                    return {
                        "status": "ONLINE",
                        "auth_status": "AUTH_FAILED",
                        "details": "Login succeeded but token missing"
                    }

            # Query runtime status using Bearer token
            status_url = f"https://{host}:{port}/api/status"
            status_req = urllib.request.Request(
                status_url,
                headers={
                    "Authorization": f"Bearer {token}",
                    "User-Agent": "Vajra-OT-Scanner/0.1"
                }
            )
            with urllib.request.urlopen(status_req, timeout=timeout, context=ctx) as status_resp:
                if status_resp.status == 200:
                    status_data = json.loads(status_resp.read().decode("utf-8"))
                    plc_status = status_data.get("status", "UNKNOWN")
                    switch_pos = status_data.get("switchPosition", "unknown")
                    return {
                        "status": "ONLINE",
                        "auth_status": "AUTHENTICATED",
                        "runtime_state": plc_status,
                        "switch_position": switch_pos,
                        "details": f"Authenticated: Status {plc_status}, Switch {switch_pos}"
                    }
                return {
                    "status": "ONLINE",
                    "auth_status": "AUTHENTICATED",
                    "details": f"Status query returned HTTP {status_resp.status}"
                }
        except urllib.error.HTTPError as e:
            if e.code == 401:
                return {
                    "status": "ONLINE",
                    "auth_status": "AUTH_FAILED",
                    "details": "Authentication failed (401 Unauthorized)"
                }
            return {
                "status": "ONLINE",
                "auth_status": "HTTP_ERROR",
                "details": f"HTTP error {e.code}: {e.reason}"
            }
        except (urllib.error.URLError, socket.error) as e:
            return {
                "status": "OFFLINE",
                "auth_status": "UNREACHABLE",
                "details": f"Connection failed: {str(e)}"
            }
        except Exception as e:
            return {
                "status": "OFFLINE",
                "auth_status": "ERROR",
                "details": f"Probe error: {str(e)}"
            }

    def probe_s7comm_endpoint(self, host: str, port: int = 10205, timeout: float = 2.0) -> Dict[str, Any]:
        """
        Sends an RFC 1006 COTP Connection Request to identify S7Comm services.
        """
        # COTP Connection Request (CR) packet
        cotp_cr = b'\x03\x00\x00\x16\x11\xe0\x00\x00\x00\x01\x00\xc1\x02\x01\x00\xc2\x02\x01\x02\xc0\x01\x0a'
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(timeout)
                s.connect((host, port))
                s.sendall(cotp_cr)
                resp = s.recv(1024)
                if len(resp) >= 6 and (resp[4] in (0xd0, 0xd1) or resp[5] in (0xd0, 0xd1)):  # COTP CC (Connection Confirm)
                    return {
                        "protocol": "S7Comm",
                        "port": port,
                        "status": "ONLINE",
                        "details": "S7Comm (ISO-on-TCP) COTP connection confirmed",
                        "verified": True
                    }
                return {
                    "protocol": "S7Comm",
                    "port": port,
                    "status": "ONLINE",
                    "details": "Port open, unexpected COTP response",
                    "verified": False
                }
        except Exception as e:
            return {
                "protocol": "S7Comm",
                "port": port,
                "status": "OFFLINE",
                "details": f"S7Comm handshake failed: {str(e)}",
                "verified": False
            }

    # ----------------------------------------------------------------------
    # Normalized Asset Discovery
    # ----------------------------------------------------------------------

    def get_discovered_assets(self, active_probe: bool = True) -> List[Dict[str, Any]]:
        """
        Enumerate all configured lab assets as distinct entities.
        Prevents merging multiple ports on 127.0.0.1 into a single asset.
        
        Returns:
            List of 5 discrete asset dictionaries ready for Planner and DiscoveryAgent.
        """
        discovered = []

        for idx, asset_cfg in enumerate(self.assets_config, start=1):
            asset_id = asset_cfg.get("id", f"asset-{idx:03d}")
            name = asset_cfg.get("name", f"OT Device {idx}")
            role = asset_cfg.get("role", "Unknown")
            criticality = asset_cfg.get("criticality", "Medium")
            endpoints = asset_cfg.get("endpoints", [])

            open_ports = []
            verified_protocols = []
            endpoint_results = {}

            # Evaluate each endpoint
            for ep in endpoints:
                proto = ep.get("protocol")
                host = ep.get("host", "127.0.0.1")
                port = ep.get("port")
                opts = ep.get("options", {})

                if not port:
                    continue

                if active_probe:
                    if proto == "modbus_tcp":
                        res = self.probe_modbus_endpoint(
                            host, port,
                            unit_id=opts.get("unit_id", 1),
                            timeout=opts.get("timeout_sec", 1.5),
                            ignore_exception_code_2=opts.get("ignore_exception_code_2", False)
                        )
                    elif proto in ("http", "https"):
                        res = self.probe_http_endpoint(
                            host, port,
                            is_https=(proto == "https"),
                            allow_self_signed=opts.get("allow_self_signed", True),
                            timeout=opts.get("timeout_sec", 1.5)
                        )
                    elif proto == "s7comm":
                        res = self.probe_s7comm_endpoint(host, port, timeout=opts.get("timeout_sec", 1.5))
                    else:
                        is_open, msg = self.probe_tcp_port(host, port, timeout=opts.get("timeout_sec", 1.0))
                        res = {
                            "protocol": proto.upper(),
                            "port": port,
                            "status": "ONLINE" if is_open else "OFFLINE",
                            "details": msg
                        }

                    endpoint_results[f"{proto}_{port}"] = res
                    if res.get("status") == "ONLINE":
                        open_ports.append(port)
                        verified_protocols.append(res.get("protocol", proto))
                else:
                    # Passive/configured mode
                    open_ports.append(port)
                    verified_protocols.append(proto.upper())

            # Format protocols list cleanly
            clean_protocols = []
            for p in verified_protocols:
                if p not in clean_protocols:
                    clean_protocols.append(p)
            if not clean_protocols:
                clean_protocols = ["Unknown (Configured)"]

            # Construct normalized asset dictionary matching Vajra-OT schema
            asset_dict = {
                "id": f"asset-{idx:03d}",
                "tag_id": asset_id,
                "hostname": f"{asset_id} ({name})",
                "ip": endpoints[0].get("host", "127.0.0.1") if endpoints else "127.0.0.1",
                "mac": f"02:00:00:00:00:{idx:02x}",  # Locally administered synthetic MAC for testbed de-aliasing
                "mac_type": "synthetic_lab",
                "is_synthetic_mac": True,
                "ports": open_ports,
                "protocols": clean_protocols,
                "discovery_method": "configured_live_testbed",
                "status": "active" if open_ports else "offline",
                "role": role,
                "functional_role": role,
                "criticality": criticality,
                "vendor": asset_cfg.get("expected_vendor", "Unknown"),
                "model": asset_cfg.get("expected_product", "Unknown"),
                "firmware_version": asset_cfg.get("expected_version", "Unknown"),
                "device_type": asset_cfg.get("device_type", "PLC"),
                "is_simulation_only": asset_cfg.get("is_simulation_only", False),
                "simulation_notice": asset_cfg.get("simulation_notice", ""),
                "is_honeypot": asset_cfg.get("is_honeypot", False),
                "endpoint_results": endpoint_results,
                "_data_source": "live_testbed",
                "first_seen": datetime.now().isoformat(),
                "last_seen": datetime.now().isoformat()
            }

            discovered.append(asset_dict)

        return discovered

    # ----------------------------------------------------------------------
    # Read-Only Telemetry (Separate Milestone)
    # ----------------------------------------------------------------------

    def collect_read_only_telemetry(self, asset_id: str) -> Dict[str, Any]:
        """
        Performs safe, bounded read-only telemetry sampling for an asset.
        Does NOT write or force any variable.
        Requires telemetry.enabled in configuration or explicit invocation.
        """
        asset_cfg = next((a for a in self.assets_config if a.get("id") == asset_id), None)
        if not asset_cfg:
            return {"asset_id": asset_id, "error": f"Asset {asset_id} not found in inventory"}

        telemetry_tags = asset_cfg.get("telemetry_tags", {})
        coil_specs = telemetry_tags.get("coils", [])

        # Find Modbus endpoint
        modbus_ep = next((ep for ep in asset_cfg.get("endpoints", []) if ep.get("protocol") == "modbus_tcp"), None)
        if not modbus_ep:
            return {"asset_id": asset_id, "error": "No Modbus endpoint configured"}

        host = modbus_ep.get("host", "127.0.0.1")
        port = modbus_ep.get("port", 502)
        opts = modbus_ep.get("options", {})
        timeout = opts.get("timeout_sec", 2.0)
        unit_id = opts.get("unit_id", 1)

        read_results = []
        for spec in coil_specs:
            name = spec.get("name", "Coils")
            addr = spec.get("address", 0)
            count = min(spec.get("count", 5), self.telemetry_config.get("max_coils_per_read", 16))

            if not PYMODBUS_AVAILABLE:
                read_results.append({
                    "name": name,
                    "address": addr,
                    "count": count,
                    "status": "UNAVAILABLE",
                    "error": "PyModbus not available in environment"
                })
                continue

            try:
                client = ModbusTcpClient(host, port=port, timeout=timeout)
                if not client.connect():
                    read_results.append({
                        "name": name,
                        "address": addr,
                        "status": "OFFLINE",
                        "error": "TCP connection failed"
                    })
                    continue

                response = client.read_coils(addr, count=count)
                client.close()

                if response is None or response.isError():
                    err_msg = str(response) if response else "Empty response"
                    read_results.append({
                        "name": name,
                        "address": addr,
                        "status": "READ_ERROR",
                        "error": err_msg
                    })
                else:
                    bits = list(response.bits[:count]) if hasattr(response, "bits") else []
                    read_results.append({
                        "name": name,
                        "address": addr,
                        "count": count,
                        "status": "SUCCESS",
                        "values": bits
                    })
            except Exception as e:
                read_results.append({
                    "name": name,
                    "address": addr,
                    "status": "EXCEPTION",
                    "error": str(e)
                })

        return {
            "asset_id": asset_id,
            "host": host,
            "port": port,
            "timestamp": datetime.now().isoformat(),
            "telemetry": read_results
        }
