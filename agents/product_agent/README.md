# ProductAgent (H59) - Content Generation with Vertex AI

## Overview

The ProductAgent is a content generation orchestrator that transforms product specifications into monetizable customer-facing assets using **Google Cloud Vertex AI**.

**Key Features:**
- LLM-powered content generation using Gemini 1.5 Flash
- Uses GCP subscription quota (not pay-per-token APIs)
- Graceful fallback to template-based generation
- Validation guardrails for content quality
- Data-grounded from YAML product specifications

## Architecture

```
ProductAgent
├── ContentGenerator (Vertex AI integration)
│   ├── generate_marketing_copy()  → Gemini 1.5 Flash
│   └── generate_documentation()   → Gemini 1.5 Flash
├── SpecValidator (Quality guardrails)
└── Product Specs (YAML data grounding)
```

## Setup

### 1. Install Dependencies

```bash
pip install -r agents/product_agent/requirements.txt
```

### 2. Configure GCP Authentication

**Option A: Application Default Credentials (Recommended)**
```bash
gcloud auth application-default login
export GCP_PROJECT_ID="your-gcp-project-id"
```

**Option B: Service Account**
```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account-key.json"
export GCP_PROJECT_ID="your-gcp-project-id"
```

### 3. Enable Vertex AI API

```bash
gcloud services enable aiplatform.googleapis.com --project=your-gcp-project-id
```

## Usage

### Basic Example

```python
from agents.product_agent import ProductAgent

# Initialize with GCP project
agent = ProductAgent(
    project_id="your-gcp-project-id",
    location="us-central1"  # Or your preferred region
)

# Generate marketing copy
result = agent.run_content_workflow(
    product_id="product_alpha",
    content_type="marketing"
)

print(result['draft']['headline'])
print(result['draft']['body'])
print(result['draft']['cta'])
```

### Generate Documentation

```python
result = agent.run_content_workflow(
    product_id="product_gamma",
    content_type="documentation"
)

print(result['draft']['overview'])
for feature in result['draft']['features']:
    print(f"- {feature['name']}: {feature['description']}")
```

## Product Specification Format

Product specs are stored in `data/product_spec.yaml`:

```yaml
product_alpha:
  features:
    - "AI-powered storybook generation"
    - "Multi-agent Bus v3 coordination"
    - "Real-time collaboration"
  price: 49
  category: "AI Content Tools"
  description: "Enterprise-grade AI content generation platform"
```

## Cost Optimization

The ProductAgent uses **Gemini 1.5 Flash** (`gemini-1.5-flash-002`), which is:
- **50% cheaper** than Gemini Pro
- Optimized for high-volume content generation
- Charged against your **GCP subscription quota**

**No pay-per-token API keys required** - costs are managed through your GCP billing account.

## Fallback Behavior

If Vertex AI is unavailable (package not installed or authentication fails), the agent automatically falls back to template-based content generation. This ensures:
- Zero downtime during development
- Consistent API regardless of LLM availability
- Ability to test without GCP credentials

## Testing

```bash
# Run functional tests
python3 -c "
import sys
sys.path.insert(0, '/home/user/AiCan_2.0')
from agents.product_agent import ProductAgent

agent = ProductAgent(project_id='your-project')
result = agent.run_content_workflow('product_alpha', 'marketing')
assert 'draft' in result
print('✓ Tests passed')
"
```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GCP_PROJECT_ID` | Your GCP project ID | Yes |
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to service account key | No (if using gcloud auth) |

## Vertex AI vs Google AI Studio

This agent uses **Vertex AI** (not Google AI Studio) because:

| Feature | Vertex AI | Google AI Studio |
|---------|-----------|------------------|
| Billing | GCP subscription quota | Pay-per-token API key |
| Security | VPC-SC, CMEK, enterprise controls | API key based |
| Scaling | Project-level quotas | API key rate limits |
| Integration | Native GCP services | External API |

## Troubleshooting

### "vertexai not installed"
```bash
pip install google-cloud-aiplatform
```

### "Vertex AI init failed"
- Check `GCP_PROJECT_ID` is set correctly
- Verify authentication: `gcloud auth list`
- Enable Vertex AI API: `gcloud services enable aiplatform.googleapis.com`

### "Permission denied"
Ensure your account/service account has the `Vertex AI User` role:
```bash
gcloud projects add-iam-policy-binding PROJECT_ID \
    --member="user:EMAIL" \
    --role="roles/aiplatform.user"
```

## Next Steps

1. **Production Setup**: Configure service account with minimal permissions
2. **Monitoring**: Add OpenTelemetry traces for LLM calls
3. **Caching**: Implement prompt caching for cost reduction
4. **Quality**: Add human-in-the-loop feedback for content scoring

## Related

- H59 Product Agent Hypothesis
- H60 Sales Agent (similar architecture)
- Read Project Integration (monetization pipeline)
