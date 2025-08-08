.PHONY: setup lint test type build start format ai-run

setup: ## bootstrap env
	uv sync || true
	pnpm install || true
	pre-commit install || true

lint:
	ruff check .
	pnpm -w eslint .

format:
	ruff format .
	pnpm -w prettier --write .

type:
	mypy packages apps || true
	pnpm -w tsc -b || true

test:
	pytest -q || true
	pnpm -w vitest run || true

build:
	turbo run build

start:
	turbo run dev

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
