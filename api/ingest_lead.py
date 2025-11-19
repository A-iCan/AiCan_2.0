"""
P1 Lead Ingestion API - MergeProof Sales Backend
Purpose: Receive lead data from MergeProof landing page and log to LeadRecord
Pattern: Offline-first persistence (JSONL), bypassing complex DB for speed
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, EmailStr, HttpUrl

# --- CONFIGURATION ---
LOG_DIR = Path("DevAge/monetization/_generated/leads")
LOG_FILE = LOG_DIR / "leads.jsonl"
LOG_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="P1 Lead Ingestion API", version="1.0")


# --- DOMAIN MODEL (Mirroring LeadRecord) ---
class LeadForm(BaseModel):
    """Minimal model matching the MergeProof landing page form fields."""
    name: str = Field(..., max_length=100, description="Lead name")
    email: EmailStr = Field(..., description="Lead email")
    company: str = Field(..., max_length=100, description="Company name")
    role: str = Field(..., max_length=50, description="Role: CTO, Lead Dev, Founder, Other")
    repo_url: Optional[HttpUrl] = Field(None, description="GitHub repo URL (optional)")
    notes: Optional[str] = Field(None, max_length=1000, description="Project description (optional)")
    timestamp: Optional[datetime] = Field(None, description="Client-side timestamp")


class LeadRecord(LeadForm):
    """Augmented model for internal tracking."""
    lead_id: str = Field(default_factory=lambda: f"lead_{datetime.now(timezone.utc).isoformat().replace(':', '-')}")
    ingest_time: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source: str = "mergeproof_landing_page"
    status: str = "new"
    
    def to_jsonl(self) -> str:
        """Prepares record for JSONL logging."""
        data = self.model_dump(mode="json")
        # Convert datetime to ISO string
        if isinstance(data.get("ingest_time"), datetime):
            data["ingest_time"] = data["ingest_time"].isoformat()
        if isinstance(data.get("timestamp"), datetime):
            data["timestamp"] = data["timestamp"].isoformat()
        return json.dumps(data, default=str)


# --- API ENDPOINT ---
@app.get("/health")
def health_check():
    """Simple health check for Cloud Build / Deployment monitoring."""
    return {
        "status": "ok",
        "service": "lead_ingestion_api",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@app.post("/api/leads/mergeproof")
async def ingest_lead(lead_form: LeadForm):
    """
    Receives lead data from the MergeProof landing page and logs it.
    This bypasses complex DB writing for speed (Offline Persistence).
    """
    try:
        # Instantiate the verified LeadRecord model
        lead_data = lead_form.model_dump()
        # Use client timestamp if provided, otherwise use server time
        if not lead_data.get("timestamp"):
            lead_data["timestamp"] = datetime.now(timezone.utc).isoformat()
        else:
            # Ensure timestamp is datetime object
            if isinstance(lead_data["timestamp"], str):
                try:
                    lead_data["timestamp"] = datetime.fromisoformat(lead_data["timestamp"].replace("Z", "+00:00"))
                except ValueError:
                    lead_data["timestamp"] = datetime.now(timezone.utc)
        
        lead_record = LeadRecord(**lead_data)
        
        # Log to JSONL (simple, high-reliability offline persistence)
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(lead_record.to_jsonl() + "\n")
        
        # TODO: Add your next step here (e.g., Trigger TAA pipeline for Lead Scoring)
        # TAA_PIPELINE.trigger_score(lead_record)
        
        return {
            "success": True,
            "lead_id": lead_record.lead_id,
            "message": "Thank you! We'll be in touch within 2 hours."
        }
    
    except Exception as e:
        # Fail loudly but gracefully
        raise HTTPException(
            status_code=500,
            detail=f"Lead Ingestion Failed: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

