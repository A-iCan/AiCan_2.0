# Repository Policies

This directory contains governance and policy documentation for the AiCan 2.0 repository.

## Guardrails

- **CI/CD**: All PRs require passing CI (tests, linting, security scans)
- **CodeQL**: Automated security analysis on all code changes
- **Merge Queue**: PRs must pass all checks before auto-merge
- **CODEOWNERS**: Required reviews from repository maintainers
- **Secret Scanning**: Push protection enabled to prevent credential leaks
- **SBOM**: Software Bill of Materials generated for all releases

## Compliance Frameworks

- **NIST AI RMF 1.0**: AI Risk Management Framework
- **Google SAIF**: Secure AI Framework
- **AWS Bedrock Guardrails**: Content filtering and safety
- **Meta Llama-Guard 3**: Secondary safety classifier

See individual policy files for details.
