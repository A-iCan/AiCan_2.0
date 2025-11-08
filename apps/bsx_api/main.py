from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
import os
from datetime import datetime, timezone

app = FastAPI(
    title="BSX Ultra API",
    description="Binh Xập Xám (Chinese Poker) Ultra advice API",
    version="1.0.0"
)

# CORS middleware for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure per environment
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response models
class CardInput(BaseModel):
    rank: str = Field(..., pattern="^[2-9TJQKA]$")
    suit: str = Field(..., pattern="^[CDHS]$")

class AdviseRequest(BaseModel):
    cards: List[str] = Field(..., min_items=13, max_items=13)
    mode: str = Field(default="ultra", pattern="^(instant|ultra)$")
    
    @validator('cards')
    def validate_cards(cls, v):
        if len(set(v)) != len(v):
            raise ValueError('Duplicate cards detected')
        for card in v:
            if len(card) != 2:
                raise ValueError(f'Invalid card format: {card}')
            rank, suit = card[0], card[1]
            if rank not in '23456789TJQKA':
                raise ValueError(f'Invalid rank: {rank}')
            if suit not in 'CDHS':
                raise ValueError(f'Invalid suit: {suit}')
        return v

class SimulateRequest(BaseModel):
    cards: List[str] = Field(..., min_items=13, max_items=13)
    rollouts: int = Field(default=1000, ge=100, le=10000)
    players: int = Field(default=4, ge=2, le=4)

class ArrangementResponse(BaseModel):
    front: List[str]
    middle: List[str]
    back: List[str]
    ev_units: float
    royalties: Dict[str, int]
    foul: bool
    foul_reason: Optional[str] = None
    explanation: str
    confidence: Optional[float] = None

class AdviseResponse(BaseModel):
    arrangement: ArrangementResponse
    alternatives: Optional[List[ArrangementResponse]] = None
    mode: str

class SimulateResponse(BaseModel):
    job_id: str
    status: str
    message: str

class RoyaltiesResponse(BaseModel):
    royalties_table: Dict[str, Dict[str, int]]
    last_updated: str

# Placeholder for actual implementation
def find_optimal_arrangement(cards: List[str], mode: str = "ultra") -> Dict[str, Any]:
    """
    Placeholder for actual arrangement logic.
    TODO: Integrate with Phase-1 service layer.
    """
    # This will be replaced with actual implementation
    return {
        "front": cards[:3],
        "middle": cards[3:8],
        "back": cards[8:13],
        "ev_units": 0.0,
        "royalties": {"front": 0, "middle": 0, "back": 0},
        "foul": False,
        "explanation": "Placeholder arrangement - integrate with Phase-1 service",
        "confidence": None
    }

def validate_foul_proof(front: List[str], middle: List[str], back: List[str]) -> tuple[bool, Optional[str]]:
    """
    Validate that arrangement satisfies Back > Middle > Front.
    Returns (is_valid, reason_if_invalid)
    """
    # TODO: Implement actual foul checking logic
    # This is a critical gate - must never return foul arrangements
    return (True, None)

@app.post("/api/bsx/advise", response_model=AdviseResponse)
async def advise(
    request: AdviseRequest,
    authorization: Optional[str] = Header(None)
):
    """
    Provide foul-proof arrangement advice with EV, royalties, and explanation.
    
    - **Instant mode**: Fast heuristic (fallback if API unavailable)
    - **Ultra mode**: Server-side EV analysis with confidence intervals
    """
    # TODO: Implement subscription gating via authorization header
    
    try:
        # Find optimal arrangement
        arrangement_data = find_optimal_arrangement(request.cards, request.mode)
        
        # Foul-proof validation (hard gate)
        is_valid, foul_reason = validate_foul_proof(
            arrangement_data["front"],
            arrangement_data["middle"],
            arrangement_data["back"]
        )
        
        if not is_valid:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Foul arrangement detected",
                    "foul": True,
                    "reason": foul_reason or "Back hand must be stronger than middle hand, which must be stronger than front hand"
                }
            )
        
        arrangement = ArrangementResponse(
            front=arrangement_data["front"],
            middle=arrangement_data["middle"],
            back=arrangement_data["back"],
            ev_units=arrangement_data["ev_units"],
            royalties=arrangement_data["royalties"],
            foul=False,
            explanation=arrangement_data["explanation"],
            confidence=arrangement_data.get("confidence")
        )
        
        return AdviseResponse(
            arrangement=arrangement,
            alternatives=None,  # TODO: Implement top-N alternatives
            mode=request.mode
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.post("/api/bsx/simulate", response_model=SimulateResponse)
async def simulate(
    request: SimulateRequest,
    authorization: Optional[str] = Header(None)
):
    """
    Schedule async deep EV analysis via LangGraph job.
    Returns job_id and queues simulation.
    STATUS updates posted to Team Bus (Issue #535).
    """
    # TODO: Implement subscription gating
    
    job_id = f"bsx-sim-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{os.urandom(4).hex()}"
    
    # TODO: Create job record and dispatch repository_dispatch: langgraph-execute
    # This will trigger the LangGraph executor workflow
    
    return SimulateResponse(
        job_id=job_id,
        status="queued",
        message="Simulation job queued. Check Team Bus (Issue #535) for progress updates."
    )

@app.get("/api/bsx/royalties", response_model=RoyaltiesResponse)
async def get_royalties():
    """
    Return normalized royalties/scoring table for transparency.
    """
    # TODO: Load from authoritative source
    royalties_table = {
        "front": {
            "pair": 1,
            "two_pair": 2,
            "three_of_a_kind": 3
        },
        "middle": {
            "straight": 4,
            "flush": 5,
            "full_house": 6,
            "four_of_a_kind": 7,
            "straight_flush": 8
        },
        "back": {
            "pair": 1,
            "two_pair": 2,
            "three_of_a_kind": 3,
            "straight": 4,
            "flush": 5,
            "full_house": 6,
            "four_of_a_kind": 7,
            "straight_flush": 8,
            "royal_flush": 9
        }
    }
    
    return RoyaltiesResponse(
        royalties_table=royalties_table,
        last_updated=datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    )

@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

