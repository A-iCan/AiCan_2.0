#!/usr/bin/env bash
set -Eeuo pipefail
fail(){ echo "❌ $*"; exit 1; }
ok(){ echo "✅ $*"; }
[[ -f config/vertexai/budget.aican.yaml ]] || fail "budget file missing"
[[ -f config/vertexai/iam.policy.json ]] || fail "iam policy missing"
[[ -f env/vertexai.sample.env ]] || fail "env sample missing"
[[ -f .github/workflows/vertex-ping.yml ]] || fail "GH workflow missing"
ok "Scaffold present. Next: copy env/vertexai.sample.env → env/vertexai.dev.env and fill."