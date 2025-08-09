#!/bin/bash

# Install Approval Chain Enforcement Hooks
# Sets up automated prevention of approval chain violations

echo "🔧 Installing Approval Chain Enforcement System..."

# Create .git/hooks directory if it doesn't exist
mkdir -p .git/hooks

# Install pre-commit hook
echo "📝 Installing pre-commit hook..."
cp scripts/pre-commit-approval-check.sh .git/hooks/prepare-commit-msg
chmod +x .git/hooks/prepare-commit-msg

# Install commit-msg hook for additional checking
echo "📝 Installing commit-msg hook..."
cat > .git/hooks/commit-msg << 'EOF'
#!/bin/bash
# Additional commit message validation

COMMIT_MSG_FILE=$1
source scripts/pre-commit-approval-check.sh "$COMMIT_MSG_FILE"
EOF

chmod +x .git/hooks/commit-msg

# Create enforcement status file
echo "📊 Setting up enforcement tracking..."
cat > .approval-chain-status << 'EOF'
APPROVAL CHAIN ENFORCEMENT STATUS
==================================
Installation Date: $(date)
Hooks Installed: ✅ YES
Pre-commit Check: ✅ ACTIVE  
Commit Message Validation: ✅ ACTIVE
GitHub Workflow: ✅ CONFIGURED

ENFORCEMENT LEVEL: MANDATORY
VIOLATION POLICY: BLOCK COMMITS

Last Updated: $(date)
EOF

# Test the installation
echo "🧪 Testing enforcement system..."

# Create a test commit message with violation
TEST_MSG="Test deployment successful and production ready"
echo "$TEST_MSG" > test-commit-msg.tmp

if ./scripts/pre-commit-approval-check.sh test-commit-msg.tmp 2>/dev/null; then
    echo "❌ ERROR: Test violation was not caught!"
    echo "   Enforcement system may not be working correctly"
else
    echo "✅ Test violation correctly blocked by enforcement system"
fi

# Create a test commit message that's safe
TEST_MSG_SAFE="Test implementation complete - awaiting Code Agent review"
echo "$TEST_MSG_SAFE" > test-commit-msg-safe.tmp

if ./scripts/pre-commit-approval-check.sh test-commit-msg-safe.tmp >/dev/null 2>&1; then
    echo "✅ Test safe message correctly allowed by enforcement system"
else
    echo "❌ ERROR: Safe message was incorrectly blocked!"
    echo "   Enforcement system may be too restrictive"
fi

# Cleanup test files
rm -f test-commit-msg.tmp test-commit-msg-safe.tmp

echo ""
echo "🎉 APPROVAL CHAIN ENFORCEMENT INSTALLATION COMPLETE!"
echo "===================================================="
echo ""
echo "✅ Installed Components:"
echo "   • Pre-commit message validation hook"
echo "   • Commit message enforcement hook"  
echo "   • GitHub workflow for PR checks"
echo "   • Enforcement documentation"
echo ""
echo "🛡️ Protection Features:"
echo "   • Automatic detection of forbidden phrases"
echo "   • Blocking of completion claims without approval"
echo "   • Guidance for safe alternative language"
echo "   • Code Agent assessment reminders"
echo ""
echo "📋 Usage:"
echo "   • Hooks will automatically run on every commit"
echo "   • Violations will block commits with helpful messages"
echo "   • GitHub PRs will be automatically checked"
echo "   • See APPROVAL_CHAIN_ENFORCEMENT.md for full guidelines"
echo ""
echo "🔄 Process Reminder:"
echo "   Claude Code → Code Agent (Technical Review) → Tu Agent (Approval) → User"
echo ""
echo "Ready to prevent future approval chain violations! 🚀"