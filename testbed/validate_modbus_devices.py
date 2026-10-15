import sys
import io

# Force UTF-8 stdout for Windows consoles
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pymodbus.client import ModbusTcpClient
from datetime import datetime


DEVICES = [
    ("PLC-01", "127.0.0.1", 502),
    ("PLC-02", "127.0.0.1", 5022),
    ("PLC-03", "127.0.0.1", 5023),
    ("PLC-04", "127.0.0.1", 5024),
    ("PLC-05", "127.0.0.1", 5025),
]


def test_device(name, host, port):
    client = ModbusTcpClient(host, port=port, timeout=2)

    try:
        connected = client.connect()

        if not connected:
            return "OFFLINE", "Connection failed"

        # Try a basic Modbus read.
        response = client.read_coils(0, count=5)

        if response.isError():
            return "ONLINE", f"Modbus reachable, read unsupported: {response}"

        return "ONLINE", f"COILS={response.bits[:5]}"

    except Exception as e:
        return "ONLINE", f"Connected, read error: {e}"

    finally:
        client.close()


print()
print("=" * 70)
print("                 VAJRA-OT DEVICE DISCOVERY")
print("=" * 70)
print(f"Timestamp: {datetime.now()}")
print()

print(f"{'DEVICE':<12} {'PORT':<8} {'PROTOCOL':<10} {'STATUS':<10} DETAILS")
print("-" * 70)

for name, host, port in DEVICES:
    status, details = test_device(name, host, port)

    symbol = "✓" if status == "ONLINE" else "✗"

    print(
        f"{name:<12} "
        f"{port:<8} "
        f"{'MODBUS':<10} "
        f"{status:<10} "
        f"{symbol} {details}"
    )

print("-" * 70)
print()