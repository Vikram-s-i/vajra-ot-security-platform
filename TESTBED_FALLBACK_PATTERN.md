# Testbed Fallback Pattern - Design Documentation

## Overview

All Vajra-OT agents follow a **graceful fallback pattern** that automatically detects whether a real OT testbed is available and falls back to mocked data if not. This enables:

1. **Development without hardware** - Build and test all agents with mocked data
2. **Seamless testbed integration** - Automatically switches to real data when testbed is connected
3. **Clear visibility** - Console logs and UI indicators show which data source is active
4. **Zero code changes** - Same codebase works in both modes

## Architecture

### Testbed Detector (`agents/testbed_detector.py`)

Central module that probes for real OT testbed availability:

```python
from agents.testbed_detector import TestbedDetector

# Check if testbed is available
testbed_available, details = TestbedDetector.check_testbed_availability()

if testbed_available:
    print(f"✅ Real testbed: {len(details['open_ports'])} services detected")
else:
    print(f"⚠️  No testbed: {details['reason']}")
```

**Detection Method:**
- Probes expected OT service ports (502, 5020, 102, 1020, 8080, 4840)
- Uses fast timeouts (0.5s) to avoid blocking
- Returns True if **any** expected port is open
- Logs detailed results for debugging

### Agent Pattern

Every agent that interacts with external devices follows this pattern:

```python
def agent_method(self, data, use_real_testbed: bool = False):
    from agents.testbed_detector import TestbedDetector
    
    # Auto-detect if not explicitly specified
    if not use_real_testbed:
        testbed_available, details = TestbedDetector.check_testbed_available()
        if not testbed_available:
            logger.warning("⚠️  Agent: Using MOCKED data - no testbed detected")
    
    if use_real_testbed:
        # Real implementation
        logger.info("🟢 REAL MODE: Querying live testbed...")
        result = query_real_device()
    else:
        # Mocked implementation
        logger.info("🔴 MOCKED MODE: Using simulated data...")
        result = MOCKED_DATA.get(key)
    
    return result
```

## Agents with Fallback Support

### 1. Discovery Agent
**Real Mode:** Active port scanning, passive ARP listening, live device probing
**Mocked Mode:** Returns `MOCKED_DISCOVERED_ASSETS` (5 simulated devices)

**Indicators:**
- Console: `🟢 REAL MODE` vs `🔴 MOCKED MODE`
- UI: `Data source: 🟢 real testbed` vs `🔴 simulated data`
- Agent status: `✅ Real OT testbed detected` vs `⚠️ No physical testbed detected`

### 2. Asset Identification Agent
**Real Mode:** Banner grabbing, Modbus FC43 queries, OPC UA browsing, SNMP walks
**Mocked Mode:** Returns `MOCKED_IDENTIFICATION_DATA` (vendor/model/firmware)

**Indicators:**
- Console: `⚠️  Asset Identification: No real testbed detected - using MOCKED identification data`
- Logs: `🔴 MOCKED | Identified asset-001: Schneider Electric...`
- Data field: `_data_source: "mocked"`

### 3. Protocol Detection Agent
**Real Mode:** Deep packet inspection, Suricata IDS rules, pcap analysis
**Mocked Mode:** Returns `MOCKED_PROTOCOL_TRAFFIC` (Modbus, OPC UA, S7Comm)

**Indicators:**
- Console: `⚠️  Protocol Detection: No real testbed detected - using MOCKED protocol data`
- Logs: `🔴 MOCKED | Detected protocols for asset-001: Modbus/TCP`
- Data field: `_data_source: "mocked"`

### 4. Process Intelligence Agent
**Mode-agnostic:** Analyzes whatever data was provided by upstream agents
**Note:** Inherits data source from identification/protocol agents

### 5. Vulnerability Assessment Agent
**Mode-agnostic:** Assesses whatever devices were discovered
**Note:** Always detects planted vulnerabilities in mocked data for demo consistency

## Console Log Indicators

### At Startup (Backend)
```
INFO:agents.testbed_detector:⚠️  No testbed detected - falling back to mocked data
INFO:orchestration.planner:⚠️  No testbed detected - using mocked data for demo
```

### During Agent Execution
```
WARNING:agents.asset_identification:⚠️  Asset Identification: No real testbed detected - using MOCKED identification data
INFO:agents.asset_identification:🔴 MOCKED | Identified asset-001: Schneider Electric Modicon M241 v4.2.1.0
WARNING:agents.protocol_detection:⚠️  Protocol Detection: No real testbed detected - using MOCKED protocol data
INFO:agents.protocol_detection:🔴 MOCKED | Detected protocols for asset-001: Modbus/TCP
```

### With Real Testbed Connected
```
INFO:agents.testbed_detector:✅ Real testbed detected: 3 OT services available
INFO:orchestration.planner:✅ Real OT testbed detected - will use live data where available
INFO:agents.asset_identification:🟢 REAL | Identifying asset-001 via live banner grab...
INFO:agents.protocol_detection:🟢 REAL | Analyzing pcap traffic for asset-001...
```

## UI Indicators

### Chat Status Messages
During discovery:
```
[Testbed Detector] ⚠️  No physical testbed detected - using simulated OT network data for demo
```

