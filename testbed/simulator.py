import socket
import threading
import time
import http.server
import socketserver

# Helper to run the HTTP HMI Server
def run_http_hmi(port=8080):
    class HMIRequestHandler(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                self.send_response(200)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                html = """
                <html>
                <head>
                    <title>Vajra Water Treatment HMI Panel</title>
                    <style>
                        body { background: #0c101b; color: #e2e8f0; font-family: sans-serif; padding: 20px; }
                        h1 { color: #06b6d4; }
                        .warning { color: #f59e0b; border: 1px solid #f59e0b; padding: 10px; border-radius: 4px; display: inline-block; }
                    </style>
                </head>
                <body>
                    <h1>Water Treatment Substation - HMI Panel v2.1</h1>
                    <p class="warning">WARNING: Internal SCADA Network. Authorized Access Only.</p>
                    <p>Status: Running</p>
                    <p>PSI: 42.5 | Valve: CLOSED</p>
                </body>
                </html>
                """
                self.wfile.write(html.encode("utf-8"))
            elif self.path == "/admin/login":
                self.send_response(200)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                # Default credential configuration vulnerability page
                self.wfile.write(b"HMI Admin Login. Default admin:admin password is NOT changed.")
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, format, *args):
            # Suppress normal log output to keep console clean
            pass

    handler = HMIRequestHandler
    # Allow address reuse
    socketserver.TCPServer.allow_reuse_address = True
    try:
        with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
            print(f"[Simulator] HMI HTTP Server started on 127.0.0.1:{port}")
            httpd.serve_forever()
    except Exception as e:
        print(f"[Simulator] HTTP Server error: {e}")

# Helper to run Modbus TCP Server (Port 5020)
def run_modbus_server(port=5020):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind(("127.0.0.1", port))
        server.listen(5)
        print(f"[Simulator] Modbus TCP Server started on 127.0.0.1:{port}")
    except Exception as e:
        print(f"[Simulator] Modbus bind error: {e}")
        return

    while True:
        try:
            conn, addr = server.accept()
            # Handle client in a thread
            t = threading.Thread(target=handle_modbus_client, args=(conn, addr))
            t.daemon = True
            t.start()
        except Exception:
            break

def handle_modbus_client(conn, addr):
    # print(f"[Simulator] Modbus client connected: {addr}")
    while True:
        try:
            data = conn.recv(1024)
            if not data:
                break
            
            # Simple Modbus TCP validation and response parser
            # Modbus TCP Header (MBAP): Transaction ID (2B), Protocol ID (2B), Length (2B), Unit ID (1B)
            # Modbus PDU: Function Code (1B), Data (Var)
            if len(data) >= 7:
                transaction_id = data[0:2]
                protocol_id = data[2:4]
                length = int.from_bytes(data[4:6], byteorder="big")
                unit_id = data[6:7]
                function_code = data[7]
                
                # Device Identification check (FC 43 = 0x2B, MEI Type 14 = 0x0E)
                if function_code == 0x2B and len(data) >= 10 and data[8] == 0x0E:
                    # Return Device ID Response
                    # Vendor Name (OpenPLC), Product Code (V3), Revision (v1.0)
                    response_pdu = bytearray([
                        0x2B, # FC
                        0x0E, # MEI Type
                        0x01, # Read Device ID code
                        0x01, # Conformity Level (basic)
                        0x00, # More follows (no)
                        0x00, # Next Object ID
                        0x03  # Number of Objects
                    ])
                    # Object 0: Vendor Name
                    response_pdu.extend([0x00, len("OpenPLC Project")])
                    response_pdu.extend("OpenPLC Project".encode("ascii"))
                    # Object 1: Product Code
                    response_pdu.extend([0x01, len("OpenPLC-V3")])
                    response_pdu.extend("OpenPLC-V3".encode("ascii"))
                    # Object 2: Revision
                    response_pdu.extend([0x02, len("v3.0-stable")])
                    response_pdu.extend("v3.0-stable".encode("ascii"))
                    
                    response_len = len(response_pdu) + 1 # pdu + unit_id
                    mbap_header = (
                        transaction_id + 
                        protocol_id + 
                        response_len.to_bytes(2, byteorder="big") + 
                        unit_id
                    )
                    
                    conn.sendall(mbap_header + response_pdu)
                else:
                    # Return simple acknowledgment or dummy read holding registers response
                    # For FC 3 (Read Holding Registers), return dummy zeros
                    if function_code == 0x03 and len(data) >= 12:
                        num_registers = int.from_bytes(data[10:12], byteorder="big")
                        byte_count = num_registers * 2
                        response_pdu = bytearray([0x03, byte_count]) + bytearray([0] * byte_count)
                        response_len = len(response_pdu) + 1
                        mbap_header = (
                            transaction_id +
                            protocol_id +
                            response_len.to_bytes(2, byteorder="big") +
                            unit_id
                        )
                        conn.sendall(mbap_header + response_pdu)
                    else:
                        # Return exception code 1 (Illegal Function)
                        response_pdu = bytearray([function_code + 0x80, 0x01])
                        response_len = len(response_pdu) + 1
                        mbap_header = (
                            transaction_id +
                            protocol_id +
                            response_len.to_bytes(2, byteorder="big") +
                            unit_id
                        )
                        conn.sendall(mbap_header + response_pdu)
            else:
                break
        except Exception:
            break
    conn.close()

