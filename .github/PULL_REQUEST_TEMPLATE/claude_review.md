# 🤖 Claude PR Review Template

## 📋 PR Summary
<!-- Brief description of changes -->

## 🔍 Review Checklist
- [ ] SOLID principles compliance verified
- [ ] Test coverage ≥ 80%
- [ ] Security scan passed (CodeQL)
- [ ] Performance impact assessed
- [ ] Documentation updated
- [ ] Breaking changes documented

## 🛡️ Security & Quality Gates
- [ ] No hardcoded secrets or credentials
- [ ] Input validation implemented
- [ ] Error handling robust
- [ ] Logging appropriate (no sensitive data)
- [ ] Dependencies up to date (no known vulnerabilities)

## 🎯 Testing Strategy
<!-- Describe how changes were tested -->
- [ ] Unit tests passing
- [ ] Integration tests passing
- [ ] Manual testing completed
- [ ] Edge cases covered

## 📚 Documentation Impact
- [ ] API documentation updated
- [ ] README updated (if applicable)
- [ ] Code comments added for complex logic
- [ ] CHANGELOG.md updated

## 🔗 Related Issues
<!-- Link to related issues -->
Closes #

## 🎛️ Claude Review Settings
- **Max Turns**: 5 (cost control)
- **Review Mode**: Standard
- **Focus Areas**: Security, Performance, Maintainability
- **Auto-merge**: Disabled (requires human approval)

---
*This PR will be automatically reviewed by Claude Opus 4.1 with 74.5% SWE-Bench accuracy*