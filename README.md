# Vajra-OT

**AI-powered OT/ICS security assessment platform — Demo MVP**

> Discover, identify, assess, and remediate industrial network threats  
> through a single 4-step chat conversation.

---

## Quick Start

```bash
# 1. Install backend
python -m venv venv && venv\Scripts\activate      # Windows
pip install -r backend/requirements.txt

# 2. Install frontend
cd chat-ui && npm install && cd ..

# 3. Run
# Terminal 1:
python backend/main.py

# Terminal 2:
cd chat-ui && npm run dev
```

Open **http://localhost:5173** and type **"Scan my OT network"**.

See [`QUICK_START.md`](QUICK_START.md) for the full walkthrough.

---

## Architecture

```
Discovery Agent → Asset Identification → Protocol Detection
      → Process Intelligence → Vulnerability Assessment
              → Severity Tagger → Prioritisation Engine
                      → Recommendation Agent → Chat UI
```

All agents are chained by `orchestration/planner.py` and streamed  
in real-time over WebSocket to the React chat frontend.

---

## Key Docs

| File | Purpose |
|------|---------|
| [`demo_tasks.md`](demo_tasks.md) | Sprint task board & progress tracker |
| [`tasks.md`](tasks.md) | Full 12-agent platform roadmap |
| [`QUICK_START.md`](QUICK_START.md) | 5-minute setup guide |
| [`testbed/TESTING_GUIDE.md`](testbed/TESTING_GUIDE.md) | Team testing & verification checklist |
| [`testbed/lab_setup.md`](testbed/lab_setup.md) | Testbed topology & planted misconfigs |

---

## Status

**Phases 1–4 implemented with mock data.** Phases 5 (rehearsal) and the real  
testbed (Task 3) are next. See [`demo_tasks.md`](demo_tasks.md) for details.
