#!/usr/bin/env bash
set -e

# Install Python tooling
pipx install pre-commit
pipx install uv
uv venv
uv pip install -r requirements.txt || true

# Install Node tooling
corepack enable
pnpm install || true

# Install AI CLIs
npm install -g @anthropic-ai/claude-code
npm install -g cursor-cli
pipx install openai

# Setup pre-commit hooks
pre-commit install
