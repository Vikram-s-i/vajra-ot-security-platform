"""
Vajra-OT — Lightweight Native Python Live OT Testbed Server.

Emulates real ICS/SCADA endpoints on localhost:
  - Port 5020: Modbus TCP Server (OpenPLC / Schneider Modicon emulation)
  - Port 1020: Siemens S7Comm Server (COTP / ISO-on-TCP handshake)
  - Port 8080: HTTP HMI Server (OpenPLC Web Management Interface)

Enables instant live socket scanning without Docker dependencies.
Auto-detected by agents/testbed_detector.py to switch from Simulated -> Real Testbed.
"""

import socket
import threading
import time
import sys
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler

logging.basicConfig(
    level=logging.INFO,
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "service": "%(name)s", "msg": "%(message)s"}'
)
logger = logging.getLogger("LiveTestbed")


# ---------------------------------------------------------------------------
# 1. Modbus TCP Server (Port 5020)
# ---------------------------------------------------------------------------
def run_modbus_server(host="127.0.0.1", port=5020):
    """Emulates a Modbus TCP device responding to function codes 0x03 and 0x2B (Device ID)."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind((host, port))
        server.listen(5)
        logger.info(f"Modbus TCP Emulated PLC listening on {host}:{port}")
    except Exception as e:
        logger.error(f"Failed to bind Modbus TCP port {port}: {e}")
        return

    while True:
        try:
            client, addr = server.accept()
            # Receive Modbus request
            data = client.recv(1024)
            if data and len(data) >= 7:
                # MBAP Header: TransID (2), ProtoID (2), Length (2), UnitID (1), FuncCode (1)
                trans_id = data[0:2]
                proto_id = data[2:4]
                unit_id = data[6:7]
                func_code = data[7] if len(data) > 7 else 0x03

                # Standard Modbus response header
                if func_code == 0x2B:  # Read Device Identification
                    # Encapsulated Interface Transport response
                    vendor_name = b"OpenPLC Project"
                    product_code = b"OpenPLC Runtime v3"
                    resp_pdu = b"\x2b\x0e\x01\x01\x00\x00\x02\x00" + bytes([len(vendor_name)]) + vendor_name + b"\x01" + bytes([len(product_code)]) + product_code
                    length = len(resp_pdu) + 1
                    resp = trans_id + proto_id + length.to_bytes(2, "big") + unit_id + resp_pdu
                else:  # Function 0x03 (Read Holding Registers) or default
                    resp_data = b"\x00\x64\x00\xc8\x01\x2c"  # Registers 100, 200, 300
                    resp_pdu = bytes([func_code, len(resp_data)]) + resp_data
                    length = len(resp_pdu) + 1
                    resp = trans_id + proto_id + length.to_bytes(2, "big") + unit_id + resp_pdu

                client.sendall(resp)
            client.close()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# 2. Siemens S7Comm Server (Port 1020)
# ---------------------------------------------------------------------------
def run_s7comm_server(host="127.0.0.1", port=1020):
    """Emulates a Siemens SIMATIC S7-1200 COTP ISO-on-TCP connection."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind((host, port))
        server.listen(5)
        logger.info(f"Siemens S7Comm Emulated Server listening on {host}:{port}")
    except Exception as e:
        logger.error(f"Failed to bind S7Comm port {port}: {e}")
        return

    while True:
        try:
            client, addr = server.accept()
            data = client.recv(1024)
            if data and len(data) >= 4:
                # TPKT header (4 bytes: version=0x03, reserved=0x00, length=2 bytes)
                # Respond with COTP Connection Confirm (CC)
                # TPKT: \x03\x00\x00\x16, COTP CC: \x11\xd0\x00\x01\x00\x02\x00\xc0\x01\x0a\xc1\x02\x01\x00\xc2\x02\x01\x02
                cotp_cc = b"\x03\x00\x00\x16\x11\xd0\x00\x01\x00\x02\x00\xc0\x01\x0a\xc1\x02\x01\x00\xc2\x02\x01\x02"
                client.sendall(cotp_cc)
            client.close()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# 3. HTTP HMI Server (Port 8080)
# ---------------------------------------------------------------------------
class HMIHTTPHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Basic auth check or banner exposure
        auth_header = self.headers.get("Authorization")
        if auth_header and "b3BlbnBsYzpvcGVucGxj" in auth_header:  # openplc:openplc
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.send_header("Server", "OpenPLC Web Server / HMI v3.0")
            self.end_headers()
            self.wfile.write(b"<html><body><h1>OpenPLC Dashboard</h1><p>Status: RUNNING</p></body></html>")
        else:
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="OpenPLC Web Interface"')
            self.send_header("Server", "OpenPLC Web Server / HMI v3.0")
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html><body><h1>401 Unauthorized</h1><p>OpenPLC Authentication Required</p></body></html>")

    def log_message(self, format, *args):
        # Suppress standard logging to keep output clean
        pass


def run_http_hmi_server(host="127.0.0.1", port=8080):
    """Runs a lightweight OpenPLC HTTP management interface."""
    try:
        httpd = HTTPServer((host, port), HMIHTTPHandler)
        logger.info(f"HTTP HMI Interface listening on http://{host}:{port}")
        httpd.serve_forever()
    except Exception as e:
        logger.error(f"Failed to bind HTTP HMI port {port}: {e}")


# ---------------------------------------------------------------------------
# Main Controller
# ---------------------------------------------------------------------------
def start_testbed():
    print("=" * 60)
    print("VAJRA-OT: LIVE OT/ICS TESTBED SERVER")
    print("=" * 60)
    print("Starting emulated OT listeners on 127.0.0.1...")
    print("  • Port 5020: Modbus TCP (OpenPLC / Schneider Modicon)")
    print("  • Port 1020: Siemens S7Comm (SIMATIC S7-1200 COTP)")
    print("  • Port 8080: OpenPLC HTTP Management HMI")
    print("=" * 60)

    t1 = threading.Thread(target=run_modbus_server, daemon=True)
    t2 = threading.Thread(target=run_s7comm_server, daemon=True)
    t3 = threading.Thread(target=run_http_hmi_server, daemon=True)

    t1.start()
    t2.start()
    t3.start()

    time.sleep(0.5)
    print("\n[OK] Live testbed active! Keep this terminal open while running scans.")
    print("Press Ctrl+C to stop the testbed.\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping Live OT Testbed...")
        sys.exit(0)


if __name__ == "__main__":
    start_testbed()
