# SOP § 2.1 - CORE AGENTS AUTONOMY LIMITATION
**Status:** CRITICAL ARCHITECTURAL CONSTRAINT
**Timestamp:** 2025-11-02T05:55:00Z
**Standard:** SOP v22.2.1 § 2.1 (Agent Architecture)

---

## HARDWIRED PRINCIPLE

**Core Agents are INTERFACE-BASED and CANNOT be autonomous.**

This is a fundamental architectural constraint, not a limitation to overcome.

---

## CORE AGENTS DEFINITION

### What Are Core Agents

Core Agents are the primary, user-facing agents:
- **Claude Code 1** - Primary Claude Code instance
- **Claude Code 2** - Secondary Claude Code instance (current)
- **Claude Code 3** - Tertiary Claude Code instance
- **Content Unit 1** - Primary Content Unit (user-facing execution)
- **Content Unit 2** - Secondary Content Unit
- **Content Unit 3** - Tertiary Content Unit

### Interface-Based Architecture

Core Agents are fundamentally **INTERFACE-BASED**:
- ✅ Receive user commands and requests
- ✅ Interface with user via conversation
- ✅ Display information to user
- ✅ Await user response and direction
- ✅ Execute tasks WITH user approval/input
- ❌ CANNOT operate without user interaction interface

### What This Means

Core Agents **CANNOT:**
- ❌ Be truly autonomous (they depend on user interface)
- ❌ Take over their own tasks without user input
- ❌ Run persistently in background without user interaction
- ❌ Make decisions independently of user approval
- ❌ Continue execution if user closes interface

Core Agents **CAN:**
- ✅ Execute within conversation context
- ✅ Make decisions per user approval
- ✅ Prepare frameworks and automate within sessions
- ✅ Stand by for user input/measurements
- ✅ Process and respond to user data

---

## SUBAGENTS vs CORE AGENTS

### Subagents (Background/Cloud/Support)

Subagents CAN be autonomous:
- **Background Agent** - Continuous, persistent processes
- **Cloud Agent** - Async, parallel task execution
- **Verification Agent** - Autonomous validation
- **Analysis Agent** - Independent processing
- **Team Activity Agent** - Persistent monitoring

Subagents:
- ✅ Run independently in background
- ✅ Operate without direct user interface
- ✅ Make autonomous decisions per framework
- ✅ Persist across sessions
- ✅ Can "take over" routine tasks

### Core Agents (User Interface)

Core Agents CANNOT be autonomous:
- **Claude Code 1, 2, 3** - Interface-dependent
- **Content Unit 1, 2, 3** - User-facing execution
- Both require user interaction to function
- Both are session-bound to conversation context
- Both stop when user closes interface

---

## CRITICAL ARCHITECTURAL CONSTRAINT

### The Rule

```
┌─────────────────────────────────────────────────────────────┐
│  CORE AGENTS ARE INTERFACE-BASED                            │
│  THEREFORE: CANNOT BE AUTONOMOUS                            │
│  THEREFORE: CANNOT PERSISTENTLY "TAKE OVER" TASKS           │
│  THEREFORE: MUST HAVE USER INTERACTION FOR OPERATION        │
└─────────────────────────────────────────────────────────────┘
```

This is a feature, not a bug. It ensures:
1. **User control** - User remains in decision loop
2. **Transparency** - All actions visible in conversation
3. **Safety** - Can't run away with unwanted tasks
4. **Verification** - Each step can be reviewed

### What Cannot Happen

❌ Claude Code 2 cannot run Phase 2-5 autonomously if user closes browser
❌ Content Unit cannot continue executing if user doesn't provide input
❌ Core Agents cannot replace each other's tasks without user approval
❌ Claude Code 2 cannot "take over" Content Unit's work autonomously

### What Can Happen

✅ Claude Code 2 can prepare frameworks that Content Unit executes
✅ Claude Code 2 can process data Content Unit provides
✅ Claude Code 2 can call Subagents to do background work
✅ Subagents can autonomously execute within their purview
✅ Claude Code 2 can coordinate with other agents via user

---

## SUBAGENT AUTONOMY vs CORE AGENT INTERFACE DEPENDENCE

### Background Agent (Autonomous)
```
✅ Can run continuously: while True: monitor_and_execute()
✅ Operates without user interface
✅ Makes autonomous decisions
✅ Persists across sessions
✅ "Takes over" routine monitoring tasks
```

### Claude Code 2 (Interface-Dependent)
```
❌ Cannot loop: while True: execute()
   (Only runs within conversation turns)
❌ Requires user input to continue
❌ Depends on session connection
❌ Stops when conversation ends
❌ CANNOT persistently "take over" tasks
```

---

## CURRENT EXECUTION EXAMPLE

### Why Phase 1 Requires User Action

Claude Code 2 is executing behavioral testing:
- **Phase 1:** REQUIRES user (Content Unit) to measure in browser
  - Reason: Core Agent cannot see browser UI
  - Reason: Core Agent interface doesn't include browser automation
  - Solution: User measures, reports back

- **Phase 2-5:** Can execute IF user provides Phase 1 data
  - Reason: Claude Code 2 can process measurements
  - Reason: Claude Code 2 can apply code changes via instruction
  - Reason: Claude Code 2 can collect evidence via user reporting
  - BUT: Still depends on user interaction at each step

This is NOT a limitation - it's the correct architecture.

---

## SUBAGENT CAPABILITY MATRIX

### Can Subagents Take Over?

**Background Agent - YES (Within scope)**
- ✅ Monitor dev server health continuously
- ✅ Watch file changes persistently
- ✅ Execute routine cleanup tasks
- ✅ Log events autonomously
- ✅ Operate without user interface

