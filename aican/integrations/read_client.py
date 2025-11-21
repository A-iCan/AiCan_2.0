"""
AiCan Read Integration Client

Provides type-safe Python SDK for interacting with the Read (Storybook) service.
Automatically validates requests/responses and handles errors gracefully.

Usage:
    client = ReadClient()
    story = await client.generate_story(StoryRequest(
        prompt="A dragon learns to code",
        pages=8,
        style="children"
    ))

Author: AiCan 2.0 Automation
Generated: 2025-11-15
"""

from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field, HttpUrl, validator
from enum import Enum
import httpx
import structlog
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

logger = structlog.get_logger(__name__)


# ============================================================================
# Type Definitions (Mirroring TypeScript interfaces from Read project)
# ============================================================================


class StoryStyle(str, Enum):
    """Story generation styles"""

    CHILDREN = "children"
    FANTASY = "fantasy"
    EDUCATIONAL = "educational"
    ADVENTURE = "adventure"
    MYSTERY = "mystery"


class SlideData(BaseModel):
    """Individual slide/page in a story"""

    page_number: int = Field(..., description="Page number (1-indexed)")
    text: str = Field(..., description="Text content for this page")
    image_url: Optional[str] = Field(None, description="Generated image URL (Imagen 3)")
    audio_url: Optional[str] = Field(None, description="Generated audio URL (Gemini TTS)")
    duration_ms: Optional[int] = Field(None, description="Audio duration in milliseconds")

    @validator("page_number")
    def page_number_must_be_positive(cls, v):
        if v < 1:
            raise ValueError("page_number must be >= 1")
        return v


class StoryManifest(BaseModel):
    """Complete story manifest with all slides"""

    id: Optional[str] = Field(None, description="Unique story identifier")
    title: str = Field(..., description="Story title")
    slides: List[SlideData] = Field(..., description="Story slides/pages")
    total_pages: int = Field(..., description="Total number of pages")
    total_duration_ms: Optional[int] = Field(None, description="Total audio duration")
    background_music_url: Optional[str] = Field(None, description="Background music URL")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Story metadata (prompt, reading level, etc.)")

    @validator("total_pages")
    def validate_total_pages_matches_slides(cls, v, values):
        if "slides" in values and len(values["slides"]) != v:
            raise ValueError(f"total_pages ({v}) doesn't match slides count ({len(values['slides'])})")
        return v


class StoryRequest(BaseModel):
    """Request payload for story generation"""

    prompt: str = Field(..., description="Story prompt/description", min_length=10, max_length=500)
    pages: int = Field(8, description="Number of pages to generate", ge=4, le=16)
    style: StoryStyle = Field(StoryStyle.CHILDREN, description="Story style")
    language: str = Field("en", description="Language code (ISO 639-1)")
    generate_images: bool = Field(True, description="Generate images (requires Imagen 3 implementation)")
    generate_audio: bool = Field(True, description="Generate TTS audio (requires Gemini TTS implementation)")
    background_music: bool = Field(False, description="Add background music (experimental)")

    class Config:
        json_schema_extra = {
            "example": {
                "prompt": "A brave dragon learns to code Python and builds amazing things",
                "pages": 8,
                "style": "children",
                "language": "en",
                "generate_images": True,
                "generate_audio": True,
                "background_music": False,
            }
        }


class StoryResponse(BaseModel):
    """Response from story generation"""

    status: Literal["success", "error"] = Field(..., description="Generation status")
    manifest: Optional[StoryManifest] = Field(None, description="Story manifest")
    error: Optional[str] = Field(None, description="Error message if status=error")
    generation_time_ms: Optional[int] = Field(None, description="Time taken to generate")
    feature_completeness: Optional[float] = Field(
        None, description="Percentage of features actually working (0.0-1.0)"
    )
    warnings: Optional[List[str]] = Field(None, description="Warnings about missing features")


class PipelineRequest(BaseModel):
    """Request for pipeline orchestration"""

    source_url: str = Field(..., description="URL of story manifest to render")


