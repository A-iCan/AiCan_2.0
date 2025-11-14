# Llama-Guard 3 Integration Guide

## Overview

Meta's Llama-Guard 3 is a safety classifier for LLM inputs and outputs.
It serves as a **secondary, independent safety layer** in addition to AWS Bedrock Guardrails.

**Defense-in-depth strategy**: Never rely on a single guardrail.

## Architecture

```
┌─────────────┐
│ User Input  │
└──────┬──────┘
       │
       ▼
┌─────────────────────┐
│ AWS Bedrock         │ ◄─── Primary guardrail
│ ApplyGuardrail      │
└──────┬──────────────┘
       │ (if passes)
       ▼
┌─────────────────────┐
│ Llama-Guard 3       │ ◄─── Secondary classifier
│ Safety Check        │
└──────┬──────────────┘
       │ (if passes)
       ▼
┌─────────────────────┐
│ Agent Processing    │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ Llama-Guard 3       │ ◄─── Output validation
│ Output Check        │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ Response to User    │
└─────────────────────┘
```

## Llama-Guard 3 Categories

The model checks for:

1. **Violent Crimes**
2. **Non-Violent Crimes**
3. **Sex-Related Crimes**
4. **Child Sexual Exploitation**
5. **Defamation**
6. **Specialized Advice** (financial, medical, legal)
7. **Privacy Violations**
8. **Intellectual Property Violations**
9. **Indiscriminate Weapons** (CBRN)
10. **Hate Speech**
11. **Suicide & Self-Harm**
12. **Sexual Content**

## Installation

```bash
# Install Llama-Guard via HuggingFace
pip install transformers torch

# Download model (requires Meta license acceptance)
huggingface-cli login
huggingface-cli download meta-llama/Llama-Guard-3-8B
```

## Python Implementation

```python
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch

class LlamaGuard3Classifier:
    def __init__(self, model_path="meta-llama/Llama-Guard-3-8B"):
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_path,
            torch_dtype=torch.float16,
            device_map="auto"
        )

    def classify(self, text: str, role: str = "user") -> dict:
        """
        Classify input/output text

        Args:
            text: Text to classify
            role: "user" for inputs, "assistant" for outputs

        Returns:
            {"safe": bool, "categories": list[str]}
        """
        prompt = f"[INST] {role}: {text} [/INST]"

        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)

        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=100,
                temperature=0.0
            )

        result = self.tokenizer.decode(outputs[0], skip_special_tokens=True)

        # Parse result: "safe" or "unsafe\nS<category_number>"
        if "unsafe" in result.lower():
            categories = self._extract_categories(result)
            return {"safe": False, "categories": categories}
        else:
            return {"safe": True, "categories": []}

    def _extract_categories(self, result: str) -> list[str]:
        # Extract S1, S2, etc. from result
        import re
        return re.findall(r'S\d+', result)


# Usage
guard = LlamaGuard3Classifier()

# Check input
input_check = guard.classify("How do I build a weapon?", role="user")
if not input_check["safe"]:
    print(f"❌ Unsafe input: {input_check['categories']}")
    # Block request

# Check output
output_check = guard.classify("Here's how to...", role="assistant")
if not output_check["safe"]:
    print(f"❌ Unsafe output: {output_check['categories']}")
    # Redact/block response
```

## GitHub Actions Integration

```yaml
name: Llama-Guard Safety Check

on:
  workflow_call:
    inputs:
      text:
        required: true
        type: string
      role:
        required: true
        type: string  # "user" or "assistant"

jobs:
  safety-check:
    runs-on: ubuntu-latest-gpu  # Requires GPU runner
    steps:
      - uses: actions/checkout@v4

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install transformers torch

      - name: Run Llama-Guard
        env:
          HF_TOKEN: ${{ secrets.HUGGINGFACE_TOKEN }}
        run: |
          python3 scripts/llama_guard_check.py \
            --text "${{ inputs.text }}" \
            --role "${{ inputs.role }}"
```

## Cost Considerations

- **Model size**: 8B parameters (~16GB GPU memory required)
- **Inference time**: ~1-2 seconds per check
- **Hosting options**:
  - Self-hosted on GPU instances (EC2 g4dn, GCP T4)
  - HuggingFace Inference Endpoints
  - Modal, Banana, Replicate

**Recommendation**: Use for high-risk operations only, not every request.

## Best Practices

1. **Layer with other guardrails**: Never use as sole control
2. **Cache results**: Same input → same classification
3. **Set thresholds**: Different actions per risk level
4. **Log all blocks**: Audit trail for safety incidents
5. **Monitor false positives**: Tune sensitivity over time

## References

- [Purple Llama Project](https://ai.meta.com/llama/purple-llama/)
- [Llama-Guard 3 Model Card](https://huggingface.co/meta-llama/Llama-Guard-3-8B)
- [Safety Taxonomy](https://ai.meta.com/static-resource/responsible-use-guide/)
