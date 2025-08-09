.PHONY: install lint format typecheck test test-cov security precommit bootstrap clean
.DEFAULT_GOAL := help

# Colors for help
BLUE := \033[36m
GREEN := \033[32m
YELLOW := \033[33m
NC := \033[0m

help: ## Show this help message
	@echo '$(GREEN)AiCan 2.0 Development Commands$(NC)'
	@echo '================================='
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "$(BLUE)%-15s$(NC) %s\n", $$1, $$2}' $(MAKEFILE_LIST)

bootstrap: ## Bootstrap development environment
	@scripts/bootstrap.sh

install: ## Install dependencies and setup environment
	pip install -U pip
	pip install -e .[dev]
	pre-commit install

lint: ## Run all linting checks
	ruff check aican
	mypy aican --ignore-missing-imports

format: ## Format code with ruff
	ruff format aican

typecheck: ## Run type checking
	mypy aican --ignore-missing-imports

test: ## Run tests
	pytest aican/tests -v

test-cov: ## Run tests with coverage
	pytest aican/tests -v --cov=aican --cov-report=term-missing --cov-report=html

test-contracts: ## Run contract tests specifically
	pytest aican/tests/test_contracts.py -v

test-engine: ## Run engine reliability tests
	pytest aican/tests/test_engine_reliability.py -v

test-providers: ## Run provider tests
	pytest aican/tests/test_provider_replay.py -v

security: ## Run security scans
	bandit -r aican
	safety check

precommit: ## Run pre-commit hooks on all files
	pre-commit run --all-files

clean: ## Clean up build artifacts and cache
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .coverage
	rm -rf htmlcov/
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/

metrics-server: ## Start Prometheus metrics server for testing
	python -c "from aican.observability.metrics import start_metrics_server; print(start_metrics_server(9090)); import time; time.sleep(60)"

demo-contracts: ## Run a demo of the agent/tool contracts
	python -c "
import asyncio
from aican.agents.base import SimpleAgent, Message
from aican.tools.base import EchoTool
from aican.tests.test_contracts import MockAgentContext

async def demo():
    print('=== AiCan 2.0 Contracts Demo ===')
    
    # Demo agent
    agent = SimpleAgent('demo-agent', 'Demo agent', 'Hello from AiCan!')
    context = MockAgentContext()
    messages = [Message(role='user', content='Test message')]
    
    print('Agent Response:')
    response = await agent.process(messages, context)
    print(f'  Content: {response.message.content}')
    
    # Demo tool
    tool = EchoTool()
    print('\nTool Response:')
    result = await tool.safe_execute(message='Hello tools!')
    print(f'  Result: {result.result}')
    print('  Success:', result.success)
    
    print('\n=== Demo completed ===')

asyncio.run(demo())
"

demo-workflow: ## Run a demo of the workflow engine
	python -c "
import asyncio
from aican.workflows.engine import WorkflowEngine, StepConfig
from aican.memory.base import InMemoryCheckpointStore

async def demo():
    print('=== AiCan 2.0 Workflow Engine Demo ===')
    
    engine = WorkflowEngine(InMemoryCheckpointStore())
    
    async def step1():
        print('  Executing step 1...')
        await asyncio.sleep(0.1)
        return 'Step 1 completed'
    
    async def step2():
        print('  Executing step 2...')
        await asyncio.sleep(0.1)
        return 'Step 2 completed'
    
    steps = [
        (step1, StepConfig(checkpoint_key='step1')),
        (step2, StepConfig(checkpoint_key='step2'))
    ]
    
    print('Running workflow...')
    results = await engine.execute_workflow('demo-workflow', steps)
    
    print('Results:')
    for step, result in results.items():
        print(f'  {step}: {result}')
    
    print('\n=== Demo completed ===')

asyncio.run(demo())
"

# Legacy targets for compatibility
setup: install ## Alias for install
start: demo-contracts ## Alias for demo-contracts
ai-run: ## Show available AI integration options
	@echo "$(YELLOW)AI Integration Options:$(NC)"
	@echo "  make demo-contracts  - Demo agent/tool contracts"
	@echo "  make demo-workflow   - Demo workflow engine"
	@echo "  make test-contracts  - Test contract validation"
	@echo "  make metrics-server  - Start metrics server"
