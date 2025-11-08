---
description: Review code for security, performance, quality, and best practices
argument-hint: [file-or-directory]
allowed-tools:
  - Read(**/*.js)
  - Read(**/*.ts)
  - Read(**/*.py)
  - Read(**/*.md)
---

# /review - Comprehensive Code Review

## Instructions

Perform a thorough code review of: **$ARGUMENTS**

## Review Categories

### 1. 🔒 Security (P0 - Critical)
Check for:
- Hardcoded secrets or API keys
- SQL injection vulnerabilities
- XSS (Cross-Site Scripting) vulnerabilities
- CSRF vulnerabilities
- Insecure data handling
- Inadequate input validation
- Missing authentication/authorization
- Unsafe use of eval() or similar
- Exposed sensitive data in logs

**Action:** Flag any security issue as CRITICAL

### 2. ⚡ Performance (P1 - High Priority)
Check for:
- Inefficient algorithms (O(n²) when O(n) possible)
- Unnecessary loops or iterations
- Missing caching opportunities
- Large bundle sizes
- Memory leaks
- Blocking operations in async contexts
- N+1 query problems
- Missing pagination
- Inefficient database queries

**Action:** Suggest specific optimizations

### 3. ✨ Code Quality (P2 - Medium Priority)
Check for:
- Code duplication (DRY violations)
- Complex functions (>20 lines, high cyclomatic complexity)
- Missing error handling
- Inconsistent naming conventions
- Missing or poor documentation
- Magic numbers/strings
- Commented-out code
- TODO comments
- Insufficient test coverage

**Action:** Recommend refactoring or improvements

### 4. 📋 Best Practices
Check for:
- Follows language/framework idioms
- Proper use of async/await
- Appropriate use of design patterns
- SOLID principles adherence
- Clear separation of concerns
- Proper dependency injection
- Configuration management
- Logging practices

**Action:** Suggest best practice improvements

### 5. 🧪 Testing
Check for:
- Test coverage (aim for >80%)
- Test quality and assertions
- Edge case coverage
- Error case testing
- Integration test coverage
- Mock usage appropriateness

**Action:** Identify testing gaps

## Review Format

Provide review as:

### Summary
- Overall assessment (Approve / Needs Changes / Reject)
- Critical issues count
- High priority issues count
- Medium priority issues count

### Critical Issues (🔒 P0)
For each critical issue:
- **File:Line**: Description
- **Impact**: What could go wrong
- **Fix**: Specific code change needed

### High Priority Issues (⚡ P1)
For each high priority issue:
- **File:Line**: Description
- **Current**: Current implementation
- **Suggested**: Improved implementation

### Medium Priority Issues (✨ P2)
For each medium priority issue:
- **File:Line**: Description
- **Recommendation**: How to improve

### Positive Observations
- What's done well
- Good patterns to maintain

### Recommendations
- Prioritized list of actions
- Estimated effort for each

## Example Output

```
### Summary
Overall: Needs Changes
- Critical: 1
- High Priority: 3
- Medium Priority: 5

### Critical Issues (🔒 P0)

**auth.js:45** - Hardcoded API key
- Impact: Secret exposed in repository, security breach
- Fix: Move to environment variable
  ```javascript
  // Current
  const API_KEY = "sk-1234567890";
  
  // Fix
  const API_KEY = process.env.API_KEY;
  ```

### High Priority Issues (⚡ P1)

**users.js:120** - N+1 query problem
- Current: Fetching user data in loop
- Suggested: Use batch query or JOIN
  ```javascript
  // Instead of:
  users.forEach(user => getUserDetails(user.id));
  
  // Do:
  const userIds = users.map(u => u.id);
  const details = await getUserDetailsBatch(userIds);
  ```

### Recommendations
1. Fix critical security issue (auth.js:45) - 5 minutes
2. Optimize database queries (users.js:120) - 30 minutes
3. Add error handling (api.js:30-50) - 15 minutes
4. Increase test coverage from 65% to 80% - 2 hours
```

## Execution

1. Read all files in the specified path
2. Analyze for security, performance, quality, and best practices
3. Generate comprehensive review with examples
4. Prioritize findings by severity
5. Provide actionable recommendations
