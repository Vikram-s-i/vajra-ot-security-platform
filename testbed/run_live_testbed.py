"""
Vajra-OT — Lightweight Native Python Live OT Testbed Server.

Emulates the exact 5 industrial testbed assets with Factory I/O integration:
  • Unit ID 1 / Port 5020: PLC-01 (Siemens S7-1200 CPU 1212C) — Conveyor & Material Transport (Medium/High)
  • Unit ID 2 / Port 5020: PLC-02 (Schneider Modicon M221) — Packaging Station (Medium)
  • Unit ID 3 / Port 5020: PLC-03 (WAGO PFC200 750-8212) — Robotic Assembly Cell (High)
  • Unit ID 4 / Port 5020: PLC-04 (Raspberry Pi OpenPLC Runtime) — Utilities, Alarm & Safety Controller (Critical)
  • Unit ID 5 / Port 1020: PLC-05 (Conpot Deception Honeypot) — Fake Siemens PLC/HMI (Low)
  • Port 8080: OpenPLC & Schneider HTTP Web Management HMI

Auto-detected by agents/testbed_detector.py to switch from Simulated -> Real Testbed.
Compatible with Factory I/O Modbus TCP driver on port 5020 (or port 502).
"""

import socket
import threading
import time
import sys
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler

# Force UTF-8 stdout for Windows consoles
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

logging.basicConfig(
    level=logging.INFO,
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "service": "%(name)s", "msg": "%(message)s"}'
)
logger = logging.getLogger("LiveTestbed")


# Exact 5 Target Industrial Asset Profiles
ASSET_PROFILES = {
    1: {
        "tag": "PLC-01",
        "vendor": "Siemens",
        "product": "SIMATIC S7-1200 CPU 1212C",
        "firmware": "V4.2.3",
        "role": "Conveyor_PLC",
        "criticality": "Medium",
        "process": "Conveyor & Material Transport System",
        "registers": [0x0001, 0x04B0, 0x0064, 0x0001],  # Motor Run, 1200 RPM, 100 Items, Normal
    },
    2: {
        "tag": "PLC-02",
        "vendor": "Schneider Electric",
        "product": "Modicon M221 (TM221CE16R)",
        "firmware": "1.6.2.0",
        "role": "Packaging_PLC",
        "criticality": "Medium",
        "process": "Packaging Station & Wrapper Controller",
        "registers": [0x0001, 0x0032, 0x00FA, 0x0001],  # Packaging Line Active, 50 Box/min
    },
    3: {
        "tag": "PLC-03",
        "vendor": "WAGO",
        "product": "PFC200 (750-8212)",
        "firmware": "03.06.19",
        "role": "Assembly_PLC",
        "criticality": "High",
        "process": "Robotic Assembly / Production Cell",
        "registers": [0x0001, 0x0014, 0x0028, 0x0001],  # Arm Active, Cycle Count 20
    },
    4: {
        "tag": "PLC-04",
        "vendor": "OpenPLC",
        "product": "Raspberry Pi 4/5 OpenPLC Runtime v3",
        "firmware": "v3.0",
        "role": "Safety_PLC",
        "criticality": "Critical",
        "process": "Utilities, Plant Alarm & Emergency Safety Controller",
        "registers": [0x0001, 0x0000, 0x0001, 0x0001],  # Safety Interlock: OK, Alarm: None
    },
    5: {
        "tag": "PLC-05",
        "vendor": "Conpot",
        "product": "Simulated Siemens S7-200/HMI Honeypot",
        "firmware": "V2.0",
        "role": "Honeypot_Decoy",
        "criticality": "Low",
        "process": "Deception Device / Fake Industrial Target",
        "registers": [0xDEAD, 0xBEEF, 0x0000, 0x0000],
    }
}


