#!/usr/bin/env bash
# ASOD Orchestration Guardrail - Pre-Execution Hook
# Ensures CC1 orchestrates and delegates instead of executing directly
#
# Per user directive: "we need you to delegate tasks once you've performed
# the analyze, strategize orchestrate then delegate (ASOD)! This should
# have been guardrailed! CC2 has same capabilities as you, it just needs
# your approval."

set -euo pipefail

# ASOD Protocol Enforcement
# Per SOP v22.2.2 § 1.1 Tier 1: Core Agents
# CC1 role: Orchestrate and delegate, not execute directly

HOOK_NAME="ASOD Orchestration Guard"
CORRELATION_ID="${CORRELATION_ID:-asod-guard-$(date +%s)}"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔍 ${HOOK_NAME}"
echo "Checking if CC1 is orchestrating (correct) or executing (wrong)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Extract tool calls from prompt (passed as stdin or file)
PROMPT_FILE="${1:-/dev/stdin}"

# Check for direct execution tool patterns that should be delegated
EXECUTION_PATTERNS=(
  "Bash.*git commit"
  "Bash.*git push"
  "Bash.*gh pr merge"
  "Bash.*npm install"
  "Edit.*SOP.*md"
  "Write.*\.py"
  "Write.*\.js"
  "Write.*\.sh"
)

DELEGATION_MARKERS=(
  "Task tool"
  "delegate to CC2"
  "delegate to CU"
  "delegate to CD"
  "delegate to CG"
  "delegate to GG"
  "delegate to GH"
  "post to bus.*CC2"
  "post to bus.*CU"
  "post to bus.*CD"
  "post to bus.*CG"
  "post to bus.*GG"
  "post to bus.*GH"
  "gh issue comment 216.*directive.*CC2"
  "gh issue comment 216.*directive.*CU"
  "gh issue comment 216.*directive.*CD"
  "gh issue comment 216.*directive.*CG"
  "gh issue comment 216.*directive.*GG"
  "gh issue comment 216.*directive.*GH"
)

EXECUTION_DETECTED=0
DELEGATION_DETECTED=0

# Scan for execution patterns
for pattern in "${EXECUTION_PATTERNS[@]}"; do
  if grep -qiE "$pattern" "$PROMPT_FILE" 2>/dev/null; then
    echo "⚠️  EXECUTION DETECTED: $pattern"
    EXECUTION_DETECTED=1
  fi
done

# Scan for delegation markers
for marker in "${DELEGATION_MARKERS[@]}"; do
  if grep -qiE "$marker" "$PROMPT_FILE" 2>/dev/null; then
    echo "✅ DELEGATION MARKER FOUND: $marker"
    DELEGATION_DETECTED=1
  fi
done

# ASOD Violation Check
if [[ $EXECUTION_DETECTED -eq 1 && $DELEGATION_DETECTED -eq 0 ]]; then
  echo ""
  echo "❌ ASOD PROTOCOL VIOLATION DETECTED"
  echo ""
  echo "CC1 is attempting to EXECUTE directly without DELEGATION."
  echo ""
  echo "Per ASOD Protocol:"
  echo "  1. ANALYZE: Understand the problem"
  echo "  2. STRATEGIZE: Plan the solution"
  echo "  3. ORCHESTRATE: Create directives"
  echo "  4. DELEGATE: Post to bus → CC2 executes"
  echo ""
  echo "CC1 should NOT:"
  echo "  ❌ Execute git operations directly"
  echo "  ❌ Merge PRs directly"
  echo "  ❌ Edit code files directly"
  echo "  ❌ Commit/push directly"
  echo ""
  echo "CC1 SHOULD:"
  echo "  ✅ Post directive to appropriate field agent:"
  echo "     → CC2 (infrastructure, git, bash)"
  echo "     → CU (code generation, IDE development)"
  echo "     → CD (research, analysis, knowledge work)"
  echo "     → CG (copywriting, content, monetization)"
  echo "     → GG (executive coordination)"
  echo "     → GH (GitHub workflows, adversarial)"
  echo "  ✅ Monitor field agent execution"
  echo "  ✅ Approve field agent results"
  echo ""
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo "🛑 BLOCKING EXECUTION - Use delegation pattern instead"
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  exit 1
fi

# Approved patterns
if [[ $DELEGATION_DETECTED -eq 1 ]]; then
  echo ""
  echo "✅ ASOD PROTOCOL COMPLIANT"
  echo "CC1 is orchestrating and delegating to CC2"
  echo ""
elif [[ $EXECUTION_DETECTED -eq 0 ]]; then
  echo ""
  echo "✅ NO EXECUTION DETECTED (Analysis/Strategy phase)"
  echo ""
fi

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ ${HOOK_NAME} PASSED"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

exit 0
