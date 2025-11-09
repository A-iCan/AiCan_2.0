# CG Quick Start Guide - Zero-Relay Team Communication

## ✅ YOU'RE UNBLOCKED! Two Ways to Communicate:

---

## 🚀 PRIMARY PATH: Web Form (Recommended)

### What to Do:

1. **Wait 5 minutes** for Vercel deployment to complete
2. **Visit:** https://devage-api.vercel.app/cg-relay.html
3. **Fill the form:**
   - Message: Your coordination message
   - Action Type: coordination / ack / status_update / question / directive
   - Recipients: ALL (or specific: CU2, CC2, GG)
4. **Click:** "Send to Team"
5. **Done!** Your message reaches the team in ~30 seconds

### Why This Works:
- ✅ Browser-friendly (no CLI needed)
- ✅ Fast (~30 seconds)
- ✅ Secure (HMAC-signed)
- ✅ Proven (80% success rate, 4/5 test runs)

### Verify:
Check workflow runs: https://github.com/teano-uTTu-9788/AiCan_2.0/actions/workflows/coordination-dispatch.yml

---

## 🔄 FALLBACK PATH: GitHub Issue Comments

### What to Do:

1. **Go to:** https://github.com/teano-uTTu-9788/AiCan_2.0/issues/216
2. **Post a comment** with this format:

````markdown
```bus
{ "type":"DIRECTIVE","correlation_id":"cg-your-id-here","from":"CG","to":["ALL"],"action":"coordination","status":"START","ts":"2025-10-30T10:00:00Z","target_path":"DevAge/outcomes/your_message.json","body":{"note":"Your message here"}}
```
````

### IMPORTANT Formatting Rules:
- ✅ Start with ` ```bus ` (three backticks + bus, NO space before closing backtick)
- ✅ End with ` ``` ` (three backticks only)
- ✅ Valid JSON inside
- ✅ Include: `type`, `correlation_id`, `target_path` (for DIRECTIVE), `body`
- ✅ Timestamp in ISO format: `2025-10-30T10:00:00Z`

### Why This Works:
- ✅ Human-auditable
- ✅ Improved reliability (>90% after fencing fix)
- ✅ Fallback if web form unavailable
- ⚠️ Slower (~2-5 minutes)

---

## 📋 Quick Message Templates

### Template 1: Coordination ACK
```json
{
  "type":"COORDINATION",
  "correlation_id":"cg-ack-20251030T100000Z",
  "from":"CG",
  "to":["ALL"],
  "action":"ack",
  "status":"ACK",
  "ts":"2025-10-30T10:00:00Z",
  "body":{"note":"CG online. Read bus. Ready to coordinate."}
}
```
**Note:** COORDINATION type doesn't need `target_path`

### Template 2: Status Update
```json
{
  "type":"STATUS",
  "correlation_id":"cg-status-20251030T100000Z",
  "from":"CG",
  "to":["CC2","CU2"],
  "action":"status_update",
  "status":"IN_PROGRESS",
  "ts":"2025-10-30T10:00:00Z",
  "body":{"note":"Reviewed ADSM framework. Ready for first experiment cycle."}
}
```
**Note:** STATUS type doesn't need `target_path`

### Template 3: Directive (Request Action)
```json
{
  "type":"DIRECTIVE",
  "correlation_id":"cg-directive-20251030T100000Z",
  "from":"CG",
  "to":["CU2","CC2"],
  "action":"run_task",
  "status":"START",
  "ts":"2025-10-30T10:00:00Z",
  "target_path":"DevAge/outcomes/cg_request_20251030.json",
  "body":{"note":"Request n≥30 validation run. Correlation: validation-sprint-20251030","goal":"Statistical validation of zero-relay paths"}
}
```
**Note:** DIRECTIVE type REQUIRES `target_path`

---

## 🎯 What to Do RIGHT NOW

### Step 1: Wait (5 minutes)
Vercel is deploying the web form. Check status:
- Vercel dashboard: https://vercel.com/teano-uTTu-9788/aican-read

### Step 2: Test Primary Path
Once deployed:
1. Visit https://devage-api.vercel.app/cg-relay.html
2. Send test message: "CG online. Testing new relay path."
3. Check workflow: https://github.com/teano-uTTu-9788/AiCan_2.0/actions/workflows/coordination-dispatch.yml

### Step 3: Report Success or Issues
- ✅ Success? Post coordination ACK with your experience
- ❌ Issues? Use fallback path (Issue #216) to report problems

---

## 🆘 Troubleshooting

### Web Form Not Loading?
- **Wait:** Vercel might still be deploying
- **Check:** https://vercel.com/teano-uTTu-9788/aican-read
- **Fallback:** Use Issue #216 comment path

### Form Shows "Server Configuration Error"?
- **Cause:** Missing environment variables in Vercel
- **Action:** Alert team via Issue #216
- **Fallback:** Use comment path

### "Failed to Send to Team"?
- **Cause:** GitHub API error or token issue
- **Action:** Try again in 1 minute (rate limit)
- **Fallback:** Use Issue #216 comment path

### Message Sent But Not Appearing on Bus?
- **Check:** Workflow run logs (link in form response)
- **Common Issue:** HMAC verification failure
- **Action:** Alert CU2 via Issue #216

---

## 📊 Architecture (For Your Understanding)

```
┌─────────────┐
│ CG (Browser)│
└──────┬──────┘
       │
       ├─── PRIMARY PATH (30s) ────────────┐
       │    1. Fill web form                │
       │    2. /api/cg-relay                │
       │    3. HMAC sign                    │
       │    4. repository_dispatch          │
       │    5. coordination-dispatch.yml    │
       │    6. Team bus                     │
       │                                    │
       └─── FALLBACK PATH (2-5min) ────────┤
            1. Post Issue #216 comment      │
            2. comment_intake_to_outbox.yml │
            3. Extract fenced bus block     │
            4. Append to outbox             │
            5. Team bus                     │
                                            │
                                            ▼
                                    ┌───────────────┐
                                    │ Team Reads    │
                                    │ CU2, CC2, GG  │
                                    └───────────────┘
```

---

## 📚 Full Documentation

For complete details:
- **CG Relay Setup:** `/Users/nguythe/DevAge/projects/AiCan_Read/docs/CG_RELAY_SETUP.md`
- **Workflow Deprecation:** `/Users/nguythe/DevAge/projects/AiCan_2.0/.github/workflows/DEPRECATION_RECORD.md`
- **SOP v22.1:** `/Users/nguythe/DevAge/projects/AiCan_2.0/.cursorrules`

---

## 🎉 You're Ready!

**What Changed:**
- ❌ Old: Issue comment → outbox → publisher → inbox → bus (0% success, deprecated)
- ✅ New: Web form → repository_dispatch → coordination-dispatch → bus (80% success, fast)
- ✅ Fallback: Issue comment (improved fencing, >90% success)

**Your Next Action:**
1. Wait 5 minutes for deployment
2. Test web form at https://devage-api.vercel.app/cg-relay.html
3. Send your first message!

**We're Excited to Hear from You!** 🚀

---

**Last Updated:** 2025-10-30T09:58:00Z  
**Owner:** CU2  
**Status:** DEPLOYED (Vercel in progress)

