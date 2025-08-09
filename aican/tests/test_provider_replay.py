import os
import json
import pytest
import asyncio
from pathlib import Path
from aican.providers.base import (
    LLMClient,
    LLMRequest,
    LLMResponse,
    RecordReplayClient,
    MockLLMClient,
    BudgetLimits,
    BudgetExceededError
)
from aican.config.settings import settings


@pytest.fixture
def temp_recording_dir(tmp_path):
    """Create a temporary directory for recordings."""
    return str(tmp_path / "test_recordings")


@pytest.fixture
def mock_client():
    """Create a mock LLM client for testing."""
    return MockLLMClient(delay=0.01)  # Small delay for testing


@pytest.fixture
def sample_request():
    """Create a sample LLM request for testing."""
    return LLMRequest(
        model="test-model",
        messages=[
            {"role": "user", "content": "Hello, how are you?"}
        ],
        max_tokens=100,
        temperature=0.7
    )


@pytest.mark.asyncio
async def test_mock_client_basic(mock_client, sample_request):
    """Test basic functionality of the mock client."""
    response = await mock_client.chat_completion(sample_request)
    
    assert isinstance(response, LLMResponse)
    assert response.model == "test-model"
    assert "Mock response" in response.content
    assert response.usage["total_tokens"] == 100
    assert response.metadata["mock"] is True


@pytest.mark.asyncio
async def test_record_mode(mock_client, sample_request, temp_recording_dir):
    """Test recording mode functionality."""
    record_client = RecordReplayClient(
        client=mock_client,
        recording_dir=temp_recording_dir,
        mode="record"
    )
    
    # Make a request in record mode
    response = await record_client.chat_completion(sample_request)
    
    assert isinstance(response, LLMResponse)
    
    # Check that recording was saved
    recording_dir = Path(temp_recording_dir)
    assert recording_dir.exists()
    
    recording_files = list(recording_dir.glob("*.json"))
    assert len(recording_files) == 1
    
    # Verify recording content
    with open(recording_files[0]) as f:
        recording_data = json.load(f)
    
    assert "request" in recording_data
    assert "response" in recording_data
    assert recording_data["request"]["model"] == "test-model"
    assert recording_data["response"]["model"] == "test-model"


@pytest.mark.asyncio
async def test_replay_mode(mock_client, sample_request, temp_recording_dir):
    """Test replay mode functionality."""
    # First, create a recording
    record_client = RecordReplayClient(
        client=mock_client,
        recording_dir=temp_recording_dir,
        mode="record"
    )
    
    original_response = await record_client.chat_completion(sample_request)
    
    # Now test replay mode
    replay_client = RecordReplayClient(
        client=mock_client,
        recording_dir=temp_recording_dir,
        mode="replay"
    )
    
    # This should return the recorded response, not make a new call
    replayed_response = await replay_client.chat_completion(sample_request)
    
    assert replayed_response.content == original_response.content
    assert replayed_response.model == original_response.model
    assert replayed_response.usage == original_response.usage


@pytest.mark.asyncio
async def test_replay_mode_missing_recording(mock_client, temp_recording_dir):
    """Test replay mode when recording is missing."""
    replay_client = RecordReplayClient(
        client=mock_client,
        recording_dir=temp_recording_dir,
        mode="replay"
    )
    
    request = LLMRequest(
        model="test-model",
        messages=[{"role": "user", "content": "This was never recorded"}]
    )
    
    with pytest.raises(Exception) as exc_info:
        await replay_client.chat_completion(request)
    
    assert "No recording found" in str(exc_info.value)


@pytest.mark.asyncio
async def test_live_mode(mock_client, sample_request, temp_recording_dir):
    """Test live mode (no recording or replay)."""
    live_client = RecordReplayClient(
        client=mock_client,
        recording_dir=temp_recording_dir,
        mode="live"
    )
    
    response = await live_client.chat_completion(sample_request)
    
    assert isinstance(response, LLMResponse)
    
    # Should not create any recordings in live mode
    recording_dir = Path(temp_recording_dir)
    if recording_dir.exists():
        recording_files = list(recording_dir.glob("*.json"))
        assert len(recording_files) == 0


@pytest.mark.asyncio
async def test_budget_limits_token_limit(mock_client, sample_request, temp_recording_dir):
    """Test budget limits - token limit."""
    client = RecordReplayClient(
        client=mock_client,
        recording_dir=temp_recording_dir,
        mode="live"
    )
    
    # Set a very low token limit
    budget_limits = BudgetLimits(max_tokens_per_hour=50)
    client.set_budget_limits(budget_limits)
    
    # First request should succeed (50 tokens available, 25 estimated for request)
    await client.chat_completion(sample_request)
    
    # Second request should fail (would exceed limit)
    with pytest.raises(BudgetExceededError) as exc_info:
        await client.chat_completion(sample_request)
    
    assert "Token limit exceeded" in str(exc_info.value)


