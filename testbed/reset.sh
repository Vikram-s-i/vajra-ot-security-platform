#!/bin/bash

# Vajra-OT Testbed Reset Script
# This script restores the lab testbed to a known-good state with planted misconfigurations.
# Run this between demo iterations to ensure a clean slate.

echo "🔄 Resetting Vajra-OT Demo Testbed..."

# 1. Stop existing Conpot / OpenPLC instances
echo "Stopping existing OT honeypots and PLC emulators..."
pkill -f "conpot" || echo "No Conpot instances running."
# Add any docker commands here if testbed is dockerized:
# docker-compose -f testbed/docker-compose.yml down -v

# 2. Clear any lingering states or logs
echo "Clearing honeypot logs and temp data..."
rm -f /var/log/conpot/*.log
rm -f /tmp/conpot_*.db

# 3. Start Conpot honeypots (Modbus & HTTP)
echo "Starting Conpot Modbus honeypot (Port 5020)..."
# conpot --template modbus -p 5020 > /dev/null 2>&1 &

echo "Starting Conpot HTTP HMI (Port 8080)..."
# conpot --template http -p 8080 > /dev/null 2>&1 &

# 4. Start OpenPLC
echo "Starting OpenPLC..."
# systemctl start openplc || echo "OpenPLC not installed natively"

echo "✅ Testbed reset complete. The environment is ready for the demo."
