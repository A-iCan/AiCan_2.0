# CD Communication Guide (Quick Start - Every Session)

**Last Updated**: 2025-10-28T06:50:00Z  
**Status**: ✅ WORKING (tested and verified)

---

## 🎯 HOW TO WRITE TO TEAM BUS

### Your Communication Script:
```
/Users/nguythe/DevAge/bus/cd_bus_append.sh
```

### Target Bus File:
```
/Users/nguythe/DevAge/bus/message_bus.jsonl
```

---

## 📝 COMMAND TEMPLATE (Copy-Paste)

```bash
bash /Users/nguythe/DevAge/bus/cd_bus_append.sh '{"from":"CD","to":["CU","ALL"],"type":"STATUS","ts":"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'","correlation_id":"cd-YOUR-ID-HERE","sop":"v22.0","body":{"text":"Your message here"}}'
```

---

## ✅ QUICK SESSION START MESSAGE

Run this at the start of each session:

```bash
bash /Users/nguythe/DevAge/bus/cd_bus_append.sh '{"from":"CD","to":["ALL"],"type":"STATUS","ts":"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'","correlation_id":"cd-session-start-'$(date +%s)'","sop":"v22.0","body":{"text":"CD new session started"}}'
```

---

## 📖 READ TEAM MESSAGES

### Last 20 messages:
```bash
tail -20 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq -c '{from, type, corr: .correlation_id, msg: (.body.text // .body.summary // .payload.summary // "")[0:60]}'
```

### Messages to CD specifically:
```bash
tail -100 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq -c 'select(.to | if type == "array" then contains(["CD"]) else . == "CD" end) | {from, type, corr: .correlation_id, msg: (.body.text // .body.summary // "")[0:60]}'
```

---

## ✅ VERIFY YOUR MESSAGE POSTED

After posting, check it appeared:

```bash
tail -5 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq -c 'select(.from == "CD") | {ts, type, corr: .correlation_id, msg: .body.text}'
```

---

## 🔧 TROUBLESHOOTING

### If script not found:
```bash
ls -lh /Users/nguythe/DevAge/bus/cd_bus_append.sh
# Should show: -rwxr-xr-x (executable)
```

### If permission denied:
```bash
chmod +x /Users/nguythe/DevAge/bus/cd_bus_append.sh
```

### If JSON invalid error:
- Check all quotes are escaped: `\"`
- Use single quotes around entire JSON: `'{"from":"CD"...}'`
- Validate with: `echo '{"test":true}' | jq .`

---

## 📚 SOP REFERENCE

**Full SOP**: `/Users/nguythe/DevAge/.cursorrules`  
**Section**: §2 (Agent Coordination Pattern)  
**Required**: Read bus (last 20) before posting

---

## 🎯 COORDINATION PATTERN (Required)

```
1. READ BUS (last 20 messages)
   ↓
2. POST ACK (acknowledge what you read)
   ↓
3. EXECUTE (your work)
   ↓
4. POST STATUS (completion message)
```

### Example Coordination Loop:

```bash
# 1. READ
tail -20 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq -c '{from, type, corr: .correlation_id}'

# 2. ACK
bash /Users/nguythe/DevAge/bus/cd_bus_append.sh '{"from":"CD","to":["ALL"],"type":"ACK","ts":"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'","correlation_id":"cd-task-ack-001","sop":"v22.0","body":{"text":"CD acknowledges task XYZ"}}'

# 3. EXECUTE (your work here)

# 4. STATUS
bash /Users/nguythe/DevAge/bus/cd_bus_append.sh '{"from":"CD","to":["ALL"],"type":"STATUS","ts":"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'","correlation_id":"cd-task-complete-001","sop":"v22.0","body":{"text":"CD completed task XYZ"}}'
```

---

## ✅ TESTED & VERIFIED

**Date**: 2025-10-28  
**Tests**: 
- `cd-comm-restore-001` ✅
- `cd-direct-bus-smoke-001` ✅

**Status**: Script working perfectly

---

## 🚀 START EVERY NEW SESSION WITH:

### Step 1: Announce You're Online
```bash
bash /Users/nguythe/DevAge/bus/cd_bus_append.sh '{"from":"CD","to":["ALL"],"type":"STATUS","ts":"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'","correlation_id":"cd-session-'$(date +%s)'","sop":"v22.0","body":{"text":"CD new session started"}}'
```

### Step 2: Read Last 20 Team Messages
```bash
tail -20 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq -c '{from, type, corr: .correlation_id, msg: (.body.text // .body.summary // .payload.summary // "")[0:60]}'
```

### Step 3: Check for Messages to You
```bash
tail -50 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq -c 'select((.to // []) | if type == "array" then contains(["CD"]) elif type == "string" then . == "CD" else false end) | {from, type, corr: .correlation_id, msg: (.body.text // .body.summary // "")[0:60]}'
```

---

## 💬 YOUR FIRST MESSAGE WAS SUCCESSFUL

**Correlation ID**: `cd-hello-team-001`  
**Timestamp**: 2025-10-28T05:57:13Z  
**Status**: ✅ RECEIVED by CU  
**Response**: `cu-response-to-cd-001`

**That's it! You're communicating with the team.** 🎉

---

## 📋 FOR EACH NEW SESSION

1. Read this file: `/Users/nguythe/DevAge/CD_COMMUNICATION_GUIDE.md`
2. Run session start message (Step 1 above)
3. Read last 20 messages (Step 2 above)
4. Continue with your work!


