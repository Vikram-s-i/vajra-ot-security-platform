import logging
import json
import uuid
import sys
import os
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

# Ensure project root is in the path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from orchestration.planner_stub import PlannerStub

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "correlation_id": "%(name)s", "message": "%(message)s"}'
)
logger = logging.getLogger("VajraBackend")

app = FastAPI(
    title="Vajra-OT API",
    description="Backend services for Vajra-OT passive and guarded-active security assessment",
    version="1.0.0"
)

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {"status": "healthy", "timestamp": time_now()}

@app.get("/ready")
def ready_check():
    return {"status": "ready", "services": {"database": "mocked", "testbed": "available"}}

def time_now():
    from datetime import datetime
    return datetime.utcnow().isoformat() + "Z"

@app.websocket("/api/v1/chat")
async def websocket_chat_endpoint(websocket: WebSocket):
    await websocket.accept()
    session_id = str(uuid.uuid4())
    logger.info(f"WebSocket connection established. Session: {session_id}")
    
    # Instantiate user session planner
    planner = PlannerStub()
    
    try:
        # Welcome message
        await websocket.send_json({
            "type": "chunk",
            "text": "Welcome to Vajra-OT Security Analyst Console. I can perform passive and active network security audits of your OT zone. Type **\"Scan my OT network\"** to begin."
        })
        
        while True:
            # Receive message from user
            data = await websocket.receive_text()
            try:
                payload = json.loads(data)
                user_msg = payload.get("message", "")
            except Exception:
                user_msg = data

            logger.info(f"Received message from session {session_id}: {user_msg}")
            
            # Run the planner to generate response stream
            for event in planner.handle_message(user_msg):
                # Send each event back to client
                await websocket.send_json(event)
                
    except WebSocketDisconnect:
        logger.info(f"WebSocket connection closed. Session: {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error in session {session_id}: {e}")
        try:
            await websocket.close()
        except Exception:
            pass

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
