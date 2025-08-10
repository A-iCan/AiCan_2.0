# AiCan 2.0 Quality Contract

## Overview
This document defines the quality standards and requirements for the AiCan 2.0 multi-agent orchestration system.

## Quality Gates

### Code Coverage
- **Requirement**: Coverage ≥ 88%
- **Enforcement**: Required for all PRs
- **Scope**: All production code in the `aican` package
- **Measurement**: Line coverage using pytest-cov
- **Exemptions**: Test files, examples, and generated code

### Security Standards
- **Static Analysis**: Bandit security linting must pass
- **Dependency Scanning**: Safety checks for known vulnerabilities
- **Secret Detection**: No hardcoded secrets or credentials

### Code Quality Standards
- **Formatting**: Black code formatter (line length: 100)
- **Import Sorting**: isort with Black-compatible profile
- **Linting**: flake8, pylint compliance
- **Type Checking**: mypy static type analysis
- **Complexity**: Cyclomatic complexity limits enforced

### Performance Requirements
- **Response Time**: API endpoints < 200ms average
- **Memory Usage**: < 512MB per agent process
- **Throughput**: > 100 requests/second for core workflows

## Approval Process

### Automated Quality Gates
1. **CI Quality Gates**: All automated checks must pass
2. **Coverage Verification**: Minimum 88% coverage enforced
3. **Security Scanning**: No high/critical vulnerabilities
4. **Performance Tests**: No significant regressions

### Human Review Requirements
1. **Code Owner Approval**: Required for all changes
2. **Architecture Review**: Required for significant changes
3. **Security Review**: Required for security-sensitive changes

## Quality Metrics Dashboard
- Real-time quality metrics available at `/quality-dashboard`
- Weekly quality reports generated automatically
- Trend analysis and improvement recommendations

## Enforcement
- **Branch Protection**: Main branch requires all quality gates
- **Automated Blocking**: PRs failing quality gates cannot merge
- **Manual Override**: Available only for emergency hotfixes with post-merge remediation

## Contact
For questions about quality standards, contact the AiCan development team or raise an issue in the repository.