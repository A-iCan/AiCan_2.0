# Contributing to AiCan Agent System

First off, thank you for considering contributing to AiCan! It's people like you that make AiCan such a great tool.

## Code of Conduct

This project and everyone participating in it is governed by our Code of Conduct. By participating, you are expected to uphold this code.

## How Can I Contribute?

### Reporting Bugs

Before creating bug reports, please check existing issues as you might find out that you don't need to create one. When you are creating a bug report, please include as many details as possible:

* Use a clear and descriptive title
* Describe the exact steps which reproduce the problem
* Provide specific examples to demonstrate the steps
* Describe the behavior you observed after following the steps
* Explain which behavior you expected to see instead and why
* Include logs and stack traces if applicable

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues. When creating an enhancement suggestion, please include:

* Use a clear and descriptive title
* Provide a step-by-step description of the suggested enhancement
* Provide specific examples to demonstrate the steps
* Describe the current behavior and explain which behavior you expected to see instead
* Explain why this enhancement would be useful

### Pull Requests

* Fill in the required template
* Do not include issue numbers in the PR title
* Follow the Python style guide (PEP 8)
* Include thoughtfully-worded, well-structured tests
* Document new code
* End all files with a newline

## Development Process

1. **Fork the Repository**
   ```bash
   git clone https://github.com/yourusername/aican.git
   cd aican
   ```

2. **Create a Branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Set Up Development Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -e ".[dev]"
   ```

4. **Make Your Changes**
   - Write your code
   - Add tests for new functionality
   - Update documentation

5. **Run Tests**
   ```bash
   # Run all tests
   pytest

   # Run with coverage
   pytest --cov=aican

   # Run specific test
   pytest tests/test_orchestrator.py
   ```

6. **Code Quality Checks**
   ```bash
   # Format code
   black aican tests

   # Sort imports
   isort aican tests

   # Lint code
   flake8 aican tests

   # Type checking
   mypy aican
   ```

7. **Commit Your Changes**
   ```bash
   git add .
   git commit -m "feat: add new agent capability"
   ```

   Follow conventional commits:
   - `feat:` new feature
   - `fix:` bug fix
   - `docs:` documentation changes
   - `style:` formatting, missing semicolons, etc.
   - `refactor:` code restructuring
   - `test:` adding tests
   - `chore:` maintenance

8. **Push to GitHub**
   ```bash
   git push origin feature/your-feature-name
   ```

9. **Create Pull Request**
   - Go to the repository on GitHub
   - Click "New pull request"
   - Select your branch
   - Fill in the PR template

## Style Guide

### Python Style

We follow PEP 8 with these additions:
- Maximum line length: 100 characters
- Use type hints for all functions
- Document all public APIs

### Documentation Style

- Use Google-style docstrings
- Include examples in docstrings
- Keep documentation up-to-date

### Example Code Style

```python
from typing import Dict, List, Optional
from aican.state.models import AiCanAgentState


def process_task(
    state: AiCanAgentState,
    task_id: str,
    options: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Process a single task within the agent system.
    
    Args:
        state: Current agent state
        task_id: Unique identifier for the task
        options: Optional processing configuration
        
    Returns:
        Dict containing processing results and metadata
        
    Example:
        >>> state = create_initial_state("wf_001", "Build API")
        >>> result = process_task(state, "task_001")
        >>> print(result["status"])
        "completed"
    """
    # Implementation here
    pass
```

## Testing Guidelines

### Test Structure

```python
import pytest
from aican.orchestrator import AiCanOrchestrator


class TestOrchestrator:
    """Test cases for AiCanOrchestrator"""
    
    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator instance for testing"""
        return AiCanOrchestrator()
    
    async def test_simple_task(self, orchestrator):
        """Test orchestrator with simple task"""
        result = await orchestrator.run("Create hello world function")
        
        assert result["success"] is True
        assert result["confidence"] > 0.8
        assert len(result["artifacts"]) > 0
```

### Test Categories

- **Unit Tests**: Test individual components
- **Integration Tests**: Test component interactions
- **End-to-End Tests**: Test complete workflows

## Adding New Agents

To add a new specialized agent:

1. Create agent class in `aican/agents/specialized.py`:
   ```python
   class YourAgent(BaseSpecializedAgent):
       def _define_capabilities(self) -> Dict[str, float]:
           return {"capability": 0.9}
       
       async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
           # Implementation
           pass
   ```

2. Register in `aican/agents/registry.py`:
   ```python
   AGENT_REGISTRY["your_agent"] = YourAgent
   ```

3. Add tests in `tests/test_agents.py`

4. Update documentation

## Release Process

1. Update version in `setup.py`
2. Update `RELEASE_NOTES.md`
3. Create git tag: `git tag -a v0.2.0 -m "Release v0.2.0"`
4. Push tags: `git push origin --tags`
5. GitHub Actions will handle the rest

## Questions?

Feel free to open an issue for any questions about contributing!

---

Thank you for contributing to AiCan! 🚀