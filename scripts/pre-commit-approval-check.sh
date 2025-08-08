#!/bin/bash

# Pre-commit Hook: Approval Chain Enforcement
# Prevents commits with forbidden completion claims without proper approval

set -e

echo "🔍 Checking commit message for approval chain compliance..."

# Get the commit message
COMMIT_MSG_FILE=$1
COMMIT_MSG=$(cat "$COMMIT_MSG_FILE")

# Convert to lowercase for comparison
COMMIT_MSG_LOWER=$(echo "$COMMIT_MSG" | tr '[:upper:]' '[:lower:]')

# Define forbidden phrases that require approval chain
FORBIDDEN_PHRASES=(
    "production ready"
    "ready for production"
    "production-ready"
    "deployment successful" 
    "deployed successfully"
    "successfully deployed"
    "system complete"
    "implementation complete"
    "project complete"
    "ready for use"
    "fully functional"
    "fully operational"
    "88/88.*complete"
    "88/88.*ready"
    "88/88.*deployed"
    "100% pass rate.*ready"
    "100% pass rate.*complete"
    "100% pass rate.*deployed"
)

# Safe alternative phrases that are allowed
SAFE_PHRASES=(
    "awaiting code agent"
    "pending technical assessment"
    "development phase complete"
    "ready for code agent evaluation"
    "awaiting tu agent authorization"
    "requires approval chain"
)

VIOLATIONS_FOUND=false
SAFE_ALTERNATIVE_FOUND=false

# Check for violations
for phrase in "${FORBIDDEN_PHRASES[@]}"; do
    if echo "$COMMIT_MSG_LOWER" | grep -E -q "$phrase"; then
        echo "❌ FORBIDDEN PHRASE DETECTED: '$phrase'"
        VIOLATIONS_FOUND=true
    fi
done

# Check for safe alternatives
for phrase in "${SAFE_PHRASES[@]}"; do
    if echo "$COMMIT_MSG_LOWER" | grep -E -q "$phrase"; then
        SAFE_ALTERNATIVE_FOUND=true
        break
    fi
done

if [ "$VIOLATIONS_FOUND" = true ]; then
    echo ""
    echo "🚫 COMMIT BLOCKED - APPROVAL CHAIN VIOLATION"
    echo "============================================"
    echo ""
    echo "Your commit message contains forbidden completion claims."
    echo "These require Code Agent assessment + Tu Agent approval first."
    echo ""
    echo "Forbidden patterns found in your message:"
    echo "\"$COMMIT_MSG\""
    echo ""
    echo "📋 REQUIRED PROCESS:"
    echo "1. Use Task tool with 'code-quality-researcher' for Code Agent assessment"
    echo "2. Wait for Code Agent technical review completion"  
    echo "3. Get Tu Agent final approval"
    echo "4. ONLY THEN make completion/deployment claims"
    echo ""
    echo "✅ SAFE ALTERNATIVES to use instead:"
    echo "- 'Implementation complete - awaiting Code Agent review'"
    echo "- 'Tests completed - pending technical assessment'"
    echo "- 'Development phase complete - requires approval chain'"
    echo "- 'Ready for Code Agent evaluation'"
    echo "- 'Awaiting Tu Agent authorization before deployment claims'"
    echo ""
    echo "📖 See APPROVAL_CHAIN_ENFORCEMENT.md for full guidelines"
    echo ""
    echo "Process Flow: Claude Code → Code Agent → Tu Agent → User"
    echo ""
    exit 1
fi

if [ "$SAFE_ALTERNATIVE_FOUND" = true ]; then
    echo "✅ Safe alternative language detected - approval chain compliance maintained"
fi

# Check if this is a Python code commit
if git diff --cached --name-only | grep -q '\.py$'; then
    echo ""
    echo "🐍 Python code detected in commit"
    
    # Look for Code Agent assessment evidence
    if ! echo "$COMMIT_MSG" | grep -qi "code agent"; then
        echo "⚠️  RECOMMENDATION: Consider Code Agent technical assessment for new Python code"
        echo "   Use: Task tool with 'code-quality-researcher' subagent"
    fi
    
    # Check for SOLID compliance mentions
    if ! echo "$COMMIT_MSG" | grep -qi "solid"; then
        echo "⚠️  REMINDER: SOLID principles compliance assessment may be required"
        echo "   All Python code must adhere to SOLID principles per CLAUDE.md"
    fi
fi

echo "✅ Commit message approved - no approval chain violations detected"
echo ""

exit 0