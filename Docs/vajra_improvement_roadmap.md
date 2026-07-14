# Vajra-OT — v2.0 Improvement Roadmap

## Current State (MVP v1.0)

The platform has a working 4-step pipeline (Discover → Identify → Assess → Remediate) with a beautiful React frontend, real-time WebSocket streaming, live topology graph, simulation lab, and persistent chat history. The **biggest limitation** is the Planner Agent — it uses simple keyword regex to route messages, so any non-scripted question confuses it, and the chat feels like a button panel rather than a real AI assistant.

---

## 🔴 Priority 1 — Local LLM Integration (Highest Impact)

> **Your idea is exactly right.** This single change transforms the product from a demo widget into a real AI security analyst.

### The Problem Now
`orchestration/planner.py` uses this for intent detection:
```python
if "scan" in msg or "discover" in msg:
    run_discovery()
elif "vulnerabilit" in msg:
    run_vuln_assessment()
```
Result: any question outside the script is silently ignored or misrouted.

### Proposed Solution: Ollama + LangChain Tool Calling

**Backend changes:**

1. **Install Ollama** (runs locally, no API key, works air-gapped):
   ```bash
   # Pull a suitable model (pick one):
   ollama pull llama3.1:8b      # Good balance — 4.7 GB, runs on 8 GB RAM
   ollama pull qwen2.5:7b       # Excellent at structured JSON tool calls
   ollama pull mistral:7b       # Fast, good reasoning
   ```

2. **Replace keyword detection with LangChain tool-calling:**
   ```python
   from langchain_ollama import ChatOllama
   from langchain.tools import tool
   
   llm = ChatOllama(model="llama3.1:8b", temperature=0)
   
   @tool
   def discover_assets() -> str:
       """Scan the OT network to discover all ICS/SCADA devices."""
       return run_discovery_agent()
   
   @tool
   def assess_vulnerabilities(asset_ids: list[str]) -> str:
       """Run CVE matching and active probes on identified assets."""
       return run_vuln_agent(asset_ids)
   
   # The LLM decides which tool to call based on natural language
   agent = llm.bind_tools([discover_assets, assess_vulnerabilities, ...])
   ```

3. **System prompt for OT security context:**
   ```
   You are Vajra, an AI OT/ICS security analyst. You have access to tools
   that can scan industrial networks, identify vulnerabilities, and generate 
   remediation plans. Always operate safely — never disrupt running PLCs.
   When the user asks a question, use available tools to answer it accurately.
   ```

**Result:** The chat becomes a real AI analyst that can answer questions like:
- *"Which PLC has the highest risk?"*
- *"What would happen if I patched CVE-2021-31664 first?"*
- *"Explain Modbus TCP security risks in simple terms"*
- *"Can you generate a report for the safety PLC only?"*

**Recommended model for this use case:** `qwen2.5:7b` — excellent JSON tool-call accuracy, 4 GB RAM, runs on laptop CPU in ~2s.

### Frontend changes needed
- Remove hardcoded 4-step bubble suggestions (or keep as shortcuts)  
- Show a "thinking" indicator while LLM processes
- Stream LLM token-by-token output (Ollama supports SSE streaming)

### Effort: ~3–5 days

---

## 🔴 Priority 2 — Persistent Database

### The Problem Now
All scan data lives in React `sessionStorage` — wiped on tab close. There's no history of past scans, no trend analysis, no "what changed since last week?"

### Solution: SQLite → PostgreSQL

```python
# Use SQLModel (Pydantic + SQLAlchemy) for simple schema:
class ScanSession(SQLModel, table=True):
    id: str = Field(primary_key=True)      # uuid
    started_at: datetime
    testbed_mode: str                       # "real" | "mocked"
    total_assets: int
    total_vulns: int

class DiscoveredAsset(SQLModel, table=True):
    id: str = Field(primary_key=True)
    session_id: str = Field(foreign_key="scansession.id")
    hostname: str
    ip: str
    vendor: str
    model: str
    status: str
    criticality: str

class Vulnerability(SQLModel, table=True):
    id: str = Field(primary_key=True)
    asset_id: str = Field(foreign_key="discoveredasset.id")
    cve: str
    severity: str
    cvss: float
    title: str
    remediated: bool = False
```

**Features unlocked:**
- Dashboard shows "Assets discovered in last 7 scans"
- Trend charts: "Vulnerabilities over time"
- Remediation tracking: mark findings as fixed
- Compare two scans: "3 new devices appeared since Tuesday"

**Effort: ~2–3 days** (SQLite for local MVP, PostgreSQL for production)

---

## 🟡 Priority 3 — Real-time Passive Network Monitoring

### The Problem Now
The backend only runs on-demand (user clicks Step 1). There's no continuous watching.

### Solution: Background Monitoring Agent

```python
# agents/monitoring_agent.py
class MonitoringAgent:
    async def watch(self, interval_seconds=30):
        while True:
            new_devices = await self.passive_arp_scan()
            delta = compute_delta(self.last_known, new_devices)
            
            if delta.new_devices:
                await ws.send_json({
                    "type": "alert",
                    "severity": "high",
                    "msg": f"New device appeared: {delta.new_devices[0]['ip']}"
                })
            
            if delta.disappeared_devices:
                await ws.send_json({
                    "type": "alert", 
                    "severity": "critical",
                    "msg": f"Safety PLC went offline!"
                })
            
            await asyncio.sleep(interval_seconds)
```

**Frontend:** The existing toast alert system + topology graph already support this — just need the backend to push events.

**Effort: ~1–2 days**

---

## 🟡 Priority 4 — Compliance Mapping (IEC 62443 / NIST 800-82)

### The Problem Now
Vulnerabilities are found but not mapped to specific compliance controls.

