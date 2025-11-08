# Cursor Profile

**Platform:** Cursor IDE  
**Models:** GPT-4, Claude Sonnet (via API)  
**Role:** IDE-integrated development

## IDE Integration

- `.cursorrules` for workspace defaults
- Run/debug configurations
- Test harness integration
- Git workflow automation

## Coordination

- Post to Team Bus via `gh issue comment`
- Use correlation IDs for tracking
- Follow C³ Protocol for multi-agent work

## Safety

- Sandbox all code execution
- No destructive git operations without confirmation
- Respect .gitignore and .cursorignore
