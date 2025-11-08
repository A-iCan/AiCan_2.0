# Cross-Platform Safety and Trust Layer

**Pattern:** Salesforce Einstein Trust Layer (adapted for solo operator)  
**Enforcement:** Runtime boundary controls (not training-time)

## Safety Controls (Mandatory)

### 1. Input Filtering
- Detect prompt injection attempts
- Block malicious patterns
- Sanitize code execution requests

### 2. PII Masking
- Detect sensitive data (email, phone, SSN, API keys)
- Mask or redact before sending to LLM
- Unmask in responses if needed

### 3. Zero Data Retention
- Verify providers don't train on your data
- Use API settings: `training_data_opt_out = true`
- Enterprise/Team tiers preferred (no training)

### 4. Contextual Grounding Checks
- Threshold: 0.70 (AWS Guardrails pattern)
- Detect hallucinations via citation checking
- Block responses with <70% grounding score

### 5. Audit Trail
- Log all requests/responses
- Track correlation IDs
- Store for 90 days minimum

### 6. Human Escalation
- P0 issues: Immediate halt + human review
- Uncertain responses: Require confirmation
- High-risk actions: Manual approval

### 7. Fallback Behaviors
- On error: Degrade gracefully
- On uncertainty: Ask for clarification
- On safety violation: Block + log + alert
