import sys
import os
import pytest
import socket
import threading
import time

# Ensure project root is in the path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.discovery_agent import DiscoveryAgent

def test_passive_discovery_no_active_packets():
    """
    Property/Verification: Passive scan must not make active socket sweeps,
    and returns loopback/ARP cache.
    """
    agent = DiscoveryAgent(target_subnet="127.0.0.1")
    hosts = agent.passive_discovery(duration=1)
    
    assert len(hosts) >= 1
    # Check that loopback is in the passive discoveries
    ips = [h["ip"] for h in hosts]
    assert "127.0.0.1" in ips

    
    # Verify active fields are false
    for host in hosts:
        assert host["active_discovered"] is False
        assert host["passive_discovered"] is True

def test_active_discovery_blocked_without_auth():
    """
    Verification: Active scanning fails/blocks when authorization is False.
    """
    agent = DiscoveryAgent(target_subnet="127.0.0.1")
    res = agent.active_discovery(target_ip="127.0.0.1", authorized=False)
    assert res is None

def test_active_discovery_authorized_local():
    """
    Verification: Scanning localhost with authorization discovers open ports.
    """
    # Spin up temporary TCP listeners on ports 5020 and 1020
    listeners = []
    threads = []
    stop_event = threading.Event()

    def run_listener(port):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("127.0.0.1", port))
            s.listen(1)
            listeners.append(s)
            while not stop_event.is_set():
                s.settimeout(0.5)
                try:
                    conn, addr = s.accept()
                    conn.close()
                except socket.timeout:
                    continue
        except Exception:
            pass

    for port in [5020, 1020]:
        t = threading.Thread(target=run_listener, args=(port,), daemon=True)
        t.start()
        threads.append(t)

    # Allow time for threads to start
    time.sleep(0.5)

    try:
        agent = DiscoveryAgent(target_subnet="127.0.0.1")
        res = agent.active_discovery(target_ip="127.0.0.1", authorized=True)
        
        assert res is not None
        assert res["ip"] == "127.0.0.1"
        assert res["active_discovered"] is True
        
        # Ports 5020 and 1020 must be open in our simulated environment
        assert 5020 in res["ports"]
        assert 1020 in res["ports"]
        assert "Modbus TCP (Vajra Emulated)" in res["protocols"]
        assert "Siemens S7Comm (Vajra Emulated)" in res["protocols"]
    finally:
        stop_event.set()
        for s in listeners:
            try:
                s.close()
            except Exception:
                pass
        for t in threads:
            t.join(timeout=1.0)
