.PHONY: install lint format typecheck test test-cov security precommit

install:
	pip install -U pip
	pip install -e .[dev]
	pre-commit install

lint:
	ruff check aican/

format:
	black .

typecheck:
	mypy .

security:
	bandit -r agents tools providers workflows memory -x tests
	pip-audit -r <(pip freeze)

test:
	pytest

# Focused AiCan test entrypoints (align with repo docs)
tests:
	pytest -q aican/testing

test-88:
	PYTHONPATH=. pytest -q -m smoke aican/testing

<<<<<<< HEAD
# Run the full 88-check validation script and write machine-readable results
.PHONY: test-88-final
test-88-final:
	PYTHONPATH=. python3 final_88_test_validation.py --json-out 88_test_results.json

.PHONY: test-88-final-ci
test-88-final-ci:
	PYTHONPATH=. python3 final_88_test_validation.py --json-out 88_test_results_ci.json --ci-mode

.PHONY: summary-88
summary-88:
	PYTHONPATH=. python3 scripts/summarize_88_results.py
=======
test-cov:
	pytest tests/ --cov=aican --cov=observability --cov=configs --cov=workflows --cov=providers --cov=memory --cov-report=html --cov-report=term

security-scan:
	bandit -r aican/ observability/ configs/ workflows/ providers/ memory/
	safety check
>>>>>>> 09ba098087dafaca141769c6c68051cf97667639

smoke:
	PYTHONPATH=. python3 aican/workflows/aios_orchestrator.py

coverage-smoke:
	@MIN?=20
	PYTHONPATH=. pytest -m smoke aican/testing --cov=aican --cov-report=term-missing --cov-config .coveragerc --cov-fail-under=$(MIN)

preflight:
	PYTHONPATH=. python3 scripts/validate_env_and_config.py || true

preflight-strict:
	PYTHONPATH=. python3 scripts/validate_env_and_config.py --strict

ci-local:
	@echo "Running smoke, curated tests, coverage, and preflight"
	$(MAKE) -s smoke
	$(MAKE) -s test-88
	$(MAKE) -s coverage-smoke MIN=1
	$(MAKE) -s preflight

# Quick metrics summaries
metrics:
	PYTHONPATH=. python3 -m aican.monitoring.metrics_cli json | head -n 200 || true

approvals:
	@ENV?=
	@STATUS?=
	@echo "Filtering approvals ENV=$(ENV) STATUS=$(STATUS)"
	PYTHONPATH=. python3 -m aican.monitoring.metrics_cli approval --last 200 $(if $(ENV),--env $(ENV),) $(if $(STATUS),--status $(STATUS),)

logs:
	@FILE?=logs/orchestrator.jsonl
	@LAST?=100
	@FILTER?=
	@echo "Tailing $(LAST) lines from $(FILE) $(if $(FILTER),with filter $(FILTER),)"
	PYTHONPATH=. python3 -m aican.tools.log_tailer --file $(FILE) --last $(LAST) $(if $(FILTER),--include $(FILTER),)

approval-html:
	@OUT?=reports/approval_report.html
	@LAST?=50
	@echo "Writing approval report to $(OUT) (last=$(LAST))"
	PYTHONPATH=. python3 -c "from aican.monitoring.approval_report import write_recent_approvals_html; print(write_recent_approvals_html('$(OUT)', $(LAST)))"

approval-html-env:
	@ENV?=
	@OUT?=reports/approval_report_$(ENV).html
	@LAST?=50
	@STATUS?=
	@if [ -z "$(ENV)" ]; then echo "ENV is required (e.g., make approval-html-env ENV=production)"; exit 1; fi
	@echo "Writing approval report for ENV=$(ENV) STATUS=$(STATUS) to $(OUT) (last=$(LAST))"
	PYTHONPATH=. python3 -c "from aican.monitoring.approval_report import write_recent_approvals_html_for_env; import os; print(write_recent_approvals_html_for_env(os.environ.get('OUT'), int(os.environ.get('LAST','50')), os.environ.get('ENV'), os.environ.get('STATUS') or None))"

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

# Notion manual trade utilities
.PHONY: trade trade-approve

trade:
	@if [ -z "$(NOTION_TRADES_DATABASE_ID)" ]; then echo "Missing NOTION_TRADES_DATABASE_ID" && exit 2; fi
	@if [ -z "$(NOTION_API_KEY)" ]; then echo "Missing NOTION_API_KEY" && exit 2; fi
	PYTHONPATH=. python3 AiCan_2.0/notion_add_manual_trade.py \
		--symbol $(SYMBOL) --side $(SIDE) --qty $(QTY) --price $(PRICE) \
		$(if $(DATE),--date $(DATE),) $(if $(NOTES),--notes "$(NOTES)",)

trade-approve:
	@if [ -z "$(NOTION_TRADES_DATABASE_ID)" ]; then echo "Missing NOTION_TRADES_DATABASE_ID" && exit 2; fi
	@if [ -z "$(NOTION_API_KEY)" ]; then echo "Missing NOTION_API_KEY" && exit 2; fi
	PYTHONPATH=. python3 AiCan_2.0/notion_add_manual_trade_approved.py \
		--symbol $(SYMBOL) --side $(SIDE) --qty $(QTY) --price $(PRICE) \
		$(if $(DATE),--date $(DATE),) $(if $(NOTES),--notes "$(NOTES)",)

.PHONY: notion-check
notion-check:
	@if [ -z "$(NOTION_API_KEY)" ]; then echo "Missing NOTION_API_KEY" && exit 2; fi
	PYTHONPATH=. python3 AiCan_2.0/notion_check_access.py $(if $(DB_ID),--db-id $(DB_ID),)
