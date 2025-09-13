
import asyncio
import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import logging

app = FastAPI(title="AiCan Relay Service")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"])

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "AiCan Relay", "timestamp": "2025-09-13T18:41:00Z"}

@app.get("/api/v1/status")
async def get_status():
    return {"active": True, "agents": 59, "loaded_agents": 11}

@app.post("/api/v1/commands")
async def execute_command(command: dict):
    return {"result": "success", "command": command.get("cmd", "unknown")}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=5100, log_level="info")
