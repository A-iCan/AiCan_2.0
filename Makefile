.PHONY: install lint format typecheck test test-cov security precommit

install:
	pip install -U pip
	pip install -e .[dev]
	python -m pre_commit install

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

test-cov:
	pytest tests/ --cov=aican --cov=observability --cov=configs --cov=workflows --cov=providers --cov=memory --cov-report=html --cov-report=term

security-scan:
	bandit -r aican/ observability/ configs/ workflows/ providers/ memory/
	safety check

smoke:
	PYTHONPATH=. python3 aican/workflows/aios_orchestrator.py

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

# ============================================================================
# AGENT HEALTH & CI/CD (Added 2025-11-18)
# ============================================================================
# Simple commands for solo founders to manage agent health and deployment
# Uses scientific method gates (H0M) for quality assurance

.PHONY: agent-health-quick agent-health-full agent-health-monetization
.PHONY: agent-health-json deploy-health-monitor deploy-agents

# Quick health check (2-5 seconds, CI-friendly)
agent-health-quick:
	@echo "🏥 Running quick agent health check..."
	@python3 scripts/agent_health_check.py --mode quick

# Full health check (10-30 seconds, comprehensive)
agent-health-full:
	@echo "🏥 Running full agent health check..."
	@python3 scripts/agent_health_check.py --mode full

# Monetization experiments (MergeProof validation)
agent-health-monetization:
	@echo "🔬 Running monetization experiments (H0M validation)..."
	@python3 scripts/agent_health_check.py --mode monetization

# JSON output for programmatic use
agent-health-json:
	@python3 scripts/agent_health_check.py --mode full --json

# Deploy using Cloud Build (agent health pipeline)
deploy-health-monitor:
	@echo "🚀 Deploying via Cloud Build (agent health pipeline)..."
	@echo "This will:"
	@echo "  1. Run health checks"
	@echo "  2. Validate monetization experiments"
	@echo "  3. Deploy if all gates pass"
	@echo ""
	@read -p "Continue? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		gcloud builds submit --config=cloudbuild-agent-health.yaml; \
	else \
		echo "Cancelled."; \
	fi

# One-command deployment (for solo founders)
# This runs everything: tests, health checks, monetization, deploy
deploy-agents: agent-health-full
	@echo ""
	@echo "✅ Health checks passed!"
	@echo "🚀 Ready to deploy agents"
	@echo ""
	@$(MAKE) deploy-health-monitor

# Start autonomous agents locally
start-agents:
	@echo "🤖 Starting autonomous agents..."
	@python3 -m aican.deployment.autonomous_agent_system

# Start Tu orchestrator (autonomous task processor)
start-tu-orchestrator:
	@echo "🧠 Starting Tu autonomous orchestrator..."
	@python3 -m aican.agents.autonomous_tu_orchestrator

# Start health monitoring service
start-health-service:
	@echo "🏥 Starting health monitoring service..."
	@python3 monitoring/health-check-service.py

# Quick reference for solo founders
help-agents:
	@echo ""
	@echo "╔════════════════════════════════════════════════════════════════╗"
	@echo "║  AiCan Agent Health & Deployment Commands (Solo Founder)      ║"
	@echo "╚════════════════════════════════════════════════════════════════╝"
	@echo ""
	@echo "🏥 HEALTH CHECKS:"
	@echo "  make agent-health-quick          Fast health check (2-5s)"
	@echo "  make agent-health-full           Comprehensive check (10-30s)"
	@echo "  make agent-health-monetization   MergeProof experiments"
	@echo ""
	@echo "🚀 DEPLOYMENT:"
	@echo "  make deploy-agents               One-command deploy (recommended)"
	@echo "  make deploy-health-monitor       Deploy via Cloud Build"
	@echo ""
	@echo "🤖 LOCAL DEVELOPMENT:"
	@echo "  make start-agents                Start autonomous agents"
	@echo "  make start-tu-orchestrator       Start Tu orchestrator"
	@echo "  make start-health-service        Start health monitor"
	@echo ""
	@echo "📊 MONITORING:"
	@echo "  make agent-health-json           Get health status as JSON"
	@echo "  make metrics                     View system metrics"
	@echo ""
	@echo "💡 QUICK START:"
	@echo "  1. Check health:  make agent-health-full"
	@echo "  2. Deploy:        make deploy-agents"
	@echo "  3. Monitor:       make metrics"
	@echo ""