# Helper to run Siemens S7Comm Server (Port 1020)
def run_s7comm_server(port=1020):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind(("127.0.0.1", port))
        server.listen(5)
        print(f"[Simulator] Siemens S7Comm Server started on 127.0.0.1:{port}")
    except Exception as e:
        print(f"[Simulator] S7Comm bind error: {e}")
        return

    while True:
        try:
            conn, addr = server.accept()
            t = threading.Thread(target=handle_s7_client, args=(conn, addr))
            t.daemon = True
            t.start()
        except Exception:
            break

def handle_s7_client(conn, addr):
    # print(f"[Simulator] S7 client connected: {addr}")
    while True:
        try:
            data = conn.recv(1024)
            if not data:
                break
            
            # Simple TPKT + COTP + S7Comm handshake emulation
            # S7 queries typically begin with COPT Connection Request (TPKT payload)
            # Header TPKT (4 bytes): version=3 (03), reserved=0 (00), length (2 bytes)
            if len(data) >= 4 and data[0] == 0x03:
                tpkt_len = int.from_bytes(data[2:4], byteorder="big")
                
                # Check for COTP connection request (0xE0)
                if len(data) >= 6 and data[5] == 0xE0:
                    # Respond with COTP Connection Confirm
                    # TPKT: 03 00 00 16
                    # COTP: 11 d0 00 01 00 02 00 c0 01 0a c1 02 01 00 c2 02 02 00
                    response = bytearray([
                        0x03, 0x00, 0x00, 0x16,  # TPKT
                        0x11, 0xD0, 0x00, 0x01, 0x00, 0x02, 0x00, 0xC0, 0x01, 0x0A,
                        0xC1, 0x02, 0x01, 0x00, 0xC2, 0x02, 0x02, 0x00
                    ])
                    conn.sendall(response)
                
                # Check for S7 Job / Setup communication (Function 0xF0)
                elif len(data) >= 10 and data[7] == 0x32:  # S7 protocol ID 0x32
                    # S7 Comm Ack Data Response
                    # Let's return S7-1200 CPU details in case of SZL Read request
                    # For simplicity, we just send a mock S7 acknowledgment packet.
                    response = bytearray([
                        0x03, 0x00, 0x00, 0x1b,  # TPKT length 27
                        0x02, 0xf0, 0x80,        # COTP
                        0x32, 0x03, 0x00, 0x00,  # S7 protocol ID, type (3=ack_data)
                        0x00, 0x00,              # Sequence number
                        0x00, 0x08,              # Parameter length (8)
                        0x00, 0x00,              # Data length (0)
                        0x00, 0x00,              # Error class / code
                        0xf0, 0x00, 0x00, 0x01,  # Parameter details
                        0x00, 0x01, 0x03, 0xc0
                    ])
                    conn.sendall(response)
                else:
                    # Catch-all echo or basic close
                    conn.close()
                    break
            else:
                break
        except Exception:
            break
    conn.close()

if __name__ == "__main__":
    print("[Simulator] Starting Vajra-OT Testbed Simulator...")
    
    # Run servers in threads
    t_http = threading.Thread(target=run_http_hmi, args=(8080,))
    t_modbus = threading.Thread(target=run_modbus_server, args=(5020,))
    t_s7 = threading.Thread(target=run_s7comm_server, args=(1020,))
    
    t_http.daemon = True
    t_modbus.daemon = True
    t_s7.daemon = True
    
    t_http.start()
    t_modbus.start()
    t_s7.start()
    
    print("[Simulator] All emulated devices are running.")
    print("[Simulator] Target IPs to scan: 127.0.0.1 on ports 5020, 1020, 8080.")
    print("[Simulator] Press Ctrl+C to terminate.")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("[Simulator] Shutting down simulator.")
