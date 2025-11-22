"""
Integration Tests for AiCan Read Service

Tests the Python SDK against the actual Read service to verify:
- Health checks work
- Story generation works (accounting for incomplete features)
- Pipeline orchestration works
- Error handling is proper
- Type validation is correct

Author: AiCan 2.0 Automation
Generated: 2025-11-15
"""

import pytest
import pytest_asyncio
import asyncio
from aican.integrations import ReadClient, StoryRequest, StoryResponse, StoryStyle
from aican.integrations.read_client import (
    ReadAPIError,
    ReadConnectionError,
    ServiceHealth,
    quick_generate_story,
)


# Skip integration tests by default (require network access)
pytestmark = pytest.mark.integration


@pytest.fixture
def read_base_url():
    """Base URL for Read service (can be overridden via env var)"""
    import os

    return os.getenv("READ_SERVICE_URL", "https://ai-can-read.vercel.app")


@pytest_asyncio.fixture
async def read_client(read_base_url):
    """Create Read client for tests"""
    client = ReadClient(base_url=read_base_url, timeout=60.0)
    yield client
    await client.close()


class TestReadClientHealthChecks:
    """Test suite for health check functionality"""

    @pytest.mark.asyncio
    async def test_health_check_success(self, read_client):
        """Test successful health check"""
        health = await read_client.health_check()

        assert isinstance(health, ServiceHealth)
        assert health.status in ["ok", "degraded"]
        assert health.service
        assert health.version
        assert isinstance(health.config, dict)

    @pytest.mark.asyncio
    async def test_health_check_feature_completeness(self, read_client):
        """Test health check reports feature completeness"""
        health = await read_client.health_check()

        assert health.feature_completeness is not None
        assert 0.0 <= health.feature_completeness <= 1.0

        # Log for informational purposes
        print(f"Read service feature completeness: {health.feature_completeness * 100:.1f}%")


class TestReadClientStoryGeneration:
    """Test suite for story generation"""

    @pytest.mark.asyncio
    async def test_generate_story_basic(self, read_client):
        """Test basic story generation"""
        request = StoryRequest(
            prompt="A friendly robot learns to paint",
            pages=4,  # Small for faster testing
            style=StoryStyle.CHILDREN,
            generate_images=False,  # Don't request images since not implemented
            generate_audio=False,  # Don't request audio since not implemented
        )

        response = await read_client.generate_story(request)

        assert isinstance(response, StoryResponse)
        assert response.status == "success"
        assert response.manifest is not None
        assert response.manifest.total_pages == 4
        assert len(response.manifest.slides) == 4

    @pytest.mark.asyncio
    async def test_generate_story_with_images_detects_incomplete(self, read_client):
        """Test that requesting images triggers warning about incomplete features"""
        request = StoryRequest(
            prompt="A dragon learns Python programming",
            pages=4,
            style=StoryStyle.CHILDREN,
            generate_images=True,  # Request images (not implemented)
            generate_audio=False,
        )

        response = await read_client.generate_story(request)

        # Should succeed but with warnings
        assert response.status == "success"
        assert response.warnings is not None
        assert any("image" in w.lower() for w in response.warnings)
        assert response.feature_completeness is not None
        assert response.feature_completeness < 1.0

    @pytest.mark.asyncio
    async def test_generate_story_with_audio_detects_incomplete(self, read_client):
        """Test that requesting audio triggers warning about incomplete features"""
        request = StoryRequest(
            prompt="A brave knight saves the kingdom",
            pages=4,
            style=StoryStyle.ADVENTURE,
            generate_images=False,
            generate_audio=True,  # Request audio (not implemented)
        )

        response = await read_client.generate_story(request)

        # Should succeed but with warnings
        assert response.status == "success"
        assert response.warnings is not None
        assert any("audio" in w.lower() or "tts" in w.lower() for w in response.warnings)

    @pytest.mark.asyncio
    async def test_generate_story_validation(self, read_client):
        """Test request validation works"""
        # Test invalid page count (too few)
        with pytest.raises(Exception):  # Pydantic validation error
            StoryRequest(prompt="Test", pages=2)  # Less than minimum of 4

        # Test invalid page count (too many)
        with pytest.raises(Exception):
            StoryRequest(prompt="Test", pages=20)  # More than maximum of 16

        # Test prompt too short
        with pytest.raises(Exception):
            StoryRequest(prompt="Hi", pages=8)  # Less than 10 chars

    @pytest.mark.asyncio
    async def test_quick_generate_helper(self, read_base_url):
        """Test convenience function for quick generation"""
        manifest = await quick_generate_story(
            prompt="A helpful AI assistant learns to be kind",
            pages=4,
            style="children",
            base_url=read_base_url,
        )

        assert manifest.total_pages == 4
        assert len(manifest.slides) == 4
        assert manifest.title


class TestReadClientErrorHandling:
    """Test suite for error handling"""

    @pytest.mark.asyncio
    async def test_invalid_base_url_raises_connection_error(self):
        """Test that invalid URL raises proper error"""
        client = ReadClient(base_url="https://invalid-url-that-does-not-exist.com")

        with pytest.raises(ReadConnectionError):
            await client.health_check()

        await client.close()

    @pytest.mark.asyncio
    async def test_context_manager(self, read_base_url):
        """Test client works as async context manager"""
        async with ReadClient(base_url=read_base_url) as client:
            health = await client.health_check()
            assert health.status in ["ok", "degraded"]

        # Client should be closed after context exit


class TestReadClientTypeValidation:
    """Test suite for type validation and pydantic integration"""

    def test_story_style_enum(self):
        """Test StoryStyle enum"""
        assert StoryStyle.CHILDREN == "children"
        assert StoryStyle.FANTASY == "fantasy"
        assert StoryStyle.EDUCATIONAL == "educational"
        assert StoryStyle.ADVENTURE == "adventure"
        assert StoryStyle.MYSTERY == "mystery"

    def test_request_model_validation(self):
        """Test StoryRequest validation"""
        # Valid request
        request = StoryRequest(
            prompt="A cat learns quantum physics", pages=8, style=StoryStyle.EDUCATIONAL
        )
        assert request.prompt == "A cat learns quantum physics"
        assert request.pages == 8
        assert request.style == StoryStyle.EDUCATIONAL

        # Test defaults
        request2 = StoryRequest(prompt="Default test story for validation")
        assert request2.pages == 8  # Default
        assert request2.style == StoryStyle.CHILDREN  # Default
        assert request2.language == "en"  # Default

    def test_response_model_validation(self):
        """Test StoryResponse validation"""
        # Test success response
        response = StoryResponse(status="success", manifest=None, generation_time_ms=1000)
        assert response.status == "success"

        # Test error response
        error_response = StoryResponse(
            status="error", error="Something went wrong", manifest=None
        )
        assert error_response.status == "error"
        assert error_response.error == "Something went wrong"


@pytest.mark.skipif(
    True, reason="Pipeline requires RENDER_SERVICE_URL to be configured (not available in all envs)"
)
class TestReadClientPipeline:
    """Test suite for pipeline orchestration (requires render service)"""

    @pytest.mark.asyncio
    async def test_pipeline_orchestration(self, read_client):
        """Test pipeline orchestration endpoint"""
        # This test is skipped by default because it requires
        # RENDER_SERVICE_URL to be configured in the deployment

        response = await read_client.orchestrate_pipeline(
            source_url="https://example.com/story.json"
        )

        assert response.status in ["success", "error"]


if __name__ == "__main__":
    # Allow running tests directly
    pytest.main([__file__, "-v", "-s"])
