import sys
import os
import pytest
import socket
import threading
import time

# Ensure project root is in the path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.discovery_agent import DiscoveryAgent
from testbed.simulator import run_modbus_server, run_s7comm_server

@pytest.fixture(scope="module", autouse=True)
def run_testbed_simulators():
    """
    Spins up mock servers in the background for testing socket sweeps.
    """
    # Start simulators in background threads
    t_modbus = threading.Thread(target=run_modbus_server, args=(5020,))
    t_s7 = threading.Thread(target=run_s7comm_server, args=(1020,))
    
    t_modbus.daemon = True
    t_s7.daemon = True
    
    t_modbus.start()
    t_s7.start()
    
    # Wait for servers to bind
    time.sleep(1.0)
    yield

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