@pytest.mark.asyncio
async def test_budget_limits_cost_limit(mock_client, sample_request, temp_recording_dir):
    """Test budget limits - cost limit."""
    client = RecordReplayClient(
        client=mock_client,
        recording_dir=temp_recording_dir,
        mode="live"
    )
    
    # Set a very low cost limit
    budget_limits = BudgetLimits(max_cost_per_hour=0.001)  # $0.001
    client.set_budget_limits(budget_limits)
    
    # First request should succeed
    await client.chat_completion(sample_request)
    
    # Second request should fail (would exceed cost limit)
    with pytest.raises(BudgetExceededError) as exc_info:
        await client.chat_completion(sample_request)
    
    assert "Cost limit exceeded" in str(exc_info.value)


@pytest.mark.asyncio
async def test_budget_limits_request_limit(mock_client, sample_request, temp_recording_dir):
    """Test budget limits - request limit."""
    client = RecordReplayClient(
        client=mock_client,
        recording_dir=temp_recording_dir,
        mode="live"
    )
    
    # Set a very low request limit
    budget_limits = BudgetLimits(max_requests_per_hour=1)
    client.set_budget_limits(budget_limits)
    
    # First request should succeed
    await client.chat_completion(sample_request)
    
    # Second request should fail
    with pytest.raises(BudgetExceededError) as exc_info:
        await client.chat_completion(sample_request)
    
    assert "Request limit exceeded" in str(exc_info.value)


@pytest.mark.asyncio
async def test_usage_tracking(mock_client, sample_request, temp_recording_dir):
    """Test usage tracking functionality."""
    client = RecordReplayClient(
        client=mock_client,
        recording_dir=temp_recording_dir,
        mode="live"
    )
    
    # Initial usage should be zero
    stats = client.get_usage_stats()
    assert stats["tokens_used"] == 0
    assert stats["cost_accumulated"] == 0.0
    assert stats["requests_made"] == 0
    
    # Make a request
    await client.chat_completion(sample_request)
    
    # Usage should be updated
    stats = client.get_usage_stats()
    assert stats["tokens_used"] == 100  # From mock response
    assert stats["cost_accumulated"] > 0
    assert stats["requests_made"] == 1
    
    # Reset usage tracking
    client.reset_usage_tracking()
    stats = client.get_usage_stats()
    assert stats["tokens_used"] == 0
    assert stats["cost_accumulated"] == 0.0
    assert stats["requests_made"] == 0


@pytest.mark.asyncio
async def test_deterministic_recording_paths(mock_client, temp_recording_dir):
    """Test that identical requests generate the same recording path."""
    client = RecordReplayClient(
        client=mock_client,
        recording_dir=temp_recording_dir,
        mode="record"
    )
    
    request1 = LLMRequest(
        model="test",
        messages=[{"role": "user", "content": "Hello"}],
        temperature=0.5
    )
    
    request2 = LLMRequest(
        model="test",
        messages=[{"role": "user", "content": "Hello"}],
        temperature=0.5
    )
    
    # Identical requests should generate the same path
    path1 = client._get_recording_path(request1)
    path2 = client._get_recording_path(request2)
    assert path1 == path2
    
    # Different requests should generate different paths
    request3 = LLMRequest(
        model="test",
        messages=[{"role": "user", "content": "Different"}],
        temperature=0.5
    )
    
    path3 = client._get_recording_path(request3)
    assert path1 != path3


@pytest.mark.asyncio
async def test_client_cost_calculation():
    """Test cost calculation in mock client."""
    client = MockLLMClient()
    cost_per_token = client.get_cost_per_token("test-model")
    
    assert isinstance(cost_per_token, float)
    assert cost_per_token > 0


@pytest.mark.asyncio
async def test_concurrent_requests(mock_client, temp_recording_dir):
    """Test handling concurrent requests."""
    client = RecordReplayClient(
        client=mock_client,
        recording_dir=temp_recording_dir,
        mode="live"
    )
    
    # Create multiple requests
    requests = [
        LLMRequest(
            model="test-model",
            messages=[{"role": "user", "content": f"Request {i}"}]
        )
        for i in range(5)
    ]
    
    # Execute them concurrently
    tasks = [client.chat_completion(req) for req in requests]
    responses = await asyncio.gather(*tasks)
    
    assert len(responses) == 5
    for response in responses:
        assert isinstance(response, LLMResponse)
    
    # Check usage tracking
    stats = client.get_usage_stats()
    assert stats["requests_made"] == 5
    assert stats["tokens_used"] == 500  # 5 requests * 100 tokens each


if __name__ == "__main__":
    pytest.main([__file__, "-v"])