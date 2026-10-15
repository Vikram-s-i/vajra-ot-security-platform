import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import socket
import time
import re
import platform
import subprocess

class DiscoveryAgent:
    def __init__(self, target_subnet="127.0.0.1", safety_profile="strict"):
        """
        Discovery Agent (Phase 1 MVP Depth).
        :param target_subnet: Target IP or subnet to scan (default is 127.0.0.1 for local testbed).
        :param safety_profile: "strict" (high rate limiting, backoff on error) or "normal".
        """
        self.target_subnet = target_subnet
        self.safety_profile = safety_profile
        # Standard and testbed OT ports to probe
        self.ot_ports = {
            502: "Modbus TCP",
            5020: "Modbus TCP (Vajra Emulated)",
            5022: "Modbus TCP (PLC-02)",
            5023: "Modbus TCP (PLC-03)",
            5024: "Modbus TCP (PLC-04)",
            5025: "Modbus TCP (PLC-05)",
            102: "Siemens S7Comm",
            1020: "Siemens S7Comm (Vajra Emulated)",
            10205: "Siemens S7Comm (Conpot)",
            8080: "HTTP HMI (Vajra Emulated)",
            8085: "HTTP HMI (Conpot)",
            80: "HTTP Web Server",
            443: "HTTPS Web Server",
            8443: "HTTPS Web Server (PLC-01)",
            8444: "HTTPS Web Server (PLC-02)",
            8445: "HTTPS Web Server (PLC-03)",
            8446: "HTTPS Web Server (PLC-04)",
            4840: "OPC UA",
            4842: "OPC UA (PLC-02)",
            4843: "OPC UA (PLC-03)",
            4844: "OPC UA (PLC-04)",
        }

    def get_action_metadata(self, action_name: str = "active_discovery", target_ip: str = "127.0.0.1", target_role: str = "Unknown", purdue_level: str = "Level1_Control"):
        """
        Exposes standardized Governance ActionMetadata (Task 46).
        Enables the Governance policy engine to audit or gate actions before firing.
        """
        try:
            from governance.action_metadata import ActionMetadata, ActionType, SafetyImpact
            if action_name == "passive_discovery":
                return ActionMetadata(
                    action_id="discovery_passive_listen",
                    action_type=ActionType.PASSIVE,
                    safety_impact=SafetyImpact.LOW,
                    target_ip=target_ip,
                    target_role=target_role,
                    target_purdue_level=purdue_level,
                    requires_human_approval=False,
                    description="Passive listening on network ARP/traffic caches"
                )
            else:
                return ActionMetadata(
                    action_id="discovery_active_port_sweep",
                    action_type=ActionType.ACTIVE_READ,
                    safety_impact=SafetyImpact.MEDIUM if purdue_level == "Level1_Control" else SafetyImpact.LOW,
                    target_ip=target_ip,
                    target_role=target_role,
                    target_purdue_level=purdue_level,
                    requires_human_approval=(purdue_level == "Level1_Control"),
                    rate_limit_pps=5 if self.safety_profile == "strict" else 10,
                    description=f"Rate-limited TCP port sweep ({len(self.ot_ports)} OT ports)"
                )
        except Exception:
            return None

    def passive_discovery(self, duration=3):
        """
        Perform passive monitoring of local traffic and local ARP/routing caches.
        This does not transmit any network packets, fulfilling the Phase 1 zero-risk profile.
        """
        print(f"[Discovery Agent] Initializing passive discovery (Zero-risk mode, duration={duration}s)...")
        discovered_assets = {}

        # 1. Inspect local ARP table cache
        try:
            # Platform specific ARP parsing
            if platform.system() == "Windows":
                # arp -a
                output = subprocess.check_output(["arp", "-a"], stderr=subprocess.DEVNULL).decode("utf-8", errors="ignore")
                for line in output.splitlines():
                    match = re.search(r"(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\s+([0-9a-fA-F\-]{17})", line)
                    if match:
                        ip, mac = match.groups()
                        # Clean MAC format to use colons
                        mac = mac.replace("-", ":").lower()
                        # Ignore broadcast/multicast IPs
                        if not ip.startswith("224.") and not ip.endswith(".255") and ip != "255.255.255.255":
                            discovered_assets[ip] = {
                                "ip": ip,
                                "mac": mac,
                                "ports": [],
                                "passive_discovered": True,
                                "active_discovered": False,
                                "protocols": ["Unknown (ARP Cache)"]
                            }
            else:
                # Unix arp -an
                output = subprocess.check_output(["arp", "-an"], stderr=subprocess.DEVNULL).decode("utf-8", errors="ignore")
                for line in output.splitlines():
                    match = re.search(r"\((\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\)\s+at\s+([0-9a-fA-F:]{17})", line)
                    if match:
                        ip, mac = match.groups()
                        discovered_assets[ip] = {
                            "ip": ip,
                            "mac": mac.lower(),
                            "ports": [],
                            "passive_discovered": True,
                            "active_discovered": False,
                            "protocols": ["Unknown (ARP Cache)"]
                        }
        except Exception as e:
            print(f"[Discovery Agent] Warning checking ARP cache: {e}")

        # 2. Add local loopback interface for testing simulator
        if "127.0.0.1" not in discovered_assets:
            discovered_assets["127.0.0.1"] = {
                "ip": "127.0.0.1",
                "mac": "00:00:00:00:00:00",
                "ports": [],
                "passive_discovered": True,
                "active_discovered": False,
                "protocols": ["Loopback"]
            }

        # Simulate passive listening time window
        time.sleep(duration)
        print(f"[Discovery Agent] Passive discovery completed. Found {len(discovered_assets)} host(s) in cache.")
        return list(discovered_assets.values())

    def active_discovery(self, target_ip, authorized=False):
        """
        Perform rate-limited, guarded-active discovery against a target IP.
        Gated strictly by the 'authorized' parameter.
        """
        if not authorized:
            print("[Discovery Agent] ERROR: Active scanning blocked. No authorization record found.")
            return None

        print(f"[Discovery Agent] Running authorized active scan against {target_ip}...")
        open_ports = []
        protocols = []
        
        delay = 0.05 if self.safety_profile == "strict" else 0.01

        # Scan our targeted OT ports
        for port, service in self.ot_ports.items():
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(0.5) # Fast but safe timeout
            
            # Rate limiting / safety delay
            time.sleep(delay)
            
            try:
                result = s.connect_ex((target_ip, port))
                if result == 0:
                    open_ports.append(port)
                    protocols.append(service)
                    print(f"[Discovery Agent] Port {port} ({service}) is OPEN on {target_ip}")
            except Exception as e:
                print(f"[Discovery Agent] Error scanning {target_ip}:{port} - {e}")
            finally:
                s.close()

        mac = "00:00:00:00:00:00"
        # Try to resolve MAC for active targets using system ARP
        if target_ip != "127.0.0.1":
            try:
                if platform.system() == "Windows":
                    cmd = ["arp", "-a", target_ip]
                else:
                    cmd = ["arp", "-n", target_ip]
                output = subprocess.check_output(cmd, stderr=subprocess.DEVNULL).decode("utf-8", errors="ignore")
                match = re.search(r"([0-9a-fA-F]{2}[:\-][0-9a-fA-F]{2}[:\-][0-9a-fA-F]{2}[:\-][0-9a-fA-F]{2}[:\-][0-9a-fA-F]{2}[:\-][0-9a-fA-F]{2})", output)
                if match:
                    mac = match.group(1).replace("-", ":").lower()
            except Exception:
                pass

        return {
            "ip": target_ip,
            "mac": mac,
            "ports": open_ports,
            "passive_discovered": False,
            "active_discovered": True,
            "protocols": protocols
        }

    def run_discovery(self, authorized=False):
        """
        Executes the overall discovery process.
        Passively builds the host list. If authorized, performs port detection.
        Returns final discovered list.
        """
        passive_hosts = self.passive_discovery()
        
        # If active scanning is authorized, run port probes on discovered hosts
        if authorized:
            print("[Discovery Agent] Active scanning authorized. Beginning port sweeps...")

            # If target is localhost/testbed and testbed is active, use LiveTestbedAdapter
            # to preserve separate asset identities for the 5 Docker containers
            if self.target_subnet in ("127.0.0.1", "localhost"):
                try:
                    from agents.testbed_detector import TestbedDetector
                    from testbed.live_adapter import LiveTestbedAdapter
                    avail, _ = TestbedDetector.check_testbed_availability(self.target_subnet)
                    if avail:
                        adapter = LiveTestbedAdapter()
                        if adapter.get_configured_assets():
                            print("[Discovery Agent] Real testbed detected. Returning 5 distinct configured assets.")
                            live_assets = adapter.get_discovered_assets(active_probe=True)
                            if live_assets:
                                return live_assets
                except Exception as e:
                    print(f"[Discovery Agent] Live testbed adapter notice: {e}")

            active_results = []
            # We specifically ensure 127.0.0.1 is checked for our local testbed simulator
            targets = set([host["ip"] for host in passive_hosts])
            if self.target_subnet == "127.0.0.1" or self.target_subnet == "localhost":
                targets.add("127.0.0.1")

            for ip in targets:
                # We skip broadcast and common router gateways for localhost/testbed scoping
                if ip.endswith(".255") or ip == "0.0.0.0":
                    continue
                res = self.active_discovery(ip, authorized=True)
                if res and len(res["ports"]) > 0:
                    active_results.append(res)
            
            # Assign IDs
            for idx, asset in enumerate(active_results, start=1):
                asset["id"] = f"asset-{idx:03d}"
            return active_results
        else:
            print("[Discovery Agent] Active scanning not authorized. Returning passive cache only.")
            for idx, asset in enumerate(passive_hosts, start=1):
                asset["id"] = f"asset-{idx:03d}"
            return passive_hosts

if __name__ == "__main__":
    # Test script entry point
    agent = DiscoveryAgent(target_subnet="127.0.0.1")
    print("--- Passive Scan ---")
    print(agent.run_discovery(authorized=False))
    
    print("\n--- Active Scan (Unauthorized) ---")
    print(agent.run_discovery(authorized=False))
    
    print("\n--- Active Scan (Authorized) ---")
    print(agent.run_discovery(authorized=True))
