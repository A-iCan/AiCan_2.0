# Binh Xap Sam Production API

## Endpoints

### POST /api/v1/arrange
Returns top-k arrangements with full statistical analysis.

**Input:**
```json
{
  "cards": ["AS", "AH", "AD", "AC", "KS", "KH", "KD", "QS", "QH", "JD", "TC", "9C", "8D"],
  "rollouts": 1000,
  "opponent_prior": "random",
  "top_k": 3
}
```

**Output:**
```json
{
  "ok": true,
  "arrangements": [
    {
      "front": ["9C", "8D", "TC"],
      "middle": ["QH", "JD", "QS", "KS", "KD"],
      "bottom": ["AS", "AH", "AD", "AC", "KH"],
      "rule_check": {
        "is_valid": true,
        "foul": false,
        "violations": []
      },
      "royalties": 0,
      "expected_score_delta": {
        "mean": 0.27,
        "ci_95_lower": 0.15,
        "ci_95_upper": 0.39,
        "variance": 1.43
      },
      "foul_risk": 0.0,
      "confidence": 0.95,
      "explanation": "Optimal arrangement maximizes EV while ensuring no foul..."
    }
  ],
  "trace_id": "abc123"
}
```

### POST /api/v1/simulate
Full distributional statistics with rollout sensitivity.

**Input:**
```json
{
  "cards": ["AS", "AH", "AD", "AC", "KS", "KH", "KD", "QS", "QH", "JD", "TC", "9C", "8D"],
  "rollouts": 5000,
  "opponent_prior": "tight"
}
```

### POST /api/v1/opponent/update
Update opponent profile after game result.

**Input:**
```json
{
  "opponent_id": "default",
  "result": {
    "front": -1,
    "middle": 2,
    "back": 1,
    "royalties": 0
  }
}
```

### GET /api/v1/opponent/:id
Get opponent profile.

**Output:**
```json
{
  "ok": true,
  "opponent_id": "default",
  "profile": {
    "prior": "random",
    "total_games": 10,
    "tendencies": {
      "strong_front_propensity": 0.3,
      "aggression_on_back": 0.5
    }
  }
}
```

## Performance Targets

- p95 latency ≤ 150ms (default rollout budget)
- p95 latency ≤ 600ms (high rollout budget)
- Request budgets enforced per call
- Graceful degradation to heuristic-only under load

## Observability

- Trace ID per request
- Structured logs (arrangement chosen, rollout count, latency)
- Error budgets and anomaly alerts
- Daily spend guardrails