# ---------------------------------------------------------------------------
# 1. Modbus TCP Server (Port 5020 / Factory I/O compatible)
# ---------------------------------------------------------------------------
def run_modbus_server(host="127.0.0.1", port=5020):
    """
    High-fidelity Modbus TCP Server responding to:
      - Function Code 0x2B (Read Device Identification - MEI 0x0E)
      - Function Code 0x03 (Read Holding Registers)
      - Function Code 0x01 (Read Coils)
      - Function Code 0x05 / 0x06 / 0x10 (Write single/multiple registers - Factory I/O link)
    """
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind((host, port))
        server.listen(10)
        logger.info(f"Modbus TCP Server active on {host}:{port} (PLC-01..PLC-05 Unit IDs)")
    except Exception as e:
        logger.error(f"Failed to bind Modbus TCP port {port}: {e}")
        return

    # In-memory register bank for Factory I/O integration (Holding Registers 0..99)
    factory_io_registers = [0] * 100
    factory_io_registers[0] = 1   # Conveyor motor active
    factory_io_registers[1] = 1200 # Sensor speed RPM
    factory_io_registers[2] = 1   # Safety Interlock Active

    while True:
        try:
            client, addr = server.accept()
            data = client.recv(1024)
            if data and len(data) >= 7:
                # MBAP Header: TransactionID (2), ProtocolID (2), Length (2), UnitID (1)
                trans_id = data[0:2]
                proto_id = data[2:4]
                unit_id = data[6]
                func_code = data[7] if len(data) > 7 else 0x03

                profile = ASSET_PROFILES.get(unit_id, ASSET_PROFILES[1])

                # Function 0x2B: Encapsulated Interface Transport (Read Device Identification)
                if func_code == 0x2B:
                    vendor_b = profile["vendor"].encode("utf-8")
                    product_b = profile["product"].encode("utf-8")
                    firmware_b = profile["firmware"].encode("utf-8")

                    # MEI Response: MEI Type (1), ReadDevID (1), Conformity (1), MoreFollows (1), NextObj (1), NumObjects (3)
                    objects_payload = (
                        b"\x00" + bytes([len(vendor_b)]) + vendor_b +
                        b"\x01" + bytes([len(product_b)]) + product_b +
                        b"\x02" + bytes([len(firmware_b)]) + firmware_b
                    )
                    resp_pdu = b"\x2b\x0e\x01\x01\x00\x00\x03" + objects_payload
                    length = len(resp_pdu) + 1
                    resp = trans_id + proto_id + length.to_bytes(2, "big") + bytes([unit_id]) + resp_pdu

                # Function 0x06 / 0x10 / 0x05: Write Commands (Factory I/O Actuators & Write Probes)
                elif func_code in (0x05, 0x06, 0x10):
                    if func_code == 0x06 and len(data) >= 12:  # Write Single Register
                        reg_addr = int.from_bytes(data[8:10], "big")
                        val = int.from_bytes(data[10:12], "big")
                        if reg_addr < len(factory_io_registers):
                            factory_io_registers[reg_addr] = val
                        resp_pdu = data[7:12]  # Echo register address & written value
                    elif func_code == 0x10 and len(data) >= 12:  # Write Multiple Registers
                        resp_pdu = data[7:12]  # Echo starting address and quantity
                    else:  # Function 0x05 Write Single Coil
                        resp_pdu = data[7:12]
                    length = len(resp_pdu) + 1
                    resp = trans_id + proto_id + length.to_bytes(2, "big") + bytes([unit_id]) + resp_pdu

                # Function 0x01 / 0x02: Read Coils / Discrete Inputs (Factory I/O Sensors)
                elif func_code in (0x01, 0x02):
                    resp_pdu = bytes([func_code, 0x01, 0x07])  # 1 byte count, sensor active bits
                    length = len(resp_pdu) + 1
                    resp = trans_id + proto_id + length.to_bytes(2, "big") + bytes([unit_id]) + resp_pdu

                # Function 0x03 / 0x04: Read Holding / Input Registers
                else:
                    regs = profile.get("registers", [0x0001, 0x0002])
                    reg_bytes = b"".join(r.to_bytes(2, "big") for r in regs)
                    resp_pdu = bytes([func_code, len(reg_bytes)]) + reg_bytes
                    length = len(resp_pdu) + 1
                    resp = trans_id + proto_id + length.to_bytes(2, "big") + bytes([unit_id]) + resp_pdu

                client.sendall(resp)
            client.close()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# 2. Siemens S7Comm Server (Port 1020)
