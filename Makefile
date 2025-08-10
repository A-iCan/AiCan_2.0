.PHONY: install lint format typecheck test test-cov security precommit

install:
	pip install -U pip
	pip install -e .[dev]
	pre-commit install

lint:
	ruff check .
	pylint --errors-only aican/ observability/ configs/ workflows/ providers/ memory/

format:
	ruff format .
	isort .

typecheck:
	mypy aican/ observability/ configs/ workflows/ providers/ memory/

test:
	pytest tests/ -v

# Focused AiCan test entrypoints (align with repo docs)
tests:
	pytest -q aican/testing

test-88:
	PYTHONPATH=. pytest -q -m smoke aican/testing

smoke:
	PYTHONPATH=. python3 aican/workflows/aios_orchestrator.py

# Quick metrics summaries
metrics:
	PYTHONPATH=. python3 -m aican.monitoring.metrics_cli json | head -n 200 || true

test-cov:
	pytest tests/ --cov=aican --cov=observability --cov=configs --cov=workflows --cov=providers --cov=memory --cov-report=html --cov-report=term

security:
	bandit -r aican/ observability/ configs/ workflows/ providers/ memory/
	safety check

precommit:
	pre-commit run --all-files

# Production commands
start-production:
	gunicorn aican.api:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

start-dev:
	uvicorn aican.api:app --reload --host 0.0.0.0 --port 8000

start-metrics:
	python -c "from observability.metrics import start_metrics_server; start_metrics_server(8001); import time; time.sleep(3600)"

# Legacy compatibility
setup: install
build: install
ai-run:
	@echo "Agent: $(AGENT)"
	@if [ "$(AGENT)" = "claude" ]; then \
	  claude-code run --context . ; \
	elif [ "$(AGENT)" = "cursor" ]; then \
	  cursor run --context . ; \
	elif [ "$(AGENT)" = "gpt5" ]; then \
	  openai api chat.completions.create -m "gpt-5" -g "system:Use AiCan context" ; \
	else \
	  echo "Unknown AGENT. Use AGENT=claude|cursor|gpt5"; \
	fi
