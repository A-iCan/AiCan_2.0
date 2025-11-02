---
allowed-tools:
  - Bash(git add:*)
  - Bash(git commit:*)
  - Bash(git status)
  - Bash(git diff:*)
argument-hint: [message]
description: Create a git commit with an AI-generated conventional commit message
---

# /commit - Smart Git Commit

## Instructions

1. **Check Status**: Run `git status` to see what files are changed
2. **Stage Changes**: Run `git add .` to stage all changes
3. **Analyze Changes**: Run `git diff --cached` to see staged changes
4. **Generate Message**: Create a concise, conventional commit message that:
   - Follows format: `type(scope): description`
   - Types: feat, fix, chore, docs, test, refactor, style, perf
   - Describes the "what" and "why", not the "how"
   - Is under 72 characters for the first line
5. **Use Provided Message**: If $ARGUMENTS is provided, use that as the commit message instead
6. **Execute Commit**: Run `git commit -m "<message>"`

## Commit Message Guidelines

- **feat**: New feature
- **fix**: Bug fix
- **chore**: Maintenance task (dependencies, configs)
- **docs**: Documentation changes
- **test**: Adding or updating tests
- **refactor**: Code restructuring without changing behavior
- **style**: Code formatting, whitespace
- **perf**: Performance improvement

## Example Messages

```
feat(api): add user authentication endpoint
fix(ui): resolve button click race condition
chore(deps): update dependencies to latest versions
docs(readme): add installation instructions
test(auth): add integration tests for login flow
```

## Execution

Run the commit with the generated or provided message.
