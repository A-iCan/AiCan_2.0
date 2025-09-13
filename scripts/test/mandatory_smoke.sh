#!/usr/bin/env bash
set -Eeuo pipefail
RED="\\033[31m"; GRN="\\033[32m"; NC="\\033[0m"
fail(){ echo -e "${RED}SMOKE FAIL:${NC} $*"; exit 1; }
pass(){ echo -e "${GRN}SMOKE PASS:${NC} $*"; }

# Basic deps
for t in jq sqlite3 node; do command -v "$t" >/dev/null 2>&1 || fail "missing tool: $t"; done

# Generate a tiny app via T2->T3 flow
APP="app-smoke-$(date +%s)"
PROMPT="Tiny Node API with a database"
# T2 plan (simulated LLM broker)
bin/tu devarch plan "$APP" "$PROMPT" || fail "T2 devarch plan failed"
test -f "blueprints/${APP}.json" || fail "Blueprint missing"

# T3 generate
bin/tu devage generate "blueprints/${APP}.json" || fail "T3 generate failed"

# Verify scaffold created
if [ -d "apps/${APP}" ]; then
  pass "Generated apps/${APP}"
else
  fail "Generated app directory not found"
fi

# Record result
mkdir -p state/test
printf "%s" "{\"app\":\"$APP\",\"ts\":\"$(date -u +"%Y-%m-%dT%H:%M:%SZ")\",\"result\":\"pass\"}" \
  > "state/test/smoke_result.json"