### Solution: Compliance Tag Engine

Each vulnerability finding gets tagged with the controls it violates:

```python
COMPLIANCE_MAP = {
    "default_credentials": {
        "iec62443": ["SR 1.1", "SR 1.5"],
        "nist_800_82": ["AC-2", "IA-5"],
        "mitre_attack": ["T0812 - Default Credentials"]
    },
    "missing_authentication": {
        "iec62443": ["SR 1.2", "SR 1.3"],
        "nist_800_82": ["AC-3", "IA-3"],
        "mitre_attack": ["T0866 - Exploitation of Remote Services"]
    }
}
```

**Frontend:** Add a new "Compliance" tab in the Vulnerability Database page showing a control-by-control compliance scorecard.

**Effort: ~2 days**

---

## 🟡 Priority 5 — PDF Report Generator

### The Problem Now
No way to export findings for management or auditors.

### Solution: `reportlab` or `weasyprint` backend route

```python
@app.get("/api/v1/report/{session_id}")
async def generate_report(session_id: str, format: str = "pdf"):
    session = db.get_session(session_id)
    
    return ReportGenerator.generate(
        session=session,
        sections=["executive_summary", "asset_inventory", 
                  "vulnerability_findings", "compliance_gaps", 
                  "remediation_roadmap"],
        format=format  # "pdf" | "html" | "csv"
    )
```

**Frontend:** Add a "📥 Export Report" button in the Vulnerability Database and Dashboard.

**Effort: ~2–3 days**

---

## 🟢 Priority 6 — Conversation-Aware Chat Context

### The Problem Now
Each WebSocket session is stateless — the Planner doesn't remember what it found in Step 1 when answering Step 3 questions.

### Solution: Session Context Store

```python
class PlannerSession:
    def __init__(self):
        self.discovered_assets: list = []
        self.vulnerabilities: list = []
        self.conversation_history: list = []  # LangChain message history
    
    def add_message(self, role: str, content: str):
        self.conversation_history.append({"role": role, "content": content})
```

With LLM integration (Priority 1), the model's context window naturally handles this — it sees the full conversation history.

**Effort: ~1 day** (trivial once LLM is added)

---

## 🟢 Priority 7 — Digital Twin Validation (Conpot)

### The Problem Now
When a CVE is identified, there's no safe way to verify if the device is actually exploitable before recommending a patch.

### Solution: Conpot-based validation sandbox

```python
# agents/digital_twin_agent.py
class DigitalTwinAgent:
    def validate_hypothesis(self, cve: str, target_fingerprint: dict):
        # 1. Spin up Conpot container matching target fingerprint
        twin = ConpotInstance(
            template="siemens_s7",
            firmware=target_fingerprint["firmware"]
        )
        
        # 2. Run exploit proof-of-concept against twin (never production)
        result = exploit_poc.run(twin.ip, cve)
        
        # 3. Return confirmed/unconfirmed
        return {"confirmed": result.success, "evidence": result.output}
```

This is already mentioned in `tasks.md` (Agent 8 — Digital Twin / Deception Agent).

**Effort: ~4–5 days**

---

## 🟢 Priority 8 — UX & Frontend Polish

### 8.1 LLM Streaming Token-by-Token
Replace "typing indicator" with actual streaming text — character by character as the LLM generates it.  
Backend: `yield token` from Ollama stream → WebSocket.  
Frontend: append to `MessageBubble` content as tokens arrive.

### 8.2 Keyboard Shortcuts
- `Ctrl+K` → focus chat input
- `Ctrl+D` → go to dashboard  
- `Ctrl+T` → go to topology

### 8.3 Topology Graph Zoom & Pan
Current SVG graph is fixed viewport. Add `wheel` event for zoom + drag for pan using SVG `viewBox` manipulation.

### 8.4 Dark/Light Mode Persistence
Already works — just needs system preference detection on first load:
```js
if (window.matchMedia("(prefers-color-scheme: dark)").matches) setIsDark(true);
```

### 8.5 Mobile Responsive Chat
The sidebar collapses properly but the chat cards overflow on small screens. Fix max-width and card padding.

**Effort: ~1–2 days total**

---

## Summary Table

| # | Feature | Impact | Effort | Priority |
|---|---------|--------|--------|----------|
| 1 | **Local LLM (Ollama)** | 🔥 Transforms the product | 3–5 days | 🔴 Do first |
| 2 | **Persistent Database** | 🔥 Enables trend analysis | 2–3 days | 🔴 Do second |
| 3 | Real-time Monitoring | High | 1–2 days | 🟡 |
| 4 | Compliance Mapping | High | 2 days | 🟡 |
| 5 | PDF Report Generator | High | 2–3 days | 🟡 |
| 6 | Conversation Context | Medium | 1 day | 🟢 |
| 7 | Digital Twin (Conpot) | High (research) | 4–5 days | 🟢 |
| 8 | UX Polish | Medium | 1–2 days | 🟢 |

---

## Recommended v2.0 Sprint (2 weeks)

**Week 1:**
- Day 1–2: Set up Ollama, install LangChain, create tool wrappers for all 4 pipeline steps
- Day 3–4: Wire LLM into Planner, add system prompt, test natural language routing
- Day 5: Add SQLite persistence, session history

**Week 2:**
- Day 1–2: Background monitoring agent + passive alert push
- Day 3: Compliance tag engine + frontend compliance tab
- Day 4–5: PDF report export + UX polish

**Total: ~10 working days to reach v2.0**

---

> **Bottom line:** Adding Ollama with `qwen2.5:7b` or `llama3.1:8b` is the single highest-impact change. Everything else builds on top. It's also the one change that makes Vajra-OT genuinely useful as a standalone tool rather than a demo.