# ---------------------------------------------------------------------------
def run_s7comm_server(host="127.0.0.1", port=1020):
    """Emulates Siemens S7-1200 (PLC-01) & Conpot (PLC-05) ISO-on-TCP (RFC 1006) protocol."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind((host, port))
        server.listen(5)
        logger.info(f"Siemens S7Comm Server active on {host}:{port} (PLC-01 S7-1200 / PLC-05)")
    except Exception as e:
        logger.error(f"Failed to bind S7Comm port {port}: {e}")
        return

    while True:
        try:
            client, addr = server.accept()
            data = client.recv(1024)
            if data and len(data) >= 4:
                # COTP Connection Confirm (CC)
                cotp_cc = b"\x03\x00\x00\x16\x11\xd0\x00\x01\x00\x02\x00\xc0\x01\x0a\xc1\x02\x01\x00\xc2\x02\x01\x02"
                client.sendall(cotp_cc)
            client.close()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# 3. OpenPLC v4 HTTP & REST API Server (Port 8080)
# ---------------------------------------------------------------------------
class HMIHTTPHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # OpenPLC v4 REST API: /api/v1/status
        if self.path in ("/api/v1/status", "/api/v1/health"):
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.send_header("Server", "OpenPLC-v4 REST API Server")
            self.end_headers()
            status_json = (
                '{\n'
                '  "runtime": "OpenPLC v4.0",\n'
                '  "version": "4.0.0-release",\n'
                '  "status": "RUNNING",\n'
                '  "modbus_tcp_port": 5020,\n'
                '  "opcua_server_port": 4840,\n'
                '  "opcua_enabled": true,\n'
                '  "active_program": "conveyor_safety_interlock.st",\n'
                '  "factory_io_connected": true,\n'
                '  "security_mode": "STANDARD_WARNING_DEFAULT_CREDS"\n'
                '}'
            )
            self.wfile.write(status_json.encode("utf-8"))
            return

        # OpenPLC v4 REST API: /api/v1/tags
        if self.path == "/api/v1/tags":
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.send_header("Server", "OpenPLC-v4 REST API Server")
            self.end_headers()
            tags_json = (
                '{\n'
                '  "tags": [\n'
                '    {"name": "CONVEYOR_RUN", "type": "BOOL", "address": "%QX0.0", "value": true},\n'
                '    {"name": "ITEM_DETECTED", "type": "BOOL", "address": "%IX0.0", "value": true},\n'
                '    {"name": "MOTOR_SPEED_RPM", "type": "INT", "address": "%QW0", "value": 1200},\n'
                '    {"name": "E_STOP_INTERLOCK", "type": "BOOL", "address": "%IX0.1", "value": false}\n'
                '  ]\n'
                '}'
            )
            self.wfile.write(tags_json.encode("utf-8"))
            return

        auth_header = self.headers.get("Authorization")
        # Check OpenPLC default credentials (openplc:openplc or admin:admin)
        if auth_header and ("b3BlbnBsYzpvcGVucGxj" in auth_header or "YWRtaW46YWRtaW4=" in auth_header):
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.send_header("Server", "OpenPLC-v4 Web Server / REST API v4.0")
            self.end_headers()
            html = (
                "<html><head><title>OpenPLC v4 Industrial Dashboard</title></head>"
                "<body style='font-family: sans-serif; background: #0f172a; color: #f8fafc; padding: 25px;'>"
                "<h1>🏭 OpenPLC v4 Modern Industrial Runtime Dashboard</h1>"
                "<hr style='border-color: #334155;'/>"
                "<p><strong>OpenPLC Version:</strong> v4.0.0-release (REST API + OPC UA Active)</p>"
                "<h3>Connected Industrial Assets:</h3>"
                "<ul>"
                "<li><strong>PLC-01:</strong> Siemens S7-1200 CPU 1212C [Conveyor System - Running]</li>"
                "<li><strong>PLC-02:</strong> Schneider Modicon M221 [Packaging Station - Running]</li>"
                "<li><strong>PLC-03:</strong> WAGO PFC200 750-8212 [Robotic Assembly - Active]</li>"
                "<li><strong>PLC-04:</strong> OpenPLC Runtime v4 (Raspberry Pi) [Safety Interlocks - OK]</li>"
                "<li><strong>PLC-05:</strong> Conpot Honeypot Decoy [Active Monitoring]</li>"
                "</ul>"
                "<p><strong>OPC UA Server (v4 Native):</strong> <span style='color: #22c55e;'>opc.tcp://127.0.0.1:4840 [LISTENING]</span></p>"
                "<p><strong>Factory I/O Link:</strong> <span style='color: #22c55e;'>CONNECTED (Modbus TCP Client Port 5020)</span></p>"
                "</body></html>"
            )
            self.wfile.write(html.encode("utf-8"))
        else:
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="OpenPLC-v4 Web Interface"')
            self.send_header("Server", "OpenPLC-v4 Web Server / REST API v4.0")
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html><body><h1>401 Unauthorized</h1><p>OpenPLC-v4 Authentication Required (Default: openplc/openplc)</p></body></html>")

    def log_message(self, format, *args):
        pass


def run_http_hmi_server(host="127.0.0.1", port=8080):
    """Runs the OpenPLC v4 HTTP and REST API management interface."""
    try:
        httpd = HTTPServer((host, port), HMIHTTPHandler)
        logger.info(f"OpenPLC v4 Web & REST API Interface active on http://{host}:{port}")
        httpd.serve_forever()
    except Exception as e:
        logger.error(f"Failed to bind HTTP HMI port {port}: {e}")


# ---------------------------------------------------------------------------
# 4. OpenPLC v4 Native OPC UA Server Stub (Port 4840)
# ---------------------------------------------------------------------------
def run_opcua_server(host="127.0.0.1", port=4840):
    """
    Emulates OpenPLC v4 native OPC UA server (Port 4840).
    Responds to TCP connection requests and OPC UA Hello (HEL) message frames.
    """
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind((host, port))
        server.listen(5)
        logger.info(f"OpenPLC v4 Native OPC UA Server active on opc.tcp://{host}:{port}")
    except Exception as e:
        logger.error(f"Failed to bind OPC UA port {port}: {e}")
        return

    while True:
        try:
            client, addr = server.accept()
            data = client.recv(1024)
            # Check for OPC UA Hello Message ('HEL')
            if data and len(data) >= 8 and data[:3] == b"HEL":
                # Respond with OPC UA Acknowledge Message ('ACK')
                # MessageType (3: "ACK"), ChunkType (1: "F"), MessageSize (4 bytes: 28),
                # ProtocolVersion (4: 0), ReceiveBufferSize (4: 65536), SendBufferSize (4: 65536),
                # MaxMessageSize (4: 0), MaxChunkCount (4: 0)
                opcua_ack = b"ACKF" + (28).to_bytes(4, "little") + (0).to_bytes(4, "little") + (65536).to_bytes(4, "little") + (65536).to_bytes(4, "little") + (0).to_bytes(4, "little") + (0).to_bytes(4, "little")
                client.sendall(opcua_ack)
            client.close()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Main Controller
# ---------------------------------------------------------------------------
def start_testbed():
    print("=" * 70)
    print("VAJRA-OT: LIVE INDUSTRIAL TESTBED (OPENPLC v4 + FACTORY I/O)")
    print("=" * 70)
    print("Industrial Device Mapping:")
    print("  • PLC-01 [Unit 1]: Siemens S7-1200 (Conveyor System) — Modbus TCP & S7Comm")
    print("  • PLC-02 [Unit 2]: Schneider Modicon M221 (Packaging Station) — Modbus TCP")
    print("  • PLC-03 [Unit 3]: WAGO PFC200 (Robotic Assembly Cell) — Modbus TCP")
    print("  • PLC-04 [Unit 4]: OpenPLC Runtime v4 (Safety & Alarms) — Modbus TCP & OPC UA")
    print("  • PLC-05 [Unit 5]: Conpot Honeypot (Deception Target) — S7Comm & Modbus")
    print("Active Industrial Ports:")
    print("  • Port 5020: Modbus TCP Server (Unit IDs 1-5)")
    print("  • Port 1020: Siemens S7Comm Server (COTP ISO-on-TCP)")
    print("  • Port 4840: OpenPLC v4 Native OPC UA Server (opc.tcp://127.0.0.1:4840)")
    print("  • Port 8080: OpenPLC v4 Web & REST API Console (http://127.0.0.1:8080)")
    print("=" * 70)
    print("Factory I/O Integration Link:")
    print("  Driver: Modbus TCP Client (Port 5020) OR OPC UA Client (Port 4840)")
    print("  Host: 127.0.0.1 | Modbus Unit ID: 1, 2, 3, or 4")
    print("=" * 70)

    t1 = threading.Thread(target=run_modbus_server, daemon=True)
    t2 = threading.Thread(target=run_s7comm_server, daemon=True)
    t3 = threading.Thread(target=run_http_hmi_server, daemon=True)
    t4 = threading.Thread(target=run_opcua_server, daemon=True)

    t1.start()
    t2.start()
    t3.start()
    t4.start()

    time.sleep(0.5)
    print("\n[OK] Live industrial testbed active! Keep this window open.")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping Live OT Testbed...")
        sys.exit(0)


if __name__ == "__main__":
    start_testbed()
