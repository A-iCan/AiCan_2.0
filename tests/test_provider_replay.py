import os
import json
import pytest
from providers.base import LLMClient, LLMRequest, OpenAIProvider
from configs.settings import settings


@pytest.fixture
def temp_cassette_dir(tmp_path):
    """Create temporary directory for cassettes."""
    return str(tmp_path / "cassettes")


@pytest.fixture
def openai_provider(temp_cassette_dir):
    """Create OpenAI provider for testing."""
    return OpenAIProvider(
        api_key="test-key",
        record_dir=temp_cassette_dir,
        max_cost_usd=10.0,
    )


@pytest.mark.asyncio
async def test_provider_record_replay(openai_provider, temp_cassette_dir):
    """Test provider record and replay functionality."""
    request = LLMRequest(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "Hello"}],
        temperature=0.7,
    )
    
    # First call should make actual request and record
    response1 = await openai_provider.chat_completion(request)
    
    assert response1.content == "Mock response from OpenAI"
    assert response1.model == "gpt-3.5-turbo"
    assert response1.cost_usd is not None
    
    # Check that cassette was created
    cassettes = os.listdir(temp_cassette_dir)
    assert len(cassettes) == 1
    
    cassette_path = os.path.join(temp_cassette_dir, cassettes[0])
    with open(cassette_path, 'r') as f:
        cassette_data = json.load(f)
    
    assert cassette_data["request"]["model"] == "gpt-3.5-turbo"
    assert cassette_data["response"]["content"] == "Mock response from OpenAI"
    assert cassette_data["provider"] == "openai"
    
    # Second identical call should replay from cassette
    response2 = await openai_provider.chat_completion(request)
    
    assert response2.content == response1.content
    assert response2.model == response1.model
    
    # Should still be only one cassette file
    cassettes_after = os.listdir(temp_cassette_dir)
    assert len(cassettes_after) == 1


@pytest.mark.asyncio
async def test_provider_budget_enforcement(openai_provider):
    """Test provider budget enforcement."""
    # Set a very low budget
    openai_provider.max_cost_usd = 0.001
    
    request = LLMRequest(
        model="gpt-4",  # More expensive model
        messages=[{"role": "user", "content": "Hello"}],
    )
    
    # First call should work
    response1 = await openai_provider.chat_completion(request)
    assert response1.content is not None
    
    # Check budget status
    budget_status = openai_provider.get_budget_status()
    assert budget_status["budget_exceeded"] is True
    
    # Second call should fail due to budget
    from providers.base import BudgetExceededError
    with pytest.raises(BudgetExceededError) as exc_info:
        await openai_provider.chat_completion(request)
    
    assert "Budget exceeded" in str(exc_info.value)


@pytest.mark.asyncio
async def test_provider_budget_tracking(openai_provider):
    """Test provider budget tracking."""
    initial_status = openai_provider.get_budget_status()
    assert initial_status["total_cost_usd"] == 0.0
    assert initial_status["call_count"] == 0
    
    request = LLMRequest(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "Hello"}],
    )
    
    await openai_provider.chat_completion(request)
    
    status_after = openai_provider.get_budget_status()
    assert status_after["total_cost_usd"] > 0
    assert status_after["call_count"] == 1
    assert status_after["average_cost_per_call"] > 0
    assert status_after["remaining_budget_usd"] < initial_status["remaining_budget_usd"]


@pytest.mark.asyncio
async def test_provider_different_requests_different_cassettes(openai_provider, temp_cassette_dir):
    """Test that different requests create different cassettes."""
    request1 = LLMRequest(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "Hello"}],
        temperature=0.7,
    )
    
    request2 = LLMRequest(
        model="gpt-4",
        messages=[{"role": "user", "content": "Hello"}],
        temperature=0.7,
    )
    
    await openai_provider.chat_completion(request1)
    await openai_provider.chat_completion(request2)
    
    cassettes = os.listdir(temp_cassette_dir)
    assert len(cassettes) == 2  # Different models should create different cassettes


@pytest.mark.asyncio
async def test_provider_same_request_parameters_same_cassette(openai_provider, temp_cassette_dir):
    """Test that identical requests use the same cassette."""
    request1 = LLMRequest(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "Hello"}],
        temperature=0.7,
    )
    
    request2 = LLMRequest(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "Hello"}],
        temperature=0.7,
    )
    
    await openai_provider.chat_completion(request1)
    await openai_provider.chat_completion(request2)
    
    cassettes = os.listdir(temp_cassette_dir)
    assert len(cassettes) == 1  # Same requests should reuse cassette


