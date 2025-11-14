#!/usr/bin/env bash
set -euo pipefail

OWNER="teano-uTTu-9788"
BJ_REPO="Black_Jack_v2"
AC_REPO="AiCan_2.0"
TOTAL=0

echo "🚀 Creating All 150 Jules Issues (Verified Batches)"
echo "===================================================="

create() {
  local repo=$1 title=$2 labels=$3 body=$4
  if gh issue create --repo "$OWNER/$repo" --title "$title" --label "$labels" --body "$body" >/dev/null 2>&1; then
    ((TOTAL++)); echo "  ✅ $TOTAL/150: $title"
  else
    echo "  ❌ FAILED: $title"; exit 1
  fi
  sleep 0.5
}

BASE_BODY='**@aican-orchestrator**

**Task**: TASK_DESC

**Acceptance Criteria**:
- CRITERIA

**sourceContext**:
```json
{
  "source": "sources/github/OWNER/REPO",
  "githubRepoContext": {"startingBranch": "main"},
  "automationMode": "AUTO_CREATE_PR"
}
```

**SOP**: v24.1'

# WAVE 1: Strategy Tests (30 issues) - Remaining 27
echo "WAVE 1: Strategy Tests (Black_Jack_v2)"
for dealer in 7 8 9 T A; do
  for hand in "Hard" "Soft" "Pairs"; do
    body="${BASE_BODY//TASK_DESC/Test $hand hands vs dealer $dealer}"
    body="${body//CRITERIA/Cover all $hand totals, assert correct strategy}"
    body="${body//OWNER/$OWNER}"; body="${body//REPO/$BJ_REPO}"
    create "$BJ_REPO" "Jules: $hand vs Dealer $dealer tests" "jules,testing,high-priority" "$body"
  done
done

# WAVE 2: Edge Cases (15 issues)
echo "WAVE 2: Edge Cases (Black_Jack_v2)"
for case in "Split-double" "Re-split-aces" "Late-surrender-A" "Insurance-count" "Shoe-depletion" \
            "Multi-card-21" "Six-card-charlie" "Double-after-split" "Surrender-vs-10" "Surrender-vs-A" \
            "BJ-vs-dealer-A" "Push-scenarios" "Bust-detection" "Deck-penetration" "Count-accuracy"; do
  body="${BASE_BODY//TASK_DESC/Edge case: $case}"
  body="${body//CRITERIA/Test $case scenario with edge cases}"
  body="${body//OWNER/$OWNER}"; body="${body//REPO/$BJ_REPO}"
  create "$BJ_REPO" "Jules: Edge - $case" "jules,testing,edge-cases" "$body"
done

# WAVE 2: Refactoring (15 issues)
echo "WAVE 2: Refactoring (Black_Jack_v2)"
for task in "Extract-card-eval" "Normalize-enums" "Dedupe-hand-logic" "Shoe-module" "Deterministic-seed" \
            "Type-safe-state" "Separate-UI-logic" "Extract-strategy" "Move-constants" "Split-components" \
            "Error-boundaries" "Centralize-rules" "Extract-scoring" "Modularize-betting" "Test-fixtures"; do
  body="${BASE_BODY//TASK_DESC/Refactor: $task}"
  body="${body//CRITERIA/Improve code quality, maintain tests}"
  body="${body//OWNER/$OWNER}"; body="${body//REPO/$BJ_REPO}"
  create "$BJ_REPO" "Jules: Refactor - $task" "jules,refactoring,code-quality" "$body"
done

# WAVE 3: TypeScript (10 issues)
echo "WAVE 3: TypeScript (Black_Jack_v2)"
for task in "Strict-mode" "Type-guards" "Null-checks" "Type-safe-events" "Interface-defs" \
            "Zod-validation" "Type-safe-API" "Generic-utils" "Discriminated-unions" "Type-safe-storage"; do
  body="${BASE_BODY//TASK_DESC/TypeScript: $task}"
  body="${body//CRITERIA/Enable strict typing, fix errors}"
  body="${body//OWNER/$OWNER}"; body="${body//REPO/$BJ_REPO}"
  create "$BJ_REPO" "Jules: TS - $task" "jules,typescript,type-safety" "$body"
done

# WAVE 3: PWA (10 issues)
echo "WAVE 3: PWA (Black_Jack_v2)"
for task in "Manifest-json" "Service-worker" "Offline-cache" "Install-prompt" "App-icons" \
            "Splash-screens" "Offline-fallback" "Cache-strategy" "Background-sync" "Push-notifications"; do
  body="${BASE_BODY//TASK_DESC/PWA: $task}"
  body="${body//CRITERIA/Implement PWA feature, pass Lighthouse}"
  body="${body//OWNER/$OWNER}"; body="${body//REPO/$BJ_REPO}"
  create "$BJ_REPO" "Jules: PWA - $task" "jules,pwa,mobile" "$body"
