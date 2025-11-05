# Contributing to AiCan

First off, thank you for considering contributing to AiCan! It's people like you that make AiCan such a great tool. This document provides guidelines for contributing to the various components of the AiCan ecosystem.

## Code of Conduct

This project and everyone participating in it is governed by our Code of Conduct. By participating, you are expected to uphold this code. Please read the full text so that you can understand what actions will and will not be tolerated.

## Project Structure

The AiCan repository is a monorepo containing several distinct but related projects. Here's a brief overview of the top-level directories:

- **`aican/`**: The core Python-based multi-agent orchestration system. This is the heart of AiCan.
- **`ts-llm-notion-agent/`**: A TypeScript-based agent for interacting with Notion.
- **`apps/`**: A collection of smaller applications and services, including a Streamlit demo and a Blackjack testing harness.
- **`DevAge/`**: Contains scripts and harnesses for advanced testing, simulation, and performance analysis.
- **`docs/`**: Project documentation, including Standard Operating Procedures (SOPs).
- **`tests/`**: The primary location for Python tests, covering the `aican` project and integrations.
- **`.github/`**: Contains GitHub Actions workflows for CI/CD and other automations.

## How Can I Contribute?

### Reporting Bugs

Before creating bug reports, please check existing issues as you might find out that you don't need to create one. When you are creating a bug report, please include as many details as possible:

- Use a clear and descriptive title.
- Describe the exact steps which reproduce the problem.
- Provide specific examples to demonstrate the steps.
- Describe the behavior you observed after following the steps.
- Explain which behavior you expected to see instead and why.
- Include logs and stack traces if applicable.

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues. When creating an enhancement suggestion, please include:

- Use a clear and descriptive title.
- Provide a step-by-step description of the suggested enhancement.
- Provide specific examples to demonstrate the steps.
- Describe the current behavior and explain which behavior you expected to see instead.
- Explain why this enhancement would be useful.

### Pull Requests

- Fill in the required template.
- Do not include issue numbers in the PR title.
- Include thoughtfully-worded, well-structured tests for any new code.
- Ensure your changes are well-documented.
- End all files with a newline.

## Python Development (`aican` project)

### Setup

1.  **Fork the Repository** and clone it to your local machine.
2.  **Create a virtual environment**:
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```
3.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

### Running Tests

To run the Python test suite, use `pytest` from the root directory:

```bash
# Run all Python tests
PYTHONPATH=. pytest tests/

# Run tests for a specific file
PYTHONPATH=. pytest tests/test_aican_workflow_comprehensive.py
```

### Code Style

We follow the PEP 8 style guide. Please ensure your code is formatted and linted before submitting a pull request.

## TypeScript Development (`ts-llm-notion-agent`)

### Setup

1.  Navigate to the `ts-llm-notion-agent` directory:
    ```bash
    cd ts-llm-notion-agent
    ```
2.  Install the necessary dependencies:
    ```bash
    npm install
    ```
3.  Create a `.env` file and set the required environment variables (e.g., `GEMINI_API_KEY`, `NOTION_API_KEY`).

### Running the Agent

You can run the TypeScript agent's command-line interface (CLI) using `tsx`:

```bash
# Run the main CLI
npx tsx src/cli.ts

# Run a specific command (e.g., chat)
npx tsx src/cli.ts chat "Hello, world!"
```

### Running Tests

The TypeScript project has integration tests that can be run with the `npm test` command:

```bash
cd ts-llm-notion-agent
npm test
```

## Commit Message Guidelines

We use the [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) specification for our commit messages. This allows for easier automation and a more readable commit history.

The basic format is:

```
<type>[optional scope]: <description>

[optional body]

[optional footer(s)]
```

**Common types:**

-   `feat`: A new feature
-   `fix`: A bug fix
-   `docs`: Documentation only changes
-   `style`: Changes that do not affect the meaning of the code (white-space, formatting, etc)
-   `refactor`: A code change that neither fixes a bug nor adds a feature
-   `perf`: A code change that improves performance
-   `test`: Adding missing tests or correcting existing tests
-   `chore`: Changes to the build process or auxiliary tools and libraries such as documentation generation

**Example:**

```
feat(agent): add new capability for image recognition

This commit introduces the `ImageRecognitionAgent` which can analyze and describe images.
```

## Running Verifications

Before submitting your changes, please run all relevant checks for the parts of the codebase you've modified.

-   **For Python changes**:
    ```bash
    PYTHONPATH=. pytest tests/
    ```
-   **For TypeScript changes**:
    ```bash
    cd ts-llm-notion-agent && npm test
    ```

## Questions?

Feel free to open an issue for any questions about contributing!

---

Thank you for contributing to AiCan! 🚀
