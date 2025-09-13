# > Claude PR Review Template

## =Ë Pull Request Summary

**Brief Description:**
<!-- What does this PR accomplish? -->

**Type of Change:**
- [ ] Bug fix (non-breaking change which fixes an issue)
- [ ] New feature (non-breaking change which adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] Documentation update
- [ ] Refactoring (no functional changes)
- [ ] Performance improvement
- [ ] Security fix

## <× SOLID Principles Compliance

**  MANDATORY: All code MUST comply with SOLID principles - ZERO EXCEPTIONS**

### Self-Assessment Checklist:
- [ ] **Single Responsibility**: Each class/module has ONE reason to change
- [ ] **Open/Closed**: Open for extension, closed for modification
- [ ] **Liskov Substitution**: Subtypes are substitutable for base types
- [ ] **Interface Segregation**: Many specific interfaces over one general-purpose
- [ ] **Dependency Inversion**: Depends on abstractions, NOT concretions

**SOLID Violations Found:** <!-- List any violations and justifications -->
```
None / [Describe violations and why they're acceptable]
```

## =á Security Assessment

### Security Checklist:
- [ ] Input validation and sanitization implemented
- [ ] No secrets or credentials in code
- [ ] Authentication/authorization properly handled
- [ ] No SQL injection or XSS vulnerabilities
- [ ] Secure data handling and logging
- [ ] Third-party dependencies reviewed

**Security Concerns:** <!-- List any security implications -->
```
None / [Describe security considerations]
```

## >ê Testing & Quality

### Test Coverage:
- [ ] Unit tests added/updated
- [ ] Integration tests added/updated
- [ ] Manual testing completed
- [ ] Performance impact assessed
- [ ] Error handling tested

**Test Results:**
```
X/Y tests passing (Z% coverage)
```

## =Ê Performance Impact

- [ ] No significant performance degradation
- [ ] Database queries optimized
- [ ] Memory usage considered
- [ ] Network requests minimized

**Performance Notes:**
```
[Describe any performance implications or improvements]
```

## =Ú Documentation

- [ ] Code is self-documenting with clear naming
- [ ] Complex logic is commented
- [ ] API documentation updated (if applicable)
- [ ] README updated (if applicable)

## =' Local Testing

**How to test this PR locally:**
```bash
# Add specific commands to test the changes
git checkout feat/branch-name
npm install  # or relevant setup commands
npm test     # or relevant test commands
```

## > Claude Review Instructions

**For the automated Claude review, please focus on:**
- [ ] SOLID principles compliance (mandatory)
- [ ] Security vulnerabilities
- [ ] Performance implications
- [ ] Code quality and maintainability
- [ ] Test coverage adequacy

**Additional Context for Reviewer:**
<!-- Any specific areas you want extra attention on -->

---

## =¨ Pre-Merge Checklist

### Required Before Merge:
- [ ]  All automated checks passing
- [ ]  Claude PR review completed
- [ ]  SOLID compliance verified
- [ ]  Security scan passed
- [ ]  Manual testing completed
- [ ]  Documentation updated

### Approval Chain:
- [ ] **Claude Code**: Technical review and SOLID compliance
- [ ] **Tu**: Final authorization 
- [ ] **Manual Review**: (if required by Tu)

**  CRITICAL**: This PR follows the mandatory approval chain: Claude Code ’ Tu ’ User

---

## =Ý Additional Notes

<!-- Any additional context, screenshots, or notes for reviewers -->

**Related Issues:** <!-- Link to related issues -->
Closes #[issue-number]

**Breaking Changes:** <!-- Describe any breaking changes -->
```
None / [Describe breaking changes and migration path]
```

**Deployment Notes:** <!-- Any special deployment considerations -->
```
[Any specific deployment steps or considerations]
```

---

*This template ensures compliance with CLAUDE.md requirements and facilitates thorough automated and manual reviews.*