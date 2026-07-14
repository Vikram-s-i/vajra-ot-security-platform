# Vajra-OT Testbed Testing Guide (Phase 1 PPL - Team Members)

## Overview

This guide is for **team members** who will install and test the Vajra-OT testbed on their computers. The testbed simulates an OT/ICS network with intentional security vulnerabilities for testing the Vajra-OT security assessment platform.

## Prerequisites

- Python 3.11+ installed
- Git installed
- Admin/sudo access for port binding
- 2GB free RAM
- Windows, macOS, or Linux

## Installation Steps

### 1. Clone the Repository

```bash
git clone <repository-url>
cd Vajra-OT
```

### 2. Set Up Python Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies

```bash
# Install Python dependencies
pip install -r backend/requirements.txt

# Install additional testbed dependencies
pip install conpot openplc pymodbus
```

### 4. Verify Installation

```bash
python --version
# Should show Python 3.11 or higher

pip list | grep conpot
# Should show conpot installed
```

## Running the Testbed

### Option 1: Quick Start (Mocked Data)

The demo currently uses **mocked discovery data** for development. No testbed is required yet.

```bash
# Start the backend
cd backend
python main.py
```

You should see:
```
INFO:     Started server process
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     WebSocket connection opened: /api/v1/chat
```

### Option 2: Full Testbed (When Ready)

**Note:** The full testbed with Conpot honeypots will be configured later. For now, the mocked data approach is sufficient.

## Testing the Demo

### 1. Start the Backend

```bash
cd backend
python main.py
```

### 2. Start the Chat UI

Open a **new terminal**:

```bash
cd chat-ui
npm install
npm run dev
```

The UI should open at `http://localhost:5173`

### 3. Run the 4-Step Demo Script

**Step 1: Discovery**
```
User: "Scan my OT network"
System: [Asks for authorization]
User: "y"
Expected: 5 devices discovered (from mocked data)
```

**Step 2: Identification**
```
User: "What do these devices do?"
Expected: Functional roles displayed:
- PLC-Conveyor-01: Conveyor PLC, High criticality
- PLC-Boiler-01: Safety PLC, Critical criticality
- HMI-Packaging: Packaging HMI, Medium criticality
- SCADA-Server: SCADA Server, High criticality
- Historian-DB: Historian Server, Medium criticality
```

**Step 3: Vulnerability Assessment**
```
User: "Any vulnerabilities?"
Expected: 3 planted vulnerabilities found:
- Critical: Default credentials on PLC-Conveyor-01
- High: Missing authentication on PLC-Boiler-01
- High: Outdated SCADA software with CVE-2021-27040
```

**Step 4: Recommendations**
```
User: "How do I fix these?"
Expected: Prioritized recommendations with:
- Action steps
- Estimated fix time
- Safety considerations
- Required tools
```

## Verification Checklist

Use this checklist to verify the demo works correctly:

### Backend Health Check
- [ ] Backend starts without errors
- [ ] WebSocket endpoint accessible at `ws://127.0.0.1:8000/api/v1/chat`
- [ ] `/health` endpoint returns 200 OK
- [ ] No Python import errors

### Chat UI Health Check
- [ ] Chat UI loads without errors
- [ ] WebSocket status shows "Core API Connected"
- [ ] Input box is enabled
- [ ] Suggestion chips visible

### Demo Flow Verification

#### Step 1: Discovery
- [ ] "Scan my network" triggers authorization prompt
- [ ] Approval shows agent status updates
- [ ] 5 devices displayed in device cards
- [ ] Each device shows IP, MAC, protocols

#### Step 2: Identification
- [ ] "What do these devices do?" triggers identification pipeline
- [ ] Agent status updates visible (Identification → Protocol → Process Intel)
- [ ] Device functionality cards show:
  - Functional role
  - Criticality level (color-coded)
  - Vendor/model/firmware
  - Process description

