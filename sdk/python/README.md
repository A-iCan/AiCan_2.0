# AiCan Python Client

Official Python SDK for the AiCan API.

## Installation

### Prerequisites

The SDK requires the following dependencies:

```bash
pip install httpx pydantic
```

### From Source (Development)

```bash
# Install dependencies first
pip install httpx pydantic

# Then install SDK
cd sdk/python
pip install -e .
```

### From PyPI (Future)

```bash
pip install aican-client
```

## Quick Start

```python
from aican_client import AiCanClient

# Initialize client
client = AiCanClient(base_url="https://aican-api-XXX.run.app")

# Check API health
health = client.health()
print(health)  # {"status": "ok"}

# Execute a workflow
from aican_client import WorkflowRequest

workflow = WorkflowRequest(
    workflow_id="test-workflow",
    steps=[
        {"action": "process", "data": {"key": "value"}}
    ]
)
result = client.execute_workflow(workflow)
print(result)
```

## Async Usage

```python
import asyncio
from aican_client import AsyncAiCanClient

async def main():
    async with AsyncAiCanClient(base_url="https://aican-api-XXX.run.app") as client:
        health = await client.health()
        print(health)

asyncio.run(main())
```

## Examples

### Generate Product Offer (ProductAgent H59)

```python
offer_payload = {
    "product": "Enterprise Plan",
    "customer_segment": "SMB",
    "use_case": "Team collaboration"
}

offer = client.generate_product_offer(offer_payload)
print(offer)
```

### Generate Gmail Draft (EmailAgent)

```python
from aican_client import GmailDraftRequest

draft_request = GmailDraftRequest(
    to="customer@example.com",
    context="Follow up on our pricing discussion from yesterday",
    tone="professional",
    max_length=150
)

draft = client.generate_gmail_draft(draft_request)
print(f"Subject: {draft['subject']}")
print(f"Body:\n{draft['body']}")
print(f"Confidence: {draft['confidence_score']}")
```

### Code Review

```python
code = """
def calculate_total(items):
    total = 0
    for item in items:
        total = total + item['price']
    return total
"""

review = client.code_review(code, language="python")
print(review["review"])
print(review["suggestions"])
```

### Score Sales Lead (LeadScoringAgent H61)

```python
lead_data = {
    "company": "Acme Corp",
    "industry": "SaaS",
    "budget": 50000,
    "authority": "VP Engineering",
    "need": "High",
    "timeline": "Q1 2025"
}

score = client.score_lead(lead_data)
print(f"Lead Score: {score['bant_score']}/100")
print(f"Recommendation: {score['recommendation']}")
```

## API Reference

### Core Methods

- `health()` - Check API health
- `metrics()` - Get Prometheus metrics
- `system_info()` - Get system information

### Workflow Methods

- `execute_workflow(workflow: WorkflowRequest)` - Execute workflow
- `get_workflow_status(workflow_id: str)` - Get workflow status
- `list_workflow_templates()` - List available templates

### Agent Methods

- `execute_agent(agent_request: AgentRequest)` - Execute agent task

### Business Agent Methods

- `generate_product_offer(payload: dict)` - Product offer generation (H59)
- `process_sales_lead(payload: dict)` - Sales lead processing (H60)
- `score_lead(payload: dict)` - Lead scoring (H61)

### Email Methods

- `generate_gmail_draft(request: GmailDraftRequest)` - Generate Gmail draft
- `process_email(payload: dict)` - Process email

### Social Media Methods

- `publish_facebook_post(payload: dict)` - Publish to Facebook (H64)
- `publish_instagram_post(payload: dict)` - Publish to Instagram (H65)

### Code Methods

- `code_review(code: str, language: str, context: str)` - AI code review

## Error Handling

```python
from aican_client import AiCanClient, AiCanException

client = AiCanClient(base_url="https://aican-api-XXX.run.app")

try:
    result = client.execute_agent(agent_request)
except AiCanException as e:
    print(f"Error: {e}")
    print(f"Status Code: {e.status_code}")
    print(f"Response: {e.response}")
```

## Configuration

### Environment Variables

```bash
export AICAN_BASE_URL="https://aican-api-XXX.run.app"
export AICAN_API_KEY="your-api-key"  # Future: when auth is implemented
```

### Client Initialization

```python
import os

client = AiCanClient(
    base_url=os.getenv("AICAN_BASE_URL"),
    api_key=os.getenv("AICAN_API_KEY"),  # Optional
    timeout=60,  # Request timeout in seconds
    max_retries=3  # Max retry attempts
)
```

## Development

### Running Tests

```bash
cd sdk/python
pip install -e ".[dev]"
pytest tests/ -v
```

### Linting

```bash
ruff check aican_client/
black aican_client/
mypy aican_client/
```

### Building Package

```bash
pip install build
python -m build
```

## Roadmap

- [ ] Add authentication support (API key, OAuth)
- [ ] Implement pagination for list endpoints
- [ ] Add streaming support for long-running workflows
- [ ] Add CLI tool (`aican-cli`)
- [ ] Publish to PyPI

## License

MIT

## Support

- **Documentation:** https://docs.aican.dev
- **Issues:** https://github.com/A-iCan/AiCan_2.0/issues
- **Email:** engineering@aican.dev