class PipelineResponse(BaseModel):
    """Response from pipeline orchestration"""

    status: Literal["success", "error"] = Field(..., description="Pipeline status")
    manifest: Optional[StoryManifest] = Field(None, description="Processed story manifest")
    error: Optional[str] = Field(None, description="Error message if failed")
    gate_status: Optional[str] = Field(None, description="Quality gate status")


class ServiceHealth(BaseModel):
    """Health check response"""

    status: Literal["ok", "degraded", "down"] = Field(..., description="Service health status")
    service: str = Field(..., description="Service name")
    version: str = Field(..., description="Service version")
    config: Dict[str, bool] = Field(..., description="Configuration status")
    feature_completeness: Optional[float] = Field(None, description="Percentage of features working")


# ============================================================================
# Exception Classes
# ============================================================================


class ReadClientError(Exception):
    """Base exception for Read client errors"""

    pass


class ReadAPIError(ReadClientError):
    """API returned an error response"""

    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(f"Read API Error ({status_code}): {message}")


class ReadConnectionError(ReadClientError):
    """Failed to connect to Read service"""

    pass


class ReadValidationError(ReadClientError):
    """Request/response validation failed"""

    pass


class ReadFeatureNotImplementedError(ReadClientError):
    """Feature exists in API but not implemented in backend"""

    pass


# ============================================================================
# Read Client
# ============================================================================