#### Step 3: Vulnerability Assessment
- [ ] "Any vulnerabilities?" triggers vulnerability scan
- [ ] 3 findings displayed in vulnerability cards
- [ ] Severity badges color-coded (Critical=red, High=orange)
- [ ] Each finding shows evidence and CVE (if applicable)
- [ ] Priority ranking visible (#1, #2, #3)

#### Step 4: Recommendations
- [ ] "How do I fix these?" generates recommendations
- [ ] Executive summary shows risk overview
- [ ] Recommendation cards show:
  - Priority ranking
  - Estimated fix time
  - Action steps
  - Safety considerations
- [ ] Recommendations sorted by priority

## Common Issues & Troubleshooting

### Issue: Backend won't start

**Error:** `Address already in use: 8000`

**Solution:**
```bash
# Find process using port 8000
# On Windows:
netstat -ano | findstr :8000
taskkill /PID <pid> /F

# On macOS/Linux:
lsof -i :8000
kill -9 <pid>
```

### Issue: WebSocket connection fails

**Error:** `WebSocket connection to 'ws://127.0.0.1:8000/api/v1/chat' failed`

**Solution:**
1. Verify backend is running
2. Check backend logs for errors
3. Try refreshing the browser
4. Clear browser cache

### Issue: Import errors

**Error:** `ModuleNotFoundError: No module named 'agents'`

**Solution:**
```bash
# Ensure you're in the correct directory
cd backend
python -c "import sys; print(sys.path)"

# Reinstall dependencies
pip install -r requirements.txt
```

### Issue: Chat UI won't connect

**Solution:**
1. Verify backend is running on port 8000
2. Check browser console for errors (F12)
3. Verify WebSocket URL in App.jsx is correct
4. Try a different browser

## Expected Output Examples

### Discovery Output
```
Scan complete. I have successfully discovered the active OT devices on the target subnet.

[5 Device Cards Displayed]
- 192.168.10.10 (plc-conveyor-01)
- 192.168.10.11 (plc-boiler-01)
- 192.168.10.20 (hmi-packaging)
- 192.168.10.30 (scada-server)
- 192.168.10.50 (historian-db)
```

### Identification Output
```
I've analyzed all discovered devices and identified their functional roles:

[5 Functionality Cards Displayed]
- PLC-01: Conveyor PLC (High Criticality)
  Controls the conveyor belt system
  Schneider Electric Modicon M241 v4.2.1.0
  Uses Modbus/TCP

- PLC-02: Safety PLC (Critical Criticality)
  Manages safety interlocks and emergency shutdowns
  Siemens S7-1200 V3.0
  Uses Modbus/TCP

[etc...]
```

### Vulnerability Output
```
I've identified 3 security findings across your OT network:

- 🚨 1 Critical findings requiring immediate action
- ⚠️ 2 High priority findings
- 📋 0 Medium/Low priority items

[3 Vulnerability Cards Displayed]
```

### Recommendation Output
```
## Executive Summary

Scanned 5 OT assets and identified 3 security findings.

Risk Overview:
- 🚨 1 Critical findings requiring immediate action
- ⚠️ 2 High priority findings
- 📋 0 Medium/Low priority items

Top 3 Priorities:
1. 🚨 URGENT: Conveyor PLC is safety-critical...
[etc...]

[3 Recommendation Cards Displayed]
```

## Performance Benchmarks

Expected performance on a typical development machine:

- Backend startup: < 5 seconds
- WebSocket connection: < 1 second
- Discovery scan: < 2 seconds
- Identification pipeline: < 3 seconds
- Vulnerability assessment: < 2 seconds
- Recommendation generation: < 1 second

**Total 4-step conversation: < 10 seconds**

## Reporting Issues

If you encounter issues during testing:

1. Check the troubleshooting section above
2. Review backend logs for errors
3. Check browser console for frontend errors
4. Document the exact steps to reproduce
5. Report to the team lead with:
   - Error messages
   - Screenshots
   - System information (OS, Python version)
   - Log files

## Next Steps After Successful Testing

Once you've verified the demo works:

1. ✅ Mark Phase 1 PPL (All Tasks) as complete
2. ✅ Document any issues or improvements needed
3. ✅ Prepare for Phase 2-5 implementation
4. ✅ Review the full platform roadmap (Docs/tasks.md)

## Additional Resources

- Full Platform Architecture: `Docs/tasks.md`
- Demo Scope: `Docs/demo_tasks.md`
- API Documentation: `backend/main.py` (FastAPI auto-docs at `/docs`)
- Chat UI Source: `chat-ui/src/App.jsx`

## Success Criteria

The testbed test is **successful** if:

✅ All 4 demo steps complete without errors
✅ All planted vulnerabilities detected consistently
✅ Recommendations prioritized correctly
✅ Chat UI renders all card types properly
✅ WebSocket streaming works smoothly
✅ No Python exceptions in backend logs
✅ No JavaScript errors in browser console

**If all criteria are met, Phase 1 PPL is complete!**
