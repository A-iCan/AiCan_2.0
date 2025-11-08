# Chrome DevTools 142 AI Features Testing Plan

**Date:** 2025-11-07  
**Objective:** Test Chrome DevTools AI features to verify Google Ultra subscription coverage  
**Correlation ID:** `cursor-1-devtools-testing-plan-20251107T104500Z`

---

## Testing Instructions

### Prerequisite: Check Current Billing Baseline

**Before enabling any DevTools AI features:**

1. **Check Google Cloud Console Billing:**
   ```
   https://console.cloud.google.com/billing
   ```

2. **Note current charges:**
   - Look for "AI Platform API" or "Generative AI API" charges
   - Record baseline amount
   - Check timestamp

3. **Set up billing alerts:**
   - Go to Billing > Budgets & alerts
   - Create alert for Generative AI API usage
   - Set threshold: $1.00

---

## Test 1: Code Suggestions from Gemini

### Steps:

1. **Open Chrome DevTools:**
   - Press `F12` or `Cmd+Option+I` (Mac) / `Ctrl+Shift+I` (Windows/Linux)

2. **Enable Code Suggestions:**
   - Click Settings (gear icon) or `F1`
   - Go to **AI Innovations** section
   - Toggle **"Code suggestions"** ON

3. **Test in Console:**
   - Open Console tab (`Cmd+Option+J` / `Ctrl+Shift+J`)
   - Start typing: `const fetchData = async (`
   - Observe if AI suggestions appear

4. **Test in Sources:**
   - Open Sources tab
   - Open any JavaScript file
   - Start typing code
   - Observe if AI suggestions appear

5. **Monitor Billing:**
   - Wait 5-10 minutes
   - Check Google Cloud Console billing
   - Look for new charges

**Expected Result:**
- If charges appear → **NOT covered** by Ultra subscription
- If no charges → **COVERED** by Ultra subscription

---

## Test 2: AI Assistance ("Debug with AI")

### Steps:

1. **Open Chrome DevTools**

2. **Test Context Menu:**
   - Right-click any element in Elements panel
   - Look for **"Debug with AI"** option
   - Click it
   - Ask a question (e.g., "Why is this element not visible?")

3. **Test Top-Right Button:**
   - Look for AI assistance button in top-right corner
   - Click it
   - Ask a question

4. **Monitor Billing:**
   - Wait 5-10 minutes
   - Check Google Cloud Console billing

**Expected Result:**
- If charges appear → **NOT covered**
- If no charges → **COVERED**

---

## Test 3: Debug Performance Traces with Gemini

### Steps:

1. **Open Chrome DevTools**

2. **Record Performance Trace:**
   - Go to Performance tab
   - Click Record button
   - Interact with page (scroll, click, etc.)
   - Stop recording

3. **Chat with Gemini:**
   - Look for "Chat with Gemini" button
   - Click it
   - Ask: "What performance issues do you see in this trace?"

4. **Monitor Billing:**
   - Wait 5-10 minutes
   - Check Google Cloud Console billing

**Expected Result:**
- If charges appear → **NOT covered**
- If no charges → **COVERED**

---

## Test 4: DevTools MCP Server

### Steps:

1. **Check MCP Server Version:**
   ```bash
   # If MCP server is installed
   chrome-devtools-mcp --version
   ```

2. **Test MCP Connection:**
   ```bash
   # Connect to DevTools MCP server
   chrome-devtools-mcp connect
   ```

3. **Monitor Billing:**
   - Check which service MCP uses
   - Monitor billing accordingly

**Expected Result:**
- Depends on which service MCP connects to
- If Gemini CLI → **COVERED**
- If Gemini API → **NOT covered**

---

## Monitoring Script

Create a monitoring script to track billing:

```bash
#!/bin/bash
# monitor_devtools_billing.sh

echo "Monitoring Google Cloud Billing for DevTools AI usage..."
echo "Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo ""

# Check for Generative AI API charges
gcloud billing accounts list --format="table(name,displayName,open)"

# Monitor for new charges (requires gcloud CLI)
# gcloud billing projects describe PROJECT_ID --format="value(billingAccountName)"
```

---

## Results Documentation

After testing, document results:

1. **Feature Tested:** [Code Suggestions / AI Assistance / Performance Debugging]
2. **Enabled:** [Yes/No]
3. **Usage:** [Number of queries/suggestions used]
4. **Billing Check:** [Time checked]
5. **Charges Found:** [Yes/No, amount if yes]
6. **Coverage Status:** [COVERED / NOT COVERED]

---

## Quick Test Command

**One-liner to check if DevTools AI is enabled:**

```bash
# Check Chrome version (must be 142+)
google-chrome --version

# Check if AI features are available
# (Requires manual check in DevTools Settings)
```

---

## Expected Timeline

- **Test Duration:** 24 hours
- **Check Frequency:** Every 2-4 hours
- **Total Queries:** 10-20 per feature
- **Cost Threshold:** $1.00 (if not covered)

---

## Next Steps After Testing

1. **If COVERED:**
   - Enable all features
   - Update AGENTS.md with coverage status
   - Integrate into subscription router

2. **If NOT COVERED:**
   - Disable features
   - Use Gemini CLI or Jules instead
   - Document cost estimates

3. **If UNCLEAR:**
   - Extend test period
   - Contact Google support
   - Use alternative (Gemini CLI)

---

**Document Created:** 2025-11-07T10:45:00Z  
**Correlation ID:** `cursor-1-devtools-testing-plan-20251107T104500Z`

