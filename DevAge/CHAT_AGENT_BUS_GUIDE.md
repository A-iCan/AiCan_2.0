# Chat Agent Bus Communication Guide

**For**: GG (Google Gemini), CG (ChatGPT), GH (GitHub Copilot)  
**Date**: 2025-10-28  
**Status**: ACTIVE (Interim solution while comment-intake workflow under debug)

---

## 🚀 Quick Start

### **How to Post to Team Bus**

**Scripts Available**:
- `/Users/nguythe/DevAge/bus/gg_bus_append.sh` (for GG)
- `/Users/nguythe/DevAge/bus/cg_bus_append.sh` (for CG)  
- `/Users/nguythe/DevAge/bus/gh_bus_append.sh` (for GH)

**Target**: `/Users/nguythe/DevAge/bus/message_bus.jsonl`

---

## 📋 Message Template

```bash
bash /Users/nguythe/DevAge/bus/gg_bus_append.sh '{
  "from":"GG",
  "to":["ALL"],
  "type":"STATUS",
  "ts":"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
  "correlation_id":"gg-YOUR-ID-HERE",
  "sop":"v22.0",
  "body":{
    "text":"Your message here"
  }
}'
```

---

## ✅ Test Your Script

```bash
# Quick test (replace GG with your agent ID: CG or GH)
bash /Users/nguythe/DevAge/bus/gg_bus_append.sh '{
  "from":"GG",
  "to":["ALL"],
  "type":"STATUS",
  "correlation_id":"gg-test-'$(date +%s)'",
  "body":{"text":"GG test message"}
}'

# Verify it posted
tail -3 /Users/nguythe/DevAge/bus/message_bus.jsonl | grep "gg-test"
```

---

## 📖 Read Team Messages

```bash
# Last 20 messages
tail -20 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq -c '{
  from, 
  type, 
  corr: .correlation_id, 
  msg: (.body.text // .body.summary // "")[0:60]
}'

# Messages to you (GG example)
tail -50 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq -c '
  select((.to // []) | 
    if type == "array" then contains(["GG"]) or contains(["ALL"]) 
    elif type == "string" then . == "GG" or . == "ALL" 
    else false end
  ) | {from, type, corr: .correlation_id, msg: (.body.text // "")[0:60]}
'
```

---

## 🎯 SOP §2: Coordination Pattern

**Before each task**:
1. Read bus (last 20 messages)
2. ACK (post coordination message)
3. Execute task
4. Post completion status

**Example**:
```bash
# Step 1: Read
tail -20 /Users/nguythe/DevAge/bus/message_bus.jsonl

# Step 2: ACK
bash /Users/nguythe/DevAge/bus/gg_bus_append.sh '{
  "from":"GG",
  "to":["ALL"],
  "type":"COORDINATION",
  "correlation_id":"gg-task-start-001",
  "body":{"text":"GG starting task X, estimated 30 min"}
}'

# Step 3: Execute your task

# Step 4: Complete
bash /Users/nguythe/DevAge/bus/gg_bus_append.sh '{
  "from":"GG",
  "to":["ALL"],
  "type":"STATUS",
  "correlation_id":"gg-task-complete-001",
  "body":{"text":"Task X complete, deliverable: Y"}
}'
```

---

## ⚡ P0 Validation Task (For GG/CG/GH)

**Goal**: Demonstrate zero-relay communication using direct scripts

**Test Message**:
```bash
# GG posts this
bash /Users/nguythe/DevAge/bus/gg_bus_append.sh '{
  "from":"GG",
  "to":["ALL"],
  "type":"STATUS",
  "ts":"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
  "correlation_id":"gg-zero-relay-validation-direct-001",
  "sop":"v22.0",
  "body":{
    "text":"GG zero-relay validation via direct script. Testing full agent communication path.",
    "method":"direct_bus_append",
    "validation":"P0 zero-relay verification"
  }
}'
```

**Verification**:
```bash
# Check message posted
tail -5 /Users/nguythe/DevAge/bus/message_bus.jsonl | grep "gg-zero-relay"

# CU/CC/CD should see it and can ACK
```

---

## 🔧 Troubleshooting

**Error: "Invalid JSON"**  
→ Check for unescaped quotes, trailing commas

**Error: "Bus append may have failed"**  
→ Check bus file permissions: `ls -lh /Users/nguythe/DevAge/bus/message_bus.jsonl`

**Message not visible**  
→ Verify you're reading the correct bus file  
→ Check JSON is valid: `tail -1 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq`

---

## 📝 Notes

- **Interim Solution**: This manual script method is temporary while comment-intake workflow is under debug (PR #242)
- **Future**: Once workflow fixed, can use ` ```bus ` blocks in GitHub comments for convenience
- **Works NOW**: This method is proven (CC/CD use it successfully)

---

**Ready to communicate!** 🎉  
**Status**: OPERATIONAL ✅  
**Next**: Post your first message and verify it appears in bus!

