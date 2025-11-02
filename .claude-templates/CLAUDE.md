# AiCan 2.0 Development Guidelines

## Architecture Overview

This is a multi-agent orchestration system following SOP v22:

### Tier 1: Core Agents (User Interface)
- **GG** (Governance Guardian): Strategy and oversight
- **CG** (Coordination Guardian): Multi-agent coordination
- **CC** (Claude Code): Infrastructure interface
- **CU** (Cursor): Development interface
- **CD** (Claude Desktop): Desktop integration

### Tier 2: Subagents (Autonomous Execution)
- **Master Orchestrator**: Task decomposition and coordination
- **Tu** (Technical Utility): Technical operations
- **PCA** (Proactive Code Agent): Code analysis
- **Cs** (Code Synthesis): Code generation

### Communication
- **Bus Protocol**: JSONL-based message bus (`DevAge/bus/message_bus.jsonl`)
- **VAP (Verifiable Action Protocol)**: All actions logged with VARs
- **MCP**: Model Context Protocol for external integrations

---

## Critical Rules

### SOP v22 Compliance (MANDATORY)
1. ✅ **ALL** bus messages MUST include `correlation_id`
2. ✅ **ALL** actions MUST generate Verifiable Action Records (VARs)
3. ✅ Follow quality gates: P0 (Security), P1 (Performance), P2 (Quality)
4. ✅ Zero regression tolerance - always run tests before commit
5. ✅ Follow F²S² principles (Fast, Safe, Simple, Scalable)

### Development Workflow
1. Read existing code before making changes
2. Write tests first (TDD when possible)
3. Run linter and tests before commit
4. Document all exported functions
5. Use proper error handling

### Code Style
- **Async/Await**: Use for all asynchronous operations
- **Const/Let**: Prefer `const` over `let`, never use `var`
- **JSDoc**: Document all exported functions and classes
- **Error Handling**: Always use try/catch with proper logging
- **Test Coverage**: Maintain ≥80% coverage

---

## Development Commands

```bash
# Start development server
npm run dev

# Run tests
npm test

# Run tests with coverage
npm run test:coverage

# Lint code
npm run lint

# Fix lint errors
npm run lint:fix

# Build for production
npm run build

# Type check (if TypeScript)
npm run type-check
```

---

## API Guidelines

### Security (P0 - Zero Tolerance)
- ❌ NEVER expose API keys or secrets in code
- ❌ NEVER commit `.env` files
- ✅ ALWAYS validate user input
- ✅ ALWAYS sanitize data before database operations
- ✅ ALWAYS use parameterized queries (prevent SQL injection)

### Error Handling
```javascript
// GOOD: Proper error handling
async function fetchData(id) {
  try {
    const response = await api.get(`/data/${id}`);
    return response.data;
  } catch (error) {
    console.error('[fetchData] Error:', error);
    throw new Error(`Failed to fetch data for id ${id}: ${error.message}`);
  }
}

// BAD: Silent failures
async function fetchData(id) {
  const response = await api.get(`/data/${id}`);
  return response.data;
}
```

### Logging
- Use structured logging with context
- Include correlation IDs from bus messages
- Log all errors with full stack traces
- Never log sensitive data (passwords, tokens)

---

## Git Workflow

### Commit Messages (Conventional Commits)
```
feat(component): add new feature
fix(component): resolve bug
chore(component): update dependencies
docs(component): update documentation
test(component): add tests
refactor(component): improve code structure
```

### Branch Strategy
- `main`: Production-ready code
- `develop`: Integration branch
- `feature/*`: New features
- `fix/*`: Bug fixes
- `chore/*`: Maintenance tasks

### Before Committing
1. Run `npm run lint`
2. Run `npm test`
3. Verify no secrets in code
4. Check diff for unwanted changes

---

## Testing Guidelines

### Test Structure
```javascript
describe('ComponentName', () => {
  describe('methodName', () => {
    it('should handle normal case', () => {
      // Test implementation
    });
    
    it('should handle edge case', () => {
      // Test implementation
    });
    
    it('should handle error case', () => {
      // Test implementation
    });
  });
});
```

### Coverage Requirements
- Overall: ≥80%
- Critical paths: ≥90%
- New code: ≥90%

### Test Types
- **Unit Tests**: Test individual functions/components
- **Integration Tests**: Test component interactions
- **E2E Tests**: Test full user workflows

---

## File Structure

```
/
├── .github/              # GitHub workflows and configs
├── .claude/             # Claude Code project config
├── apps/                # Applications
│   └── read/           # AiCan Read application
├── aican/              # Core AiCan library (Python)
├── DevAge/             # Development artifacts
│   └── bus/           # Message bus
├── docs/               # Documentation
├── scripts/            # Automation scripts
├── tests/              # Test files
└── workflows/          # Workflow definitions
```

---

## External Integrations

### GitHub (via gh CLI)
- ✅ Use `gh` CLI for all GitHub operations
- Examples: `gh pr create`, `gh issue list`, `gh pr review`

### Jira (via MCP)
- Connected via Composio MCP server
- Available tools: create issue, update status, add comment

### Slack (TBD)
- Notification integration planned
- Will use MCP when available

---

## Performance Guidelines

### P1 Quality Gates
- Response time P95: ≤2000ms
- Memory usage: ≤512MB per process
- CPU usage: ≤80% sustained
- Bundle size: ≤500KB (web apps)

### Optimization Practices
- Use lazy loading for large components
- Implement caching where appropriate
- Avoid unnecessary re-renders
- Profile before optimizing

---

## Documentation Standards

### Code Documentation
- Use JSDoc for all exported functions
- Include parameter types and return types
- Provide examples for complex functions
- Document edge cases and limitations

### README Files
- Every project/module should have a README
- Include: Purpose, Setup, Usage, Testing
- Keep examples up-to-date

---

## Resources

- **SOP v22**: `docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md`
- **SOP v22.2**: `docs/SOP_V22_2_DEVELOPMENT_TOOLING_INTEGRATION.md`
- **SOP v23**: `docs/SOP_V23_ROADMAP.md`
- **Director's Toolkit**: `docs/CLAUDE_CODE_DIRECTORS_TOOLKIT.md`
- **Architecture**: `docs/ARCHITECTURE.md`

---

**Remember:** This is a production system. Every change matters. Test thoroughly, document clearly, and maintain zero regressions.