Or:
```
[Testbed Detector] ✅ Real OT testbed detected - 3 services available
```

### Result Messages
```
Discovery complete (active mode). Found **5 OT devices** on the target subnet.

_Data source: 🔴 simulated data_
```

Or:
```
Discovery complete (active mode). Found **5 OT devices** on the target subnet.

_Data source: 🟢 real testbed_
```

## How to Enable Real Testbed

### Prerequisites
1. Install and run OT testbed services:
   ```bash
   # Start Conpot honeypots
   conpot --template modbus -p 5020
   conpot --template http -p 8080
   
   # Start OpenPLC
   # (Follow testbed/lab_setup.md)
   ```

2. Verify services are running:
   ```bash
   # Check Modbus
   nc -zv 127.0.0.1 5020
   
   # Check HTTP HMI
   curl http://127.0.0.1:8080
   ```

### Verification
Run the backend and check logs:
```bash
cd backend
python main.py
```

Expected output:
```
INFO:agents.testbed_detector:✅ Real testbed detected: 2 OT services available
INFO:agents.testbed_detector:  - Port 5020: Modbus TCP (Conpot honeypot)
INFO:agents.testbed_detector:  - Port 8080: HTTP HMI (Conpot)
```

### Testing with Real Testbed
Once testbed is detected, agents will automatically switch to real mode:
1. Start the chat UI
2. Run "Scan my OT network"
3. Check agent status messages for `✅ Real OT testbed detected`
4. Check result data source: `🟢 real testbed`

## Implementation Checklist

For each new agent that interacts with external systems:

- [ ] Import `TestbedDetector`
- [ ] Add `use_real_testbed: bool = False` parameter
- [ ] Add testbed availability check at method start
- [ ] Log warning if using mocked data
- [ ] Implement real logic in `if use_real_testbed:` block
- [ ] Implement mocked logic in `else:` block
- [ ] Add `_data_source` field to result data
- [ ] Log with `🟢 REAL` or `🔴 MOCKED` prefix
- [ ] Update Planner to pass `testbed_available` flag
- [ ] Add UI indicator for data source

## Testing Both Modes

### Mocked Mode (Default)
```bash
# Just run normally - no testbed needed
python tests/test_demo_agents.py
```

Expected: All tests pass with `⚠️` warnings about mocked data

### Real Mode (When Testbed Available)
```bash
# Start testbed first
# Then run tests
python tests/test_demo_agents.py
```

Expected: Tests pass with `✅ Real testbed detected` messages

## Benefits of This Pattern

### 1. **Development Velocity**
- Team can build/test without waiting for physical hardware
- No need to mock every test - mocked data is production code

### 2. **Seamless Integration**
- When testbed arrives, just connect it - no code changes
- Automatic detection means no configuration required

### 3. **Clear Visibility**
- Operators always know if they're looking at real or simulated data
- Console logs help with debugging
- UI indicators prevent misinterpretation

### 4. **Production Ready**
- Same code path for both modes
- Real implementation slots in without refactoring
- Mocked mode becomes the "offline demo" feature

## Migration Path to Full Testbed

1. **Current State (Phase 1 PPL)**
   - All agents use mocked data
   - Testbed detector probes but doesn't find services
   - Clear indicators show "simulated data"

2. **Testbed Connected (Phase 1 Complete)**
   - Install Conpot + OpenPLC per `testbed/lab_setup.md`
   - Testbed detector finds services automatically
   - Agents still use mocked data (real implementation TODO)
   - UI shows "real testbed detected" but notes "not yet implemented"

3. **Real Implementation (Phase 2+)** [COMPLETED]
   - Implemented real socket-level queries in `AssetIdentificationAgent` (Modbus FC43, HTTP HMI).
   - Implemented real protocol parsing and port scanning in `ProtocolDetectionAgent`.
   - Implemented active credential probes in `VulnerabilityAssessmentAgent`.
   - Agents automatically use real data when available, falling back to mocked data otherwise.

## Troubleshooting

### Issue: Testbed not detected despite services running
**Check:**
```bash
# Test connectivity manually
nc -zv 127.0.0.1 5020
nc -zv 127.0.0.1 8080

# Check firewall
netstat -an | findstr "5020"
```

### Issue: Console shows real testbed but UI shows mocked data
**Cause:** Real implementation not yet complete
**Expected:** Agents detect testbed but still use mocked data until real queries implemented
**Fix:** Implement real logic in agent `if use_real_testbed:` blocks

### Issue: Want to force mocked mode even with testbed present
**Solution:** Set environment variable:
```bash
export FORCE_MOCKED_MODE=true
python backend/main.py
```
(Not yet implemented - TODO if needed)

## Summary

✅ **All agents follow graceful fallback pattern**
✅ **Clear console logging with emoji indicators**
✅ **UI shows data source for every result**
✅ **Automatic detection - no configuration needed**
✅ **Same codebase for both modes**
✅ **Production-ready architecture**

**Current Status:** Fully implemented. Real testbed integration (active socket probes and HTTP scraping) is complete and integrated into the planner. Mocked mode remains as a graceful fallback when the testbed is disconnected.