@pytest.mark.asyncio
async def test_provider_replay_disabled(temp_cassette_dir):
    """Test provider with replay disabled."""
    provider = OpenAIProvider(
        api_key="test-key",
        record_dir=temp_cassette_dir,
        replay_enabled=False,
        max_cost_usd=10.0,
    )
    
    request = LLMRequest(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "Hello"}],
    )
    
    # First call
    response1 = await provider.chat_completion(request)
    
    # Second call should make another request (not replay)
    response2 = await provider.chat_completion(request)
    
    # Both should succeed but be separate requests
    assert response1.content is not None
    assert response2.content is not None
    
    # Should have 2 cassette files since replay is disabled
    cassettes = os.listdir(temp_cassette_dir)
    assert len(cassettes) == 2


@pytest.mark.asyncio
async def test_provider_record_disabled(temp_cassette_dir):
    """Test provider with recording disabled."""
    provider = OpenAIProvider(
        api_key="test-key",
        record_dir=temp_cassette_dir,
        record_enabled=False,
        max_cost_usd=10.0,
    )
    
    request = LLMRequest(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "Hello"}],
    )
    
    response = await provider.chat_completion(request)
    
    assert response.content is not None
    
    # Should have no cassette files since recording is disabled
    cassettes = os.listdir(temp_cassette_dir)
    assert len(cassettes) == 0


@pytest.mark.asyncio
async def test_provider_health_check(openai_provider):
    """Test provider health check."""
    health = await openai_provider.health_check()
    
    assert health["provider"] == "openai"
    assert health["status"] == "healthy"
    assert "budget_status" in health
    assert health["record_enabled"] is True
    assert health["replay_enabled"] is True
    assert "timestamp" in health


@pytest.mark.asyncio
async def test_provider_budget_reset(openai_provider):
    """Test provider budget reset functionality."""
    request = LLMRequest(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "Hello"}],
    )
    
    await openai_provider.chat_completion(request)
    
    # Check that cost was tracked
    status_before = openai_provider.get_budget_status()
    assert status_before["total_cost_usd"] > 0
    assert status_before["call_count"] > 0
    
    # Reset budget
    openai_provider.reset_budget()
    
    # Check that budget was reset
    status_after = openai_provider.get_budget_status()
    assert status_after["total_cost_usd"] == 0.0
    assert status_after["call_count"] == 0
    assert status_after["average_cost_per_call"] == 0.0


def test_openai_cost_calculation():
    """Test OpenAI cost calculation."""
    provider = OpenAIProvider(api_key="test-key")
    
    # Test gpt-3.5-turbo cost calculation
    cost = provider._calculate_cost_from_usage("gpt-3.5-turbo", 1000, 500)
    expected_cost = (1000 / 1000) * 0.0015 + (500 / 1000) * 0.002
    assert abs(cost - expected_cost) < 0.0001
    
    # Test gpt-4 cost calculation
    cost = provider._calculate_cost_from_usage("gpt-4", 1000, 500)
    expected_cost = (1000 / 1000) * 0.03 + (500 / 1000) * 0.06
    assert abs(cost - expected_cost) < 0.0001
    
    # Test unknown model (should return 0)
    cost = provider._calculate_cost_from_usage("unknown-model", 1000, 500)
    assert cost == 0.0


def test_request_hash_generation():
    """Test request hash generation for deterministic caching."""
    provider = OpenAIProvider(api_key="test-key")
    
    request1 = LLMRequest(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "Hello"}],
        temperature=0.7,
    )
    
    request2 = LLMRequest(
        model="gpt-3.5-turbo", 
        messages=[{"role": "user", "content": "Hello"}],
        temperature=0.7,
    )
    
    request3 = LLMRequest(
        model="gpt-4",  # Different model
        messages=[{"role": "user", "content": "Hello"}],
        temperature=0.7,
    )
    
    hash1 = provider._generate_request_hash(request1)
    hash2 = provider._generate_request_hash(request2)
    hash3 = provider._generate_request_hash(request3)
    
    # Same requests should have same hash
    assert hash1 == hash2
    
    # Different requests should have different hash
    assert hash1 != hash3