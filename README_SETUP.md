# AiCan Dev Environment Setup

This repository includes a devcontainer configuration and support for multi-agent development with Claude Code, Cursor CLI and ChatGPT-5 Desktop. To get started:

1. Clone the repository and open it in GitHub Codespaces or a compatible devcontainer environment.
2. The `.devcontainer/devcontainer.json` file defines the base image and installs Python 3.11, Node 20, Docker-in-Docker, GitHub CLI and Go. It also sets up VS Code extensions for AI agents and configures `postCreate.sh` to install dependencies and CLIs.
3. The `postCreate.sh` script bootstraps the environment by installing Python tools with `uv`, Node dependencies via `pnpm`, sets up pre-commit hooks, and globally installs the `claude-code`, `cursor-cli`, and OpenAI CLIs.
4. A `Makefile` provides common commands for linting (`ruff` and ESLint), formatting, type-checking, testing, building and starting the project, and an `ai-run` target that dispatches tasks to Claude Code, Cursor CLI, or GPT-5 depending on the `AGENT` environment variable.
5. The `env.sh` helper loads API keys from a `.env` file into the environment for use by local scripts and CLIs.
6. A GitHub Actions workflow (`agent-commit.yml`) enables automated agent commits via a personal access token (`AGENT_GH_PAT`). To allow AI agents to push changes, add this secret in the repository’s Settings → Secrets and variables → Actions.
7. Nightly or manual agent execution can be triggered via the `ai-run` target or by dispatching the workflow.

Refer to `.github/workflows/agent-commit.yml` for details on automated commits and `.devcontainer` files for the environment specification.
