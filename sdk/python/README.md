# AiCan Python SDK

Official Python client library for the AiCan production API.

## Installation

```bash
pip install ./sdk/python
```

Or install from source:

```bash
cd sdk/python
pip install -e .
```

## Quick Start

```python
from aican_client import AicanClient

# Initialize client
client = AicanClient(
    base_url="https://aican-api-1074481787419.us-central1.run.app",
    api_key="your-api-key-here",  # Optional
    timeout=30.0
)

# Check health
health = client.health()
print(health)
# {'status': 'healthy', 'timestamp': '2025-11-17T...'}

# Get system info
info = client.system_info()
print(info)

# Generate Gmail draft
draft = client.generate_gmail_draft(
    to="customer@example.com",
    context="Reply to customer inquiry about product pricing",
    tone="professional",
)
print(f"Subject: {draft['subject']}")
print(f"Body: {draft['body']}")
print(f"Confidence: {draft['confidence_score']}")

# Process sales lead
lead_result = client.process_sales_lead({
    "company": "Acme Corp",
    "contact_name": "John Doe",
    "email": "john@acme.com",
    "interest": "Enterprise subscription"
})
print(lead_result)

# Generate product offer (H59 Agent)
offer = client.generate_product_offer(
    customer_profile={
        "industry": "SaaS",
        "size": "50-200 employees",
        "budget": "$10k-$50k"
    }
)
print(offer)

# Close client when done
client.close()
```

## Using Context Manager

```python
with AicanClient(base_url="https://aican-api.run.app") as client:
    health = client.health()
    print(health)
# Client is automatically closed
```

## Available Methods

### Infrastructure

- `health()` - Check API health status
- `system_info()` - Get system information
- `metrics()` - Get Prometheus metrics

### Workflows

- `execute_workflow(workflow_id, steps, ...)` - Execute a workflow
- `workflow_status(workflow_id)` - Get workflow status
- `workflow_templates()` - List available templates

### Agents

- `execute_agent(agent_id, task_type, payload, ...)` - Execute agent task

### Business Agents

- `generate_product_offer(customer_profile, ...)` - H59 Product Agent
- `process_sales_lead(lead_data)` - H60 Sales Agent
- `process_lead_taa(lead_data)` - TAA Lead Scoring

### Communication

- `generate_gmail_draft(to, context, ...)` - AI-powered email drafts
- `process_email(email_data)` - Email processing

### Social Media

- `publish_facebook(content, media_urls)` - Publish to Facebook
- `publish_instagram(content, media_urls)` - Publish to Instagram

### Integrations

- `sync_notion(operation, data)` - Notion synchronization
- `orchestrate_ceo_task(task, context)` - CEO-level orchestration

### Code Review

- `code_review(code, language, context)` - AI code review

## Error Handling

```python
from aican_client import AicanClient, AicanClientError

client = AicanClient(base_url="https://aican-api.run.app")

try:
    result = client.execute_workflow("my-workflow", steps=[...])
except AicanClientError as e:
    print(f"API Error: {e}")
```

## Configuration

### Environment Variables

You can set the base URL and API key via environment variables:

```bash
export AICAN_BASE_URL="https://aican-api-1074481787419.us-central1.run.app"
export AICAN_API_KEY="your-api-key"
```

Then in code:

```python
import os
from aican_client import AicanClient

client = AicanClient(
    base_url=os.getenv("AICAN_BASE_URL"),
    api_key=os.getenv("AICAN_API_KEY"),
)
```

## Development

### Run Tests

```bash
cd sdk/python
pip install -e ".[dev]"
pytest
```

### Code Quality

```bash
# Format code
black aican_client/

# Lint
ruff check aican_client/

# Type check
mypy aican_client/
```

## Requirements

- Python 3.10+
- httpx >= 0.27.0

## License

MIT License - see LICENSE file for details.

## Support

For issues and feature requests, please use the [GitHub issue tracker](https://github.com/A-iCan/AiCan_2.0/issues).
