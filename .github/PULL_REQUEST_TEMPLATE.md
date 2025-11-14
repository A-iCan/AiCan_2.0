# Pull Request

## Summary

<!-- Brief description of changes -->

## Type of Change

- [ ] Bug fix (non-breaking change which fixes an issue)
- [ ] New feature (non-breaking change which adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] Documentation update
- [ ] Infrastructure/DevOps change
- [ ] Security fix

## NIST AI RMF Compliance Checklist

### GOVERN
- [ ] Changes align with documented AI system governance policies
- [ ] Risk assessment conducted for AI-related changes
- [ ] Stakeholders have been informed of changes

### MAP
- [ ] AI system context and risks have been identified
- [ ] Changes mapped to existing risk categories
- [ ] New risks documented and assessed

### MEASURE
- [ ] Metrics defined for measuring impact of changes
- [ ] Testing includes measurement of AI system performance
- [ ] Baseline comparisons available

### MANAGE
- [ ] Risk mitigation strategies implemented
- [ ] Monitoring and alerting updated if needed
- [ ] Incident response plan reviewed

## SAIF (Secure AI Framework) Checklist

### Agent Risk Assessment
- [ ] Prompt injection risks assessed
- [ ] Data poisoning risks evaluated
- [ ] Rogue action prevention mechanisms in place
- [ ] Output validation implemented

### Security Controls
- [ ] Input validation and sanitization
- [ ] Output filtering and guardrails
- [ ] Rate limiting and resource controls
- [ ] Audit logging enabled

## Testing Checklist

- [ ] Unit tests added/updated
- [ ] Integration tests pass
- [ ] Security tests pass (bandit, pip-audit)
- [ ] Pre-commit hooks pass
- [ ] CodeQL analysis clean
- [ ] Manual testing completed

## Observability

- [ ] Logging added for new functionality
- [ ] Metrics/traces added (OpenTelemetry)
- [ ] Error scenarios have appropriate alerts
- [ ] Golden Signals tracked (latency, traffic, errors, saturation)

## Security

- [ ] No secrets/credentials in code
- [ ] Dependencies audited (pip-audit clean)
- [ ] SBOM will be generated
- [ ] Guardrails applied (AWS Bedrock or Llama-Guard)

## Documentation

- [ ] Code comments added/updated
- [ ] README updated if needed
- [ ] API documentation updated
- [ ] CHANGELOG updated

## Deployment

- [ ] Breaking changes documented
- [ ] Migration path provided (if applicable)
- [ ] Rollback plan documented
- [ ] Feature flags used (if applicable)

## Related Issues

Closes #
Related to #

## Additional Notes

<!-- Any additional information reviewers should know -->

---

**Reviewer Guidelines:**
- Verify all applicable checklist items are completed
- Ensure NIST AI RMF and SAIF compliance for AI-related changes
- Check that tests provide adequate coverage
- Validate security controls are in place
- Confirm observability is sufficient
