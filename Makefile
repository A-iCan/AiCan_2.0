.PHONY: env gate detect-clis test-c3 test-ab

env:
	@cp -n .env.example .env 2>/dev/null || true
	@echo "✅ .env created from template. Edit with your values."

gate:
	@echo "Running statistical gate..."
	@python3 aican/platform/validation/statistical_analyzer.py results/raw_data.csv 0.01

detect-clis:
	@bash scripts/detect_clis.sh

test-c3:
	@echo "Testing C³ Bus integration..."
	@python3 adapters/c3_bus.py

test-ab:
	@echo "Testing A/B bucket assignment..."
	@python3 -c "import sys; sys.path.insert(0, '.'); from orchestrator.services.subscription_router import SubscriptionRouter; r = SubscriptionRouter(); print('task-001 →', r._get_ab_bucket('task-001')); print('task-002 →', r._get_ab_bucket('task-002'))"

help:
	@echo "AVE v24 Commands:"
	@echo "  make env          - Create .env from template"
	@echo "  make gate         - Run statistical gate"
	@echo "  make detect-clis  - Detect Google CLIs"
	@echo "  make test-c3      - Test C³ Bus"
	@echo "  make test-ab      - Test A/B assignment"
