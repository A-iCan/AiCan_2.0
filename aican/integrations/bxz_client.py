"""
BXZ GTO API Client
Python integration layer for the V6 Game Theory Optimal poker analysis service.

This client provides access to:
- Game analysis (/analyze): Find optimal card arrangements
- Scoring (/score): Score head-to-head matchups
- Expected value (/ev): Monte Carlo EV estimation

The BXZ service runs as a separate Cloud Run microservice.
"""

import logging
from typing import Any, Dict, List, Optional

import httpx
from pydantic import BaseModel, Field
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)


# Request Models
class AnalyzeRequest(BaseModel):
    """Request for analyzing a 13-card hand"""

    cards: List[str] = Field(..., description="13 cards in format like '2C', 'AH', 'KS'")
    beam: Optional[Dict[str, int]] = Field(
        default=None, description="Beam search parameters (backTopK, middleTopK)"
    )


class ScoreRequest(BaseModel):
    """Request for scoring two arrangements head-to-head"""

    mine: Dict[str, List[Any]] = Field(..., description="My arrangement (back, middle, front)")
    opp: Dict[str, List[Any]] = Field(
        ..., description="Opponent arrangement (back, middle, front)"
    )
    profile: Optional[str] = Field(default=None, description="Scoring profile name")


class EVRequest(BaseModel):
    """Request for estimating expected value"""

    mine: Dict[str, List[Any]] = Field(..., description="My arrangement (back, middle, front)")
    samples: Optional[int] = Field(default=1000, description="Number of Monte Carlo samples")
    profile: Optional[str] = Field(default=None, description="Scoring profile name")


# Response Models
class AnalyzeResponse(BaseModel):
    """Response from analyze endpoint"""

    count: int = Field(..., description="Number of legal arrangements found")
    best: Dict[str, Any] = Field(..., description="Best arrangement")
    legal: bool = Field(..., description="Whether best arrangement is legal")


class ScoreResponse(BaseModel):
    """Response from score endpoint"""

    total: float = Field(..., description="Total score")
    scoop: int = Field(..., description="1 if scoop, 0 otherwise")
    back: float = Field(..., description="Back row score")
    middle: float = Field(..., description="Middle row score")
    front: float = Field(..., description="Front row score")


class EVResponse(BaseModel):
    """Response from EV endpoint"""

    mean: float = Field(..., description="Mean expected value")
    sd: float = Field(..., description="Standard deviation")
    n: int = Field(..., description="Number of samples")
    pScoop: float = Field(..., description="Probability of scoop")


class BXZClient:
    """
    Client for interacting with the BXZ GTO API service.

    The BXZ API provides game-theory optimal poker analysis including:
    - Deterministic enumeration of legal arrangements
    - Head-to-head scoring
    - Monte Carlo expected value estimation

    Usage:
        client = BXZClient("https://bxz-api-xxx.run.app")
        result = await client.analyze(["2C", "3D", ...])
    """

    def __init__(self, base_url: str, timeout: float = 30.0):
        """
        Initialize BXZ client.

        Args:
            base_url: Base URL of BXZ API service (e.g., https://bxz-api-xxx.run.app)
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.client = httpx.AsyncClient(timeout=self.timeout)

    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def health_check(self) -> Dict[str, Any]:
        """
        Check if BXZ service is healthy.

        Returns:
            Health status dictionary

        Raises:
            httpx.HTTPError: If health check fails
        """
        try:
            response = await self.client.get(f"{self.base_url}/health")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"BXZ health check failed: {e}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def analyze(
        self, cards: List[str], beam: Optional[Dict[str, int]] = None
    ) -> AnalyzeResponse:
        """
        Analyze a 13-card hand and find optimal arrangement.

        Args:
            cards: List of 13 cards in format ['2C', 'AH', 'KS', ...]
            beam: Optional beam search parameters {backTopK: int, middleTopK: int}

        Returns:
            AnalyzeResponse with count, best arrangement, and legality

        Raises:
            httpx.HTTPError: If request fails
            ValueError: If cards are invalid
        """
        request = AnalyzeRequest(cards=cards, beam=beam)

        try:
            response = await self.client.post(
                f"{self.base_url}/analyze", json=request.model_dump(exclude_none=True)
            )
            response.raise_for_status()
            return AnalyzeResponse(**response.json())
        except httpx.HTTPStatusError as e:
            logger.error(f"BXZ analyze failed: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"BXZ analyze error: {e}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def score(
        self,
        mine: Dict[str, List[Any]],
        opp: Dict[str, List[Any]],
        profile: Optional[str] = None,
    ) -> ScoreResponse:
        """
        Score two arrangements head-to-head.

        Args:
            mine: My arrangement with keys 'back', 'middle', 'front'
            opp: Opponent arrangement with keys 'back', 'middle', 'front'
            profile: Optional scoring profile name (default: 'closed-face')

        Returns:
            ScoreResponse with total, scoop, and row scores

        Raises:
            httpx.HTTPError: If request fails
        """
        request = ScoreRequest(mine=mine, opp=opp, profile=profile)

        try:
            response = await self.client.post(
                f"{self.base_url}/score", json=request.model_dump(exclude_none=True)
            )
            response.raise_for_status()
            return ScoreResponse(**response.json())
        except httpx.HTTPStatusError as e:
            logger.error(f"BXZ score failed: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"BXZ score error: {e}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def estimate_ev(
        self,
        mine: Dict[str, List[Any]],
        samples: int = 1000,
        profile: Optional[str] = None,
    ) -> EVResponse:
        """
        Estimate expected value using Monte Carlo simulation.

        Args:
            mine: My arrangement with keys 'back', 'middle', 'front'
            samples: Number of Monte Carlo samples (default: 1000, max: 10000)
            profile: Optional scoring profile name (default: 'closed-face')

        Returns:
            EVResponse with mean, standard deviation, sample count, and scoop probability

        Raises:
            httpx.HTTPError: If request fails
            ValueError: If samples > 10000
        """
        if samples > 10000:
            raise ValueError("Maximum 10000 samples allowed")

        request = EVRequest(mine=mine, samples=samples, profile=profile)

        try:
            response = await self.client.post(
                f"{self.base_url}/ev", json=request.model_dump(exclude_none=True)
            )
            response.raise_for_status()
            return EVResponse(**response.json())
        except httpx.HTTPStatusError as e:
            logger.error(f"BXZ EV estimation failed: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"BXZ EV error: {e}")
            raise


# Factory function
def create_bxz_client(
    base_url: Optional[str] = None, timeout: float = 30.0
) -> BXZClient:
    """
    Factory function to create BXZ client with environment-based configuration.

    Args:
        base_url: Optional override for BXZ service URL
        timeout: Request timeout in seconds

    Returns:
        Configured BXZClient instance

    Environment Variables:
        BXZ_API_URL: Base URL of BXZ service (required if base_url not provided)
    """
    import os

    if base_url is None:
        base_url = os.getenv("BXZ_API_URL")
        if not base_url:
            raise ValueError(
                "BXZ_API_URL environment variable must be set or base_url provided"
            )

    return BXZClient(base_url=base_url, timeout=timeout)