done

# WAVE 3: Packaging (10 issues)
echo "WAVE 3: Packaging (Black_Jack_v2)"
for task in "Capacitor-iOS" "Capacitor-Android" "Tauri-desktop" "Electron-scaffold" "Build-scripts" \
            "App-store-assets" "TestFlight-guide" "Play-Store-draft" "IAP-scaffold" "Analytics"; do
  body="${BASE_BODY//TASK_DESC/Package: $task}"
  body="${body//CRITERIA/Create packaging scaffold, document process}"
  body="${body//OWNER/$OWNER}"; body="${body//REPO/$BJ_REPO}"
  create "$BJ_REPO" "Jules: Package - $task" "jules,packaging,deployment" "$body"
done

# WAVE 4: AiCan_2.0 Service Tests (30 issues)
echo "WAVE 4: Service Tests (AiCan_2.0)"
for svc in "QuotaManager" "AuthManager" "TelemetryService" "CentralRouter"; do
  for test in "init" "happy-path" "error-handling" "edge-cases" "concurrency" "integration"; do
    body="${BASE_BODY//TASK_DESC/Test $svc - $test}"
    body="${body//CRITERIA/Comprehensive tests, 100% coverage}"
    body="${body//OWNER/$OWNER}"; body="${body//REPO/$AC_REPO}"
    create "$AC_REPO" "Jules: Test $svc - $test" "jules,testing,services" "$body"
  done
done

# WAVE 4: Integration Tests (6 issues)
echo "WAVE 4: Integration Tests (AiCan_2.0)"
for test in "quota-telemetry" "auth-router" "e2e-flow" "error-prop" "concurrent" "failover"; do
  body="${BASE_BODY//TASK_DESC/Integration: $test}"
  body="${body//CRITERIA/Test cross-service interactions}"
  body="${body//OWNER/$OWNER}"; body="${body//REPO/$AC_REPO}"
  create "$AC_REPO" "Jules: Integration - $test" "jules,testing,integration" "$body"
done

# WAVE 5: Validation Tests (10 issues)
echo "WAVE 5: Validation (AiCan_2.0)"
for test in "Shapiro-Wilk" "Mann-Whitney" "Welch-t" "Effect-size" "P-values" \
            "Min-sample" "Zero-variance" "JSON-schema" "Gate-logic" "NNP-check"; do
  body="${BASE_BODY//TASK_DESC/Stats: $test}"
  body="${body//CRITERIA/Test statistical analyzer, verify gates}"
  body="${body//OWNER/$OWNER}"; body="${body//REPO/$AC_REPO}"
  create "$AC_REPO" "Jules: Stats - $test" "jules,testing,validation" "$body"
done

# WAVE 5: Workflows (10 issues)
echo "WAVE 5: Workflows (AiCan_2.0)"
for wf in "Artifact-uploads" "Timeout-guards" "Retry-logic" "Smoke-tests" "Usage-monitor" \
          "Secrets-validation" "Matrix-strategy" "Cache-optimize" "Fail-notifications" "Cost-tracking"; do
  body="${BASE_BODY//TASK_DESC/Workflow: $wf}"
  body="${body//CRITERIA/Harden CI/CD, improve reliability}"
  body="${body//OWNER/$OWNER}"; body="${body//REPO/$AC_REPO}"
  create "$AC_REPO" "Jules: Workflow - $wf" "jules,ci-cd,workflows" "$body"
done

# WAVE 5: Documentation (10 issues)
echo "WAVE 5: Documentation (AiCan_2.0)"
for doc in "Quick-start" "Bus-examples" "PR-checklist" "Routing-guide" "Gates-explained" \
           "Telemetry-schema" "Architecture" "Troubleshooting" "API-reference" "Contributing"; do
  body="${BASE_BODY//TASK_DESC/Docs: $doc}"
  body="${body//CRITERIA/Write clear documentation with examples}"
  body="${body//OWNER/$OWNER}"; body="${body//REPO/$AC_REPO}"
  create "$AC_REPO" "Jules: Docs - $doc" "jules,documentation,dx" "$body"
done

echo ""
echo "✅ COMPLETE: Created $TOTAL/150 issues!"
echo ""
echo "Verify:"
echo "  gh issue list -R $OWNER/$BJ_REPO --label jules"
echo "  gh issue list -R $OWNER/$AC_REPO --label jules"
