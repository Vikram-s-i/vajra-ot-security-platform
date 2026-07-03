# Vajra-OT Demo - Quick Start Guide

## What You're Getting

A working **OT/ICS security assessment chatbot** that:
- Discovers 5 simulated industrial devices
- Identifies their functions (PLCs, SCADA, HMI, Historian)
- Finds security vulnerabilities (default credentials, CVEs, misconfigs)
- Generates prioritized fix recommendations

**All through a 4-turn conversation.**

**Data Source:** Currently uses **mocked testbed data** (no physical hardware needed). The system automatically detects if a real OT testbed is connected and switches to live data. See `TESTBED_FALLBACK_PATTERN.md` for details.

## Installation (5 minutes)

### 1. Prerequisites
```bash
# Check Python version (need 3.11+)
python --version

# Check Node.js (need 16+)
node --version
```

### 2. Install Backend Dependencies
```bash
# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt
```

### 3. Install Frontend Dependencies
```bash
cd chat-ui
npm install
cd ..
```

## Running the Demo (30 seconds)

### Terminal 1: Start Backend
```bash
cd backend
python main.py
```
Should see: `Uvicorn running on http://127.0.0.1:8000`

**Expected Console Output:**
```
INFO:agents.testbed_detector:⚠️  No testbed detected - falling back to mocked data
INFO:orchestration.planner:⚠️  No testbed detected - using mocked data for demo
```
This is normal - the system gracefully falls back to mocked data when no physical testbed is connected.

### Terminal 2: Start Chat UI
```bash
cd chat-ui
npm run dev
```
Should see: `Local: http://localhost:5173`

### Browser
Open `http://localhost:5173`

## The Demo Script

Type these **4 messages** in order:

### 1. Discovery
```
Scan my OT network
```
- System asks for authorization
- Type: `y`
- **Expected:** 5 devices discovered

### 2. Identification
```
What do these devices do?
```
- **Expected:** Functional roles displayed
  - Conveyor PLC (High criticality)
  - Safety PLC (Critical criticality)
  - Packaging HMI (Medium criticality)
  - SCADA Server (High criticality)
  - Historian (Medium criticality)

### 3. Vulnerability Assessment
```
Any vulnerabilities?
```
- **Expected:** 3 security findings
  - Critical: Default credentials on PLC
  - High: Missing authentication on Safety PLC
  - High: Outdated SCADA with known CVE

### 4. Recommendations
```
How do I fix these?
```
- **Expected:** Prioritized remediation plans
  - Action steps
  - Estimated fix time
  - Safety considerations

## Verify It Works

```bash
# Run automated tests
python tests/test_demo_agents.py
```

Should see:
```
✅ ALL TESTS PASSED
📊 Test Summary:
  - 5 assets identified
  - 11 vulnerabilities found
  - 11 recommendations generated
🎉 Demo MVP Agents Ready!
```

## Troubleshooting

### Backend won't start
```bash
# Kill process on port 8000
# Windows:
netstat -ano | findstr :8000
taskkill /PID <pid> /F

# Mac/Linux:
lsof -i :8000
kill -9 <pid>
```

### Chat UI won't connect
1. Check backend is running (Terminal 1)
2. Refresh browser
3. Check browser console (F12) for errors

### Module import errors
```bash
# Make sure you're in the backend directory
cd backend

# Reinstall dependencies
pip install -r requirements.txt
```

## What's Under the Hood

### Agents (7 total)
1. **Discovery Agent** - Finds devices on network
2. **Asset Identification Agent** - Identifies vendor/model/firmware
3. **Protocol Detection Agent** - Detects OT protocols (Modbus, OPC UA, S7Comm)
4. **Process Intelligence Agent** - Infers what each device does
5. **Vulnerability Assessment Agent** - Finds security issues
6. **Severity Tagger** - Tags findings by criticality
7. **Recommendation Agent** - Generates fix plans

### Data Flow
```
Discovery → Identification → Protocol Detection → 
Process Intelligence → Vulnerability Assessment → 
Severity Tagging → Prioritization → Recommendations
```

### Mocked Data
Currently uses **simulated testbed data** (no physical devices needed):
- 5 industrial assets (PLCs, SCADA, HMI, Historian)
- 3 planted vulnerabilities (always detected)
- Realistic vendor/model/firmware data

## File Guide

```
agents/                    # All 7 agent implementations
  ├── mocked_data.py      # Simulated testbed data
  └── ...                 # Individual agent files

backend/
  └── main.py             # FastAPI backend + WebSocket

chat-ui/
  └── src/App.jsx         # React chat interface

orchestration/
  └── planner.py          # Chains all agents together

tests/
  └── test_demo_agents.py # Automated test suite

testbed/
  └── TESTING_GUIDE.md  # Detailed testing guide
```

## Next Steps

### For Testing
Read the full testing guide: `testbed/TESTING_GUIDE.md`

### For Development
- See architecture: `tasks.md` (full platform)
- See demo scope: `demo_tasks.md`
- See implementation summary: `IMPLEMENTATION_SUMMARY.md`

## Success Criteria

✅ Backend starts without errors
✅ Chat UI loads and connects
✅ All 4 demo steps complete
✅ 3 vulnerabilities found
✅ Recommendations display correctly
✅ Automated tests pass

**If all ✅, you're ready to demo!**

## Demo Tips

1. **Start clean**: Fresh browser, no console errors
2. **Go slow**: Let agent status updates play out
3. **Show the cards**: The rich UI cards are the payoff
4. **Explain the flow**: "4 steps, no manual work"
5. **Highlight criticality**: Safety PLC gets higher priority
6. **Show prioritization**: Fixes ranked by impact/effort

## Questions?

Check the detailed guides:
- Team testing: `testbed/TESTING_GUIDE.md`
- Implementation details: `IMPLEMENTATION_SUMMARY.md`
- Full architecture: `tasks.md`
- Demo scope: `demo_tasks.md`

---

**Total setup time: 5 minutes**
**Total demo time: 2 minutes**
**Total wow factor: Maximum** 🎉
