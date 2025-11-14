"""
BSX (Binh Xap Sam) API Server
FastAPI endpoints for Chinese Poker hand analysis and game simulation
"""

import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import httpx

app = FastAPI(
    title="BSX (Binh Xap Sam) API",
    description="Chinese Poker hand analysis and game simulation API",
    version="1.0.0"
)

NODE_SERVICE_BASE_URL = os.getenv("BSX_NODE_URL", "http://127.0.0.1:8004")


async def forward_post(path: str, payload: dict) -> dict:
    """Proxy POST requests to the BSX Node service."""
    url = f"{NODE_SERVICE_BASE_URL}{path}"
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as exc:
        # Bubble up status code and detail from downstream service
        detail = exc.response.json() if exc.response.content else {"detail": exc.response.text}
        raise HTTPException(status_code=exc.response.status_code, detail=detail)
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail=f"BSX solver service unavailable: {exc}")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response models
class CardModel(BaseModel):
    rank: str
    suit: str

class HandAnalysisRequest(BaseModel):
    cards: List[CardModel]

class ArrangementValidationRequest(BaseModel):
    frontHand: List[CardModel]
    middleHand: List[CardModel]
    bottomHand: List[CardModel]

class GameSimulationRequest(BaseModel):
    playerCards: List[CardModel]
    numGames: int = 100

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "bsx-api",
        "version": "1.0.0"
    }

@app.post("/api/bsx/evaluate-hand")
async def evaluate_hand(request: HandAnalysisRequest):
    """Evaluate a single hand using full Chinese Poker rules"""
    payload = {"cards": [{"rank": c.rank, "suit": c.suit} for c in request.cards]}
    return await forward_post("/api/bsx/evaluate-hand", payload)

@app.post("/api/bsx/validate-arrangement")
async def validate_arrangement(request: ArrangementValidationRequest):
    """Validate a three-hand arrangement"""
    payload = {
        "frontHand": [{"rank": c.rank, "suit": c.suit} for c in request.frontHand],
        "middleHand": [{"rank": c.rank, "suit": c.suit} for c in request.middleHand],
        "bottomHand": [{"rank": c.rank, "suit": c.suit} for c in request.bottomHand],
    }
    return await forward_post("/api/bsx/validate-arrangement", payload)

@app.post("/api/bsx/find-optimal")
async def find_optimal(request: HandAnalysisRequest):
    """Find optimal arrangement for 13 cards"""
    payload = {"cards": [{"rank": c.rank, "suit": c.suit} for c in request.cards]}
    return await forward_post("/api/bsx/find-optimal", payload)

@app.post("/api/bsx/simulate-games")
async def simulate_games(request: GameSimulationRequest):
    """Simulate multiple games and return statistics"""
    payload = {
        "playerCards": [{"rank": c.rank, "suit": c.suit} for c in request.playerCards],
        "numGames": request.numGames,
    }
    return await forward_post("/api/bsx/simulate-games", payload)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)

