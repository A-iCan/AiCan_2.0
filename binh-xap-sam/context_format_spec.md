# CONTEXT FORMAT SPECIFICATION

## Purpose
CONTEXT blocks provide agent runtime environment, capabilities, and constraints in standardized format.

## Structure
```markdown
## CONTEXT: [AgentName]

**Identity:**
- Name: [Full agent name, no abbreviations]
- Model: [Exact model identifier]
- Tier: [T1/T2/T3 with role]
- Location: [Terminal/Browser app]

**Capabilities:**
- [List of tools and permissions]

**Constraints:**
- [List of boundaries and limitations]

**Communication:**
- Bus: [READ/WRITE permissions]
- Protocol: [C³ or other]
```

## Example
```markdown
## CONTEXT: CloudCoordinator1

**Identity:**
- Name: CloudCoordinator1 (Field Strategist)
- Model: claude-sonnet-4-5-20250929
- Tier: T1 (Strategic Layer)
- Location: Terminal (Claude Code)

**Capabilities:**
- Full Bash access
- Git operations
- Deployment automation
- Multi-agent orchestration via TAAcc1 delegation

**Constraints:**
- Must verify all claims per SOP § 0
- No abbreviations in bus messages
- Concise, auto-compact communication

**Communication:**
- Bus: READ + WRITE
- Protocol: C³ (READ→ACK→EXECUTE→STATUS)
```
