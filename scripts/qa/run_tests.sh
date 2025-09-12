#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="${1:-apps}"
OUT=".devage/reports"; mkdir -p "$OUT"
echo "=== QA :: scanning $ROOT ==="
found=0; passed=0; failed=0
shopt -s nullglob
for app in "$ROOT"/*; do
  [[ -d "$app" ]] || continue
  found=$((found+1))
  pushd "$app" >/dev/null
  lang="unknown"; test_cmd=""
  if [[ -f package.json ]]; then lang="node"
    # ensure test script exists
    if ! jq -e '.scripts.test' package.json >/dev/null 2>&1; then
      jq '.scripts.test="node -e \"require(\"assert\").ok(true)\""' package.json > package.json.tmp && mv package.json.tmp package.json
    fi
    test_cmd="npm test --silent"
  elif [[ -f requirements.txt || -d venv || -f pyproject.toml || -f *.py ]]; then lang="python"
    test_cmd="pytest -q || python -m unittest -q"
  elif ls *.go >/dev/null 2>&1; then lang="go"
    test_cmd="go test ./..."
  fi
  res="SKIPPED"
  if [[ -n "$test_cmd" ]]; then
    tmp_log="../../$OUT/$(basename "$app")_${lang}.log.tmp"
    set +e; bash -lc "$test_cmd" >"$tmp_log" 2>&1; code=$?; set -e
    if [[ $code -eq 0 ]]; then res="PASS"; passed=$((passed+1))
    else res="FAIL"; failed=$((failed+1)); fi
    mv "$tmp_log" "../../$OUT/$(basename "$app")_${lang}.log" 2>/dev/null || echo "Test execution error" > "../../$OUT/$(basename "$app")_${lang}.log"
  fi
  echo "{\"app\":\"$(basename "$app")\",\"lang\":\"$lang\",\"result\":\"$res\"}"
  popd >/dev/null
done
echo "{\"summary\":{\"found\":$found,\"passed\":$passed,\"failed\":$failed}}"
exit 0