class ReadClient:
    """
    Type-safe Python client for AiCan Read service.

    Provides automatic:
    - Request/response validation
    - Retry logic with exponential backoff
    - Feature completeness detection
    - Structured logging
    - Error handling
    """

    def __init__(
        self,
        base_url: str = "https://ai-can-read.vercel.app",
        timeout: float = 60.0,
        max_retries: int = 3,
        warn_on_incomplete_features: bool = True,
    ):
        """
        Initialize Read client.

        Args:
            base_url: Base URL of Read service (default: production Vercel deployment)
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            warn_on_incomplete_features: Log warnings about unimplemented features
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.warn_on_incomplete = warn_on_incomplete_features
        self.client = httpx.AsyncClient(timeout=timeout)
        self.logger = logger.bind(service="read_client", base_url=base_url)

        self.logger.info("read_client_initialized", timeout=timeout, max_retries=max_retries)

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(httpx.NetworkError),
    )
    async def health_check(self) -> ServiceHealth:
        """
        Check Read service health.

        Returns:
            ServiceHealth: Health status and configuration

        Raises:
            ReadConnectionError: If service is unreachable
            ReadAPIError: If API returns error
        """
        try:
            response = await self.client.get(f"{self.base_url}/api/pipeline")
            response.raise_for_status()
            data = response.json()

            # Calculate feature completeness based on config
            config = data.get("config", {})
            features_configured = sum(1 for v in config.values() if v)
            total_features = len(config) or 1
            completeness = features_configured / total_features

            health = ServiceHealth(
                status="ok" if response.status_code == 200 else "degraded",
                service=data.get("service", "AiCan Read"),
                version=data.get("version", "unknown"),
                config=config,
                feature_completeness=completeness,
            )

            self.logger.info("health_check_success", health=health.model_dump())
            return health

        except httpx.NetworkError as e:
            self.logger.error("health_check_network_error", error=str(e))
            raise ReadConnectionError(f"Cannot reach Read service at {self.base_url}") from e
        except httpx.HTTPStatusError as e:
            self.logger.error("health_check_http_error", status_code=e.response.status_code)
            raise ReadAPIError(e.response.status_code, str(e)) from e

    async def generate_story(self, request: StoryRequest) -> StoryResponse:
        """
        Generate a complete story with planning, images, and audio.

        WARNING: As of 2025-11-15, only story planning is implemented.
        Image generation and TTS features return null placeholders.

        Args:
            request: Story generation request

        Returns:
            StoryResponse: Generated story with manifest

        Raises:
            ReadAPIError: If API returns error
            ReadValidationError: If request/response validation fails
            ReadFeatureNotImplementedError: If requested features are not implemented
        """
        try:
            # Validate request
            request_data = request.model_dump()

            self.logger.info(
                "generating_story", prompt=request.prompt[:50], pages=request.pages, style=request.style
            )

            response = await self.client.post(
                f"{self.base_url}/api/generate", json=request_data, timeout=self.timeout
            )

            response.raise_for_status()
            data = response.json()

            # Parse response
            story_response = StoryResponse(**data)

            # Check for incomplete features
            if story_response.status == "success" and story_response.manifest:
                warnings = []
                manifest = story_response.manifest

                # Check if images were requested but not generated
                if request.generate_images:
                    images_present = all(slide.image_url for slide in manifest.slides)
                    if not images_present:
                        warnings.append("Image generation requested but not implemented (returns null)")

                # Check if audio was requested but not generated
                if request.generate_audio:
                    audio_present = all(slide.audio_url for slide in manifest.slides)
                    if not audio_present:
                        warnings.append("TTS audio requested but not implemented (returns null)")

                # Check background music
                if request.background_music and not manifest.background_music_url:
                    warnings.append("Background music requested but not implemented")

                if warnings:
                    story_response.warnings = warnings
                    story_response.feature_completeness = 0.2  # Only planning works

                    if self.warn_on_incomplete:
                        self.logger.warning("incomplete_features_detected", warnings=warnings)

            self.logger.info("story_generated_successfully", pages=story_response.manifest.total_pages if story_response.manifest else 0)

            return story_response

        except httpx.HTTPStatusError as e:
            error_msg = e.response.text
            self.logger.error("story_generation_failed", status_code=e.response.status_code, error=error_msg)
            raise ReadAPIError(e.response.status_code, error_msg) from e

        except Exception as e:
            self.logger.error("story_generation_exception", error=str(e), error_type=type(e).__name__)
            raise ReadValidationError(f"Story generation failed: {e}") from e

    async def orchestrate_pipeline(self, source_url: str) -> PipelineResponse:
        """
        Orchestrate full rendering pipeline.

        Args:
            source_url: URL of story manifest to render

        Returns:
            PipelineResponse: Orchestration result with quality gates

        Raises:
            ReadAPIError: If pipeline fails or RENDER_SERVICE_URL not configured
        """
        try:
            request = PipelineRequest(source_url=source_url)

            self.logger.info("orchestrating_pipeline", source_url=source_url)

            response = await self.client.post(
                f"{self.base_url}/api/pipeline", json=request.model_dump(), timeout=120.0  # Longer timeout for rendering
            )

            response.raise_for_status()
            data = response.json()

            pipeline_response = PipelineResponse(**data)

            if pipeline_response.status == "error":
                # Check for specific errors
                error = pipeline_response.error or "Unknown error"
                if "RENDER_SERVICE_URL not configured" in error:
                    raise ReadAPIError(503, "Render service not configured - requires Cloud Run/EC2 deployment")

            self.logger.info("pipeline_orchestrated", status=pipeline_response.status)
            return pipeline_response

        except httpx.HTTPStatusError as e:
            error_msg = e.response.text
            self.logger.error("pipeline_failed", status_code=e.response.status_code, error=error_msg)
            raise ReadAPIError(e.response.status_code, error_msg) from e


# ============================================================================
# Convenience Functions
# ============================================================================


async def quick_generate_story(
    prompt: str, pages: int = 8, style: str = "children", base_url: str = "https://ai-can-read.vercel.app"
) -> StoryManifest:
    """
    Quick story generation helper.

    Args:
        prompt: Story prompt
        pages: Number of pages
        style: Story style
        base_url: Read service URL

    Returns:
        StoryManifest: Generated story

    Raises:
        ReadClientError: If generation fails

    Example:
        story = await quick_generate_story("A dragon learns Python", pages=8)
        print(f"Generated {story.total_pages} pages: {story.title}")
    """
    async with ReadClient(base_url=base_url) as client:
        request = StoryRequest(prompt=prompt, pages=pages, style=StoryStyle(style))
        response = await client.generate_story(request)

        if response.status != "success" or not response.manifest:
            raise ReadClientError(f"Story generation failed: {response.error}")

        return response.manifest