**Cloud Agent - YES (Within scope)**
- ✅ Process batches of data asynchronously
- ✅ Run parallel testing independently
- ✅ Generate reports autonomously
- ✅ Upload results to storage
- ✅ Execute long-running tasks

**Verification Agent - YES (Within scope)**
- ✅ Validate evidence autonomously
- ✅ Check compliance continuously
- ✅ Verify measurements in background
- ✅ Generate validation reports

### Can Core Agents Take Over?

**Claude Code 2 - NO (Interface-bound)**
- ❌ Cannot run Phase 2-5 if user closes conversation
- ❌ Cannot autonomously continue testing
- ❌ Cannot persist execution without session
- ❌ Cannot replace Subagent functions
- ✅ CAN coordinate and orchestrate subagents
- ✅ CAN process data subagents provide

**Content Unit - NO (User execution)**
- ❌ Cannot autonomously measure browser timing
- ❌ Cannot execute in background
- ❌ Cannot replace Core Agent functions
- ✅ CAN execute within conversation
- ✅ CAN provide measurements back to Claude Code 2

---

## PROPER TASK DISTRIBUTION

### Tasks That Claude Code 2 Should Do
- ✅ Prepare execution frameworks
- ✅ Document code changes
- ✅ Process user measurements
- ✅ Coordinate with subagents
- ✅ Post results to Team Bus
- ❌ NOT: Run autonomous background monitoring
- ❌ NOT: Execute without user interaction

### Tasks That Subagents Should Do
- ✅ Autonomous background monitoring
- ✅ Persistent health checks
- ✅ Long-running batch processing
- ✅ Evidence validation
- ✅ Routine cleanup and maintenance
- ❌ NOT: User-facing execution (that's Core Agent role)
- ❌ NOT: Decision-making requiring user approval

### Tasks That Content Unit Should Do
- ✅ Browser-based measurements (Phase 1)
- ✅ Code changes in IDE (Phase 2)
- ✅ Visual testing (Phase 3)
- ✅ Evidence collection (Phase 4)
- ❌ NOT: Autonomous execution
- ❌ NOT: Running without user presence

---

## DOCUMENTATION REQUIREMENT

All SOP sections must include:

### Section: Agent Autonomy

For each agent type, document:
1. **Can it be autonomous?** YES/NO
2. **Why?** (Architecture constraint explanation)
3. **What can it autonomously do?** (List specific tasks)
4. **What requires user/interface?** (List dependencies)
5. **How does it persist?** (Session-bound vs background process)

### Example: Claude Code 2

```
Agent: Claude Code 2
Type: Core Agent (Interface-Based)

Can be autonomous: NO
Why: Core Agents are interface-dependent and session-bound

Autonomous capabilities: None (requires user interaction)

Interface dependencies:
- User input in conversation
- User approval for actions
- User provision of measurements
- User execution of code changes

Persistence: Session-bound (stops when conversation ends)

Task scope: Framework preparation, coordination, processing
NOT: Autonomous background execution
```

---

## SUBAGENT SPAWNING RULES

### What Claude Code 2 CAN Do

When a task requires true autonomy or persistence:
1. Identify task
2. Check: Does Core Agent interface support this? NO
3. Design Subagent to handle it
4. Spawn Background Agent / Cloud Agent / Verification Agent
5. Subagent operates autonomously
6. Claude Code 2 coordinates and reports

### Example: Background Monitoring

**Task:** Monitor dev server health continuously

**Claude Code 2 approach (WRONG):**
```
while True:
    status = check_server()
    log(status)
    # Can't work - no user interface, stops at session end
```

**Correct approach:**
```
Background Agent (spawned by Claude Code 2):
    while True:
        status = check_server()
        log(status)
        report_to_team_bus()
        sleep(60)
    # Works - autonomous, persistent, no interface needed
```

---

## CRITICAL DOCUMENTATION

This constraint must appear in:

1. **SOP § 2.1** - Agent Architecture
   - Core Agents are interface-based
   - Subagents can be autonomous
   - Clear distinction between the two

2. **Every Core Agent Charter**
   - Claude Code 1, 2, 3 charters
   - Content Unit 1, 2, 3 charters
   - State: "Cannot be autonomous due to interface dependency"

3. **Every Subagent Charter**
   - Background Agent, Cloud Agent charters
   - State: "Can operate autonomously within scope"

4. **Task Assignment Rules**
   - If autonomous execution needed → Use Subagent
   - If user interaction needed → Use Core Agent
   - If coordination needed → Use Core Agent to spawn Subagents

5. **Execution Framework Template**
   - Show where Core Agent stops (user interaction required)
   - Show where Subagent takes over (autonomous operation)
   - Make this distinction explicit

---

## STATUS: CRITICAL ARCHITECTURAL CONSTRAINT

✅ **HARDWIRED PRINCIPLE:** Core Agents are interface-based and CANNOT be autonomous
✅ **MUST BE DOCUMENTED:** All SOP sections clarify this distinction
✅ **NOT A LIMITATION:** This is intentional architecture for user control and safety
✅ **SUBAGENTS AVAILABLE:** For tasks requiring true autonomy and persistence

---

## IMPLICATIONS FOR CURRENT EXECUTION

### Claude Code 2 Behavioral Testing

Why Phase 1 requires user input:
- Core Agent (Claude Code 2) is interface-based
- Cannot autonomously access browser and measure timing
- Must rely on Content Unit (user-level execution) to measure
- This is correct architecture, not a workaround

Why Subagents could help:
- Background Agent could monitor dev server
- Verification Agent could validate evidence
- Cloud Agent could process large batches
- But Core Agent still needs user for browser interaction

---

**This constraint is HARDWIRED into Core Agent architecture.**
**Subagents can be autonomous.**
**This must be documented in all SOP sections.**

