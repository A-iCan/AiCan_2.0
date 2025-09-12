# Copilot Code Review Workflow

## Issue Assignment Pattern
When assigning issues to GitHub Copilot coding agent:

1. **Label Requirements**: Add labels `copilot-review` or `ai-assisted`
2. **Security Gates**: Ensure branch protection rules are enabled
3. **Human Approval**: All Copilot PRs require human review before merge

## Custom Instructions
- Follow SOLID principles strictly
- Implement SRE health endpoints (/live, /ready, /metrics)
- Add comprehensive error handling
- Include trace IDs in all log statements
- Use TypeScript with strict mode enabled

## Model Selection Strategy
- **Claude 3.5 Sonnet**: Complex architectural decisions
- **GPT-4o**: Standard code generation and refactoring
- **Gemini 1.5 Pro**: Research and documentation tasks
- **Local Llama**: Cost-optimized simple tasks
