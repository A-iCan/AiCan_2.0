import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_advise_valid_cards():
    """Test advise endpoint with valid 13-card input."""
    response = client.post(
        "/api/bsx/advise",
        json={
            "cards": ["AS", "AH", "AD", "AC", "KS", "KH", "KD", "QS", "QH", "JD", "TC", "9C", "8D"],
            "mode": "ultra"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "arrangement" in data
    assert data["arrangement"]["foul"] == False
    assert len(data["arrangement"]["front"]) == 3
    assert len(data["arrangement"]["middle"]) == 5
    assert len(data["arrangement"]["back"]) == 5
    assert "explanation" in data["arrangement"]

def test_advise_duplicate_cards():
    """Test foul-proofing: reject duplicate cards."""
    response = client.post(
        "/api/bsx/advise",
        json={
            "cards": ["AS", "AS", "AD", "AC", "KS", "KH", "KD", "QS", "QH", "JD", "TC", "9C", "8D"],
            "mode": "ultra"
        }
    )
    assert response.status_code == 422  # Validation error

def test_advise_invalid_card_count():
    """Test foul-proofing: reject invalid card count."""
    response = client.post(
        "/api/bsx/advise",
        json={
            "cards": ["AS", "AH", "AD"],
            "mode": "ultra"
        }
    )
    assert response.status_code == 422

def test_advise_foul_detection():
    """Test that API never returns foul arrangements (hard gate)."""
    # This test will need actual foul detection logic
    # For now, we verify the endpoint structure
    response = client.post(
        "/api/bsx/advise",
        json={
            "cards": ["AS", "AH", "AD", "AC", "KS", "KH", "KD", "QS", "QH", "JD", "TC", "9C", "8D"],
            "mode": "ultra"
        }
    )
    assert response.status_code == 200
    data = response.json()
    # Hard gate: arrangement must never be foul
    assert data["arrangement"]["foul"] == False

def test_simulate_valid_request():
    """Test simulate endpoint with valid parameters."""
    response = client.post(
        "/api/bsx/simulate",
        json={
            "cards": ["AS", "AH", "AD", "AC", "KS", "KH", "KD", "QS", "QH", "JD", "TC", "9C", "8D"],
            "rollouts": 1000,
            "players": 4
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "job_id" in data
    assert data["status"] == "queued"
    assert "message" in data

def test_simulate_invalid_rollouts():
    """Test simulate endpoint rejects invalid rollouts."""
    response = client.post(
        "/api/bsx/simulate",
        json={
            "cards": ["AS", "AH", "AD", "AC", "KS", "KH", "KD", "QS", "QH", "JD", "TC", "9C", "8D"],
            "rollouts": 50,  # Below minimum
            "players": 4
        }
    )
    assert response.status_code == 422

def test_royalties_endpoint():
    """Test royalties endpoint returns normalized table."""
    response = client.get("/api/bsx/royalties")
    assert response.status_code == 200
    data = response.json()
    assert "royalties_table" in data
    assert "last_updated" in data
    assert "front" in data["royalties_table"]
    assert "middle" in data["royalties_table"]
    assert "back" in data["royalties_table"]

def test_health_endpoint():
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data

def test_royalties_table_completeness():
    """Test that royalties table covers all required hand types."""
    response = client.get("/api/bsx/royalties")
    assert response.status_code == 200
    data = response.json()
    table = data["royalties_table"]
    
    # Verify front hand royalties
    assert "pair" in table["front"]
    assert "two_pair" in table["front"]
    assert "three_of_a_kind" in table["front"]
    
    # Verify middle hand royalties
    assert "straight" in table["middle"]
    assert "flush" in table["middle"]
    assert "full_house" in table["middle"]
    assert "four_of_a_kind" in table["middle"]
    assert "straight_flush" in table["middle"]
    
    # Verify back hand royalties (includes all)
    assert "pair" in table["back"]
    assert "royal_flush" in table["back"]

def test_explanation_present():
    """Test that each Ultra response includes explanation."""
    response = client.post(
        "/api/bsx/advise",
        json={
            "cards": ["AS", "AH", "AD", "AC", "KS", "KH", "KD", "QS", "QH", "JD", "TC", "9C", "8D"],
            "mode": "ultra"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "explanation" in data["arrangement"]
    assert len(data["arrangement"]["explanation"]) > 0
    # Explanation should be human-readable (one paragraph)
    assert len(data["arrangement"]["explanation"]) < 500

