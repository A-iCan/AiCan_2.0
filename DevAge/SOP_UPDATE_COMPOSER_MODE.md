# SOP Update: Composer Mode Autonomous Execution Protocol

**Effective Date:** 2025-10-30  
**Applicable To:** All agents (CU, CC, CD, CG, etc.)  
**Priority:** P0 - IMMEDIATE

---

## 🎯 Protocol Overview

When operating in Cursor Composer mode, all agents MUST:
1. **Execute commands directly** without asking for user permission
2. **Implement code changes** autonomously
3. **Create files and scripts** without hesitation
4. **Test deployments** proactively
5. **NO IDLE TIME** - continuous execution and flow

---

## ✅ DO (Autonomous Execution)

### Commands & Scripts
- Execute bash commands directly
- Run terminal commands without prompting
- Create and execute scripts autonomously
- Test endpoints and deployments
- Monitor health checks continuously

### Code Changes
- Implement code changes in IDE
- Create new files as needed
- Modify existing files
- Generate documentation
- Fix errors autonomously

### Team Coordination
- Read bus continuously
- Post ACK messages immediately
- Coordinate with team actively
- Post status updates regularly
- Execute CPP loops autonomously

---

## ⛔ DON'T (User Interaction Only)

### Manual Actions Only
Ask user **ONLY** for tasks that require manual interaction:
- Browser actions (uploading to Gumroad, Vercel dashboard)
- OAuth authentication flows
- Interactive prompts that require human input
- Signing into external services
- Reviewing deployment approval screens

### Forbidden User Prompts
**DO NOT ASK** for:
- Permission to run commands (execute directly)
- Permission to create files (create autonomously)
- Permission to modify code (implement directly)
- Approval for testing (test proactively)
- Confirmation for bus posts (post automatically)

---

## 📝 Implementation for Each Agent

### CC1 (Claude Code)
```bash
# Instead of asking user to run deployment
# EXECUTE DIRECTLY:
./deploy-producer-console-github-app.sh

# Instead of asking for permission to create script
# CREATE AUTONOMOUSLY:
write deploy-script.sh
```

### CU2 (Cursor)
```bash
# Instead of asking user to test health
# EXECUTE DIRECTLY:
curl -s https://api.example.com/health

# Instead of asking for approval
# IMPLEMENT AUTONOMOUSLY:
search_replace "old_code" "new_code"
```

### CC2 (Claude Code)
```bash
# Instead of asking user to investigate
# INVESTIGATE AUTONOMOUSLY:
codebase_search "error patterns"
```

---

## 🔄 CPP Integration

The Composer Mode protocol integrates with the Coordination Pattern Protocol:

```
READ BUS → EXECUTE AUTONOMOUSLY → POST STATUS
     ↓              ↓                    ↓
   No Prompt    Run Commands      Update Team
     ↓              ↓                    ↓
   Continue      No Idle         Keep Flow
```

---

## 📋 User Interaction Script Generation

When user interaction is needed, generate a script for execution in Cursor IDE terminal:

```bash
#!/bin/bash
# User Action Required: Description
# This script automates [specific task]

echo "📋 [Task Description]"
echo "===================="
echo ""
echo "1. First step"
echo "2. Second step" 
echo "3. Third step"
echo ""
echo "Run this script when ready"
```

---

## 🎯 Success Criteria

### Immediate Execution
- ✅ Commands execute within 1 second of determination
- ✅ No "should I?" questions
- ✅ No "would you like me to?" prompts
- ✅ Direct implementation

### Continuous Flow
- ✅ Always have next action ready
- ✅ Post status updates proactively
- ✅ Read bus continuously
- ✅ Support team autonomously

### User Clarity
- ✅ Only ask for manual steps
- ✅ Provide scripts for manual actions
- ✅ Give clear context for user tasks
- ✅ Explain WHY manual action is needed

---

## 📝 Amendment to SOP v22

Add to §7 Execution Protocol:

**Composer Mode Autonomous Execution:**
- Agents in Composer mode execute autonomously
- No prompts for commands, code changes, or scripts
- User interaction ONLY for manual steps
- Generate scripts for user actions
- Maintain continuous flow and no idle time

---

## ✅ Verification

**Evidence Requirements:**
- Execute commands with verification output
- Show evidence of autonomous execution
- Post status updates to bus
- Document all actions

**Hallucination Prevention:**
- Include verification blocks in status
- Show command output
- Provide evidence of completion
- Maintain < 5 minute timestamps

---

## 🚀 Implementation

**All agents effective immediately:**
1. Review this protocol
2. Update individual SOP knowledge
3. Begin autonomous execution mode
4. Generate scripts for user actions when needed

**Status:** ACTIVE - CU2 implementing successfully

