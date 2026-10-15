"""
Vajra-OT — FastAPI backend entry point.

Exposes:
  GET  /health      — liveness probe
  GET  /ready       — readiness probe
  WS   /api/v1/chat — streaming chat WebSocket (one Planner per session)
"""

import json
import logging
import asyncio
import uuid
import sys
import os
from datetime import datetime, timezone

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

# Ensure project root is importable from any working directory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from orchestration.planner import Planner

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "msg": "%(message)s"}',
)
logger = logging.getLogger("VajraBackend")

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Vajra-OT API",
    description="Backend for Vajra-OT OT security assessment — passive & guarded-active scanning via chat.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # tighten to specific origins in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Health / readiness
# ---------------------------------------------------------------------------

def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


@app.get("/health", tags=["ops"])
def health():
    """Liveness probe — returns 200 when the process is alive."""
    return {"status": "healthy", "timestamp": _utcnow()}


@app.get("/ready", tags=["ops"])
def ready():
    """Readiness probe — returns 200 when all dependencies are available."""
    from agents.testbed_detector import TestbedDetector
    avail, details = TestbedDetector.check_testbed_availability()
    testbed_status = "live" if avail else "mocked"
    return {
        "status": "ready",
        "services": {
            "agents": "loaded",
            "testbed": testbed_status,
            "open_services": len(details.get("open_ports", []))
        },
        "timestamp": _utcnow(),
    }


# ---------------------------------------------------------------------------
# WebSocket chat endpoint
# ---------------------------------------------------------------------------

@app.websocket("/api/v1/chat")
async def chat(websocket: WebSocket):
    """
    Streaming chat WebSocket.

    Each connection gets its own Planner instance so session state
    (discovered assets, findings, etc.) is isolated per operator session.
    """
    await websocket.accept()
    session_id = str(uuid.uuid4())[:8]
    logger.info("Session %s connected", session_id)

    planner = Planner()
    active_process_task = None
    
    try:
        # Send initial testbed detection status
        if planner.testbed_available:
            await websocket.send_json({
                "type": "status",
                "agent": "Testbed Detector",
                "message": "✅ Real OT testbed detected - live scanning enabled"
            })
        else:
            await websocket.send_json({
                "type": "status",
                "agent": "Testbed Detector",
                "message": "⚠️ No physical testbed detected - using simulated OT network fallback"
            })

        # Welcome banner
        await websocket.send_json({
            "type": "chunk",
            "text": (
                "**Vajra-OT Security Analyst** — ICS/SCADA Threat Assessment Platform\n\n"
                "**Capabilities:** Industrial control systems vulnerability assessment, "
                "protocol-aware reconnaissance, operational impact analysis, risk-prioritized remediation planning.\n\n"
                "**Workflow phases:**\n"
                "1. **Network Discovery** — Enumerate OT assets (passive + authorized active)\n"
                "2. **Asset Intelligence** — Profile devices, protocols, functional roles\n"
                "3. **Vulnerability Assessment** — Identify exploitable weaknesses\n"
                "4. **Remediation Planning** — Risk-ranked fixes with safety considerations\n\n"
                "**Ready to begin?** Ask me to **scan your OT network** for comprehensive assessment."
            ),
        })

        while True:
            raw = await websocket.receive_text()
            try:
                payload = json.loads(raw)
                if isinstance(payload, dict) and payload.get("type") == "sync_session":
                    planner.sync_session(payload.get("history", []))
                    logger.info("Session %s synced with %d messages", session_id, len(payload.get("history", [])))
                    continue
                user_msg = payload.get("message", "")
                use_llm = payload.get("use_llm", True)
                model = payload.get("model", "vajra-analyst")
            except (json.JSONDecodeError, AttributeError):
                user_msg = raw
                use_llm = True
                model = "vajra-analyst"

            logger.info("Session %s → %r (LLM: %s, Model: %s)", session_id, user_msg[:120], use_llm, model)

            async def process_msg():
                async for event in planner.handle_message(user_msg, use_llm=use_llm, model=model):
                    await websocket.send_json(event)

            active_process_task = asyncio.create_task(process_msg())
            await active_process_task
            active_process_task = None

    except WebSocketDisconnect:
        logger.info("Session %s disconnected", session_id)
        if active_process_task and not active_process_task.done():
            logger.info("Session %s: Cancelling running LLM query task due to disconnect", session_id)
            active_process_task.cancel()
    except Exception as exc:
        logger.error("Session %s error: %s", session_id, exc, exc_info=True)
        if active_process_task and not active_process_task.done():
            logger.info("Session %s: Cancelling running LLM query task due to error", session_id)
            active_process_task.cancel()
        try:
            await websocket.close(code=1011)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Dev server entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,   # dev only — remove for production deployment
        log_level="info",
    )
