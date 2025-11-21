#!/usr/bin/env python3
"""
Standalone API endpoint for MergeProof lead form
Deploy as Cloud Run service or serverless function
"""

import json
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr

from bus import events_mergeproof_writer

# Configure default publisher for MergeProof telemetry
events_mergeproof_writer.configure_default_publisher(events_mergeproof_writer.default_publisher)

app = FastAPI()

# CORS middleware to allow requests from landing page
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to your domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class LeadRequest(BaseModel):
    name: str
    email: EmailStr
    company: str
    role: str
    repo_url: str | None = None
    notes: str | None = None
    timestamp: str | None = None

@app.post("/api/leads/mergeproof")
async def create_lead(lead: LeadRequest):
    """Create a new lead from MergeProof landing page."""
    try:
        lead_record = {
            "lead_id": f"lead_{uuid.uuid4().hex[:12]}",
            "name": lead.name,
            "email": lead.email,
            "company": lead.company,
            "role": lead.role,
            "source": "mergeproof_landing_page",
            "status": "new",
            "created_at": lead.timestamp or datetime.now().isoformat(),
            "metadata": {
                "repo_url": lead.repo_url,
                "notes": lead.notes,
            },
        }
        
        # Append to JSONL file
        log_dir = Path("DevAge/monetization/_generated")
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / "leads.jsonl"
        
        with log_path.open("a") as f:
            f.write(json.dumps(lead_record) + "\n")

        # Emit LEAD_CREATED event to bus
        events_mergeproof_writer.emit_lead_created(
            email=lead.email,
            repo=lead.repo_url or "unknown",
            metadata={
                "lead_id": lead_record["lead_id"],
                "user_id": lead.email,
                "account_id": lead.company,
                "experiment_id": "mergeproof_lead_capture",
                "role": lead.role,
                "notes": lead.notes,
            },
        )
        
        return {
            "success": True,
            "lead_id": lead_record["lead_id"],
            "message": "Thank you! We'll be in touch within 2 hours.",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process lead: {str(e)}")

@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)

