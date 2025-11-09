# Cursor Tasks Directory

This directory contains auto-generated task files from Team Bus #525 DIRECTIVE messages.

Each task file is created by the Cursor Bridge workflow when a schema v3 DIRECTIVE is posted to Team Bus #525.

## How it works

1. Strategist (ChatGPT, Google Gemini, Claude Code 1) or User posts a DIRECTIVE to Team Bus #525
2. Cursor Bridge workflow extracts the DIRECTIVE and creates a task file here
3. Cursor agents in IDE see the task file and execute per instructions
4. STATUS posted back to Team Bus #525 when task is complete

## Task File Format

Each task file includes:
- Correlation ID (links back to Team Bus message)
- Priority level
- Pointers to authoritative URLs (PRs, specs, tests)
- Acceptance criteria checklist

See `docs/cursor_bridge.md` for full documentation.

