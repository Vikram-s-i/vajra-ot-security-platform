import sys
import os
import json
import time

# Ensure project root is in the path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.discovery_agent import DiscoveryAgent

class PlannerStub:
    def __init__(self):
        self.state = "IDLE"  # Options: IDLE, AWAITING_SCAN_AUTH
        self.discovery_agent = DiscoveryAgent(target_subnet="127.0.0.1")
        self.scan_authorized = False

    def handle_message(self, message: str):
        """
        Processes a user message and yields streaming chunks (dicts) to be sent over WS.
        """
        msg_clean = message.strip().lower()

        # State: AWAITING_SCAN_AUTH
        if self.state == "AWAITING_SCAN_AUTH":
            if msg_clean in ["y", "yes", "approve", "authorize"]:
                self.scan_authorized = True
                self.state = "IDLE"
                
                # Stream status updates representing agent activity
                yield {"type": "status", "agent": "Governance Gate", "message": "Access Approved. Temporary scan credential issued."}
                time.sleep(0.6)
                
                yield {"type": "status", "agent": "Discovery Agent", "message": "Performing passive ARP and routing cache analysis..."}
                time.sleep(0.8)
                
                yield {"type": "status", "agent": "Discovery Agent", "message": "Actively probing discovered IP targets for open OT services..."}
                
                # Run actual active scanning on the local testbed (localhost)
                results = self.discovery_agent.run_discovery(authorized=True)
                time.sleep(1.0)
                
                yield {"type": "status", "agent": "Planner Agent", "message": "Processing scanning output..."}
                time.sleep(0.5)
                
                yield {"type": "chunk", "text": "Scan complete. I have successfully discovered the active OT devices on the target subnet."}
                yield {"type": "device_cards", "devices": results}
                return
            elif msg_clean in ["n", "no", "cancel", "deny"]:
                self.scan_authorized = False
                self.state = "IDLE"
                
                yield {"type": "status", "agent": "Governance Gate", "message": "Access Denied by operator. Active scans aborted."}
                time.sleep(0.5)
                yield {"type": "status", "agent": "Discovery Agent", "message": "Falling back to passive-only discovery cache..."}
                
                results = self.discovery_agent.run_discovery(authorized=False)
                time.sleep(1.0)
                
                yield {"type": "chunk", "text": "Passive-only scan complete. Below is the cached asset list retrieved without active packets:"}
                yield {"type": "device_cards", "devices": results}
                return
            else:
                yield {"type": "chunk", "text": "Please confirm with **y** (yes) or **n** (no) to proceed with the active security scan."}
                return

        # State: IDLE
        if "scan" in msg_clean or "discover" in msg_clean:
            yield {"type": "status", "agent": "Planner Agent", "message": "Decomposing natural language instruction..."}
            time.sleep(0.5)
            
            yield {"type": "status", "agent": "Governance Gate", "message": "Verifying engagement authorization rules..."}
            time.sleep(0.6)
            
            # Active scanning safety prompt
            self.state = "AWAITING_SCAN_AUTH"
            yield {
                "type": "auth_request",
                "message": "Vajra-OT requires authorization to perform active network scans (Port sweeps for Modbus/S7Comm). Do you authorize an active scan on the local subnet? (y/n)"
            }
            return
        
        # Help or fallback response
        yield {"type": "status", "agent": "Planner Agent", "message": "Searching capabilities..."}
        time.sleep(0.3)
        yield {
            "type": "chunk",
            "text": "Hello, I am the Vajra-OT AI security analyst. I can scan and secure your industrial network. Try asking: **\"Scan my OT network\"** or **\"Discover devices\"**."
        }
