"""
Testbed Detector - Checks if real OT testbed is available.
Provides fallback pattern for all agents.
"""

import socket
import logging
from typing import Dict, Tuple

logger = logging.getLogger(__name__)


class TestbedDetector:
    """
    Detects if real OT testbed devices are available.
    Used by all agents to gracefully fall back to mocked data.
    """
    
    # Expected testbed ports (supports 5-asset Docker testbed and legacy emulation)
    TESTBED_PORTS = {
        502: "Modbus TCP (PLC-01 Conveyor)",
        5022: "Modbus TCP (PLC-02 Packaging)",
        5023: "Modbus TCP (PLC-03 Assembly)",
        5024: "Modbus TCP (PLC-04 Safety)",
        5025: "Modbus TCP (PLC-05 Conpot)",
        5020: "Modbus TCP (Legacy Emulated)",
        102: "Siemens S7Comm",
        1020: "Siemens S7Comm (Legacy Emulated)",
        10205: "Siemens S7Comm (PLC-05 Conpot)",
        8080: "HTTP HMI (Legacy Emulated)",
        8085: "HTTP HMI (PLC-05 Conpot)",
        8443: "OpenPLC HTTPS HMI (PLC-01)",
        8444: "OpenPLC HTTPS HMI (PLC-02)",
        8445: "OpenPLC HTTPS HMI (PLC-03)",
        8446: "OpenPLC HTTPS HMI (PLC-04 Safety)",
        4840: "OPC UA (PLC-01)",
        4842: "OPC UA (PLC-02)",
        4843: "OPC UA (PLC-03)",
        4844: "OPC UA (PLC-04 Safety)"
    }
    
    @staticmethod
    def check_testbed_availability(target_ip: str = "127.0.0.1", timeout: float = 0.5) -> Tuple[bool, Dict]:
        """
        Check if real testbed is available by probing expected ports.
        
        Returns:
            (is_available, details) tuple
            - is_available: True if at least one testbed port is open
            - details: Dict with open ports and reason
        """
        open_ports = []
        
        for port, service in TestbedDetector.TESTBED_PORTS.items():
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(timeout)
                result = sock.connect_ex((target_ip, port))
                sock.close()
                
                if result == 0:
                    open_ports.append({"port": port, "service": service})
                    logger.debug(f"Testbed check: {service} available on port {port}")
            except Exception as e:
                logger.debug(f"Testbed check error on port {port}: {e}")
        
        is_available = len(open_ports) > 0
        
        details = {
            "testbed_available": is_available,
            "open_ports": open_ports,
            "reason": "Real testbed detected" if is_available else "No testbed detected - using mocked data",
            "target_ip": target_ip
        }
        
        if is_available:
            logger.info(f"✅ Real testbed detected: {len(open_ports)} OT services available")
        else:
            logger.info(f"⚠️  No testbed detected - falling back to mocked data")
        
        return is_available, details


def with_testbed_fallback(real_func, mock_func, agent_name: str):
    """
    Decorator pattern for testbed fallback.
    
    Args:
        real_func: Function to call if testbed is available
        mock_func: Function to call if testbed is not available
        agent_name: Name of agent for logging
    
    Returns:
        Result from real_func or mock_func depending on testbed availability
    """
    testbed_available, details = TestbedDetector.check_testbed_availability()
    
    if testbed_available:
        logger.info(f"[{agent_name}] Using REAL testbed - {len(details['open_ports'])} services detected")
        return real_func()
    else:
        logger.warning(f"[{agent_name}] Using MOCKED data - {details['reason']}")
        return mock_func()
