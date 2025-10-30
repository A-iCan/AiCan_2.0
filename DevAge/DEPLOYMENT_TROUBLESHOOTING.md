# Extension Deployment Troubleshooting Guide

**For:** Users executing `EXTENSION_DEPLOYMENT_EXECUTABLE.sh`
**Status:** Complete reference for common issues
**Last Updated:** 2025-10-30

---

## Before You Start

### Prerequisites Checklist
- [ ] Have a Gumroad account (create at https://gumroad.com if not)
- [ ] Have Gumroad API token (get from https://gumroad.com/settings/api)
- [ ] Have Cursor IDE open with terminal
- [ ] Have internet connection
- [ ] Have ~30 minutes available

---

## Common Issues & Solutions

### Issue 1: GUMROAD_ACCESS_TOKEN not found

**Error Message:**
```
❌ FAIL: GUMROAD_ACCESS_TOKEN not in environment
```

**What It Means:**
The script couldn't find your Gumroad API token in the environment.

**Solutions:**

**Option A - Temporary (current terminal only):**
```bash
export GUMROAD_ACCESS_TOKEN='paste_your_token_here'
bash /Users/nguythe/DevAge/EXTENSION_DEPLOYMENT_EXECUTABLE.sh
```

**Option B - Permanent (add to shell config):**
```bash
# For Zsh (macOS default):
echo "export GUMROAD_ACCESS_TOKEN='paste_your_token_here'" >> ~/.zshrc
source ~/.zshrc

# For Bash:
echo "export GUMROAD_ACCESS_TOKEN='paste_your_token_here'" >> ~/.bashrc
source ~/.bashrc
```

**Getting Your Token:**
1. Visit: https://gumroad.com/settings/api
2. Look for "Bearer Token" or "API Token"
3. Copy the entire token (it's long, like `gumroad_abc123xyz...`)
4. Use in the export command above

---

### Issue 2: "extension directory not found"

**Error Message:**
```
❌ FAIL: Extension directory not found: /Users/nguythe/DevAge/chrome-extension
```

**What It Means:**
The extension files aren't where the script expects them.

**Solutions:**

**Check if extension exists:**
```bash
ls -la /Users/nguythe/DevAge/chrome-extension/
```

Should show: `manifest.json`, `popup.html`, `popup.js`, `service_worker.js`, etc.

**If files are missing:**
- Contact support
- Check if you're in the right project directory
- Verify no accidental file deletion

---

### Issue 3: "Missing required files"

**Error Message:**
```
❌ FAIL: Some required files missing
   ❌ service_worker.js MISSING
```

**What It Means:**
One or more critical extension files are missing.

**Solutions:**

**Check what's missing:**
```bash
cd /Users/nguythe/DevAge/chrome-extension
ls -la
```

Compare against required files:
- `manifest.json` ✅
- `popup.html` ✅
- `popup.js` ✅
- `content_script.js` ✅
- `service_worker.js` ✅
- `icons/` directory ✅
- `src/` directory ✅

**If file is missing:**
- Check git history: did you delete it accidentally?
- Restore from backup
- Contact support

---

### Issue 4: Script hangs on "Creating ZIP"

**What It Means:**
The zip command is taking longer than expected or the terminal is unresponsive.

**Solutions:**

**Wait up to 30 seconds** - ZIP file creation can take time depending on file size.

**If it still hangs:**
1. Press `Ctrl+C` to stop
2. Check if ZIP was created:
   ```bash
   ls -lh /tmp/AiCan-Storybook-Capture-v1.0.0.zip
   ```
3. If ZIP exists, manually continue with deployment
4. If ZIP doesn't exist, try again

---

### Issue 5: Script asks for Product ID but you don't have one yet

**Script Output:**
```
Enter your Gumroad Product ID (from product URL):
```

**What It Means:**
You need to create the Gumroad product FIRST before running this part of the script.

**Solutions:**

**If you haven't created product yet:**
1. Press `Ctrl+C` to exit script
2. Create product first:
   - Go to https://gumroad.com/dashboard
   - Click "New Product"
   - Fill in: Name, Description, Upload ZIP
   - Submit
3. Copy the product ID from the URL (format: `https://gumroad.com/products/PRODUCT_ID`)
4. Re-run script
5. Enter Product ID when prompted

**If you created product but forgot the ID:**
1. Visit https://gumroad.com/dashboard
2. Find your product
3. Click on it
4. Copy the ID from the URL

---

### Issue 6: ZIP upload to Gumroad fails

**Error During Manual Upload:**
```
File size too large / Upload failed
```

**Solutions:**

**Check ZIP size:**
```bash
ls -lh /tmp/AiCan-Storybook-Capture-v1.0.0.zip
```

**Typical ZIP size:** 500KB - 2MB (should be fine for Gumroad)

**If file is too large (>10MB):**
1. Check if you accidentally included node_modules:
   ```bash
   unzip -l /tmp/AiCan-Storybook-Capture-v1.0.0.zip | grep node_modules
   ```
2. If node_modules present, delete and recreate ZIP:
   ```bash
   cd /Users/nguythe/DevAge/chrome-extension
   rm /tmp/AiCan-Storybook-Capture-v1.0.0.zip
   zip -r /tmp/AiCan-Storybook-Capture-v1.0.0.zip \
     manifest.json popup.html popup.js content_script.js service_worker.js icons/ src/
   ```

**If upload still fails:**
- Try different browser (Chrome, Firefox, Safari)
- Try with different WiFi/network
- Contact Gumroad support

---

### Issue 7: Webhook configuration fails

**Script Output:**
```
⚠️ WARN: Webhook endpoint not responding
```

**What It Means:**
The YouTube MVP webhook endpoint might not be available or there's a network issue.

**Solutions:**

**Test if endpoint is available:**
```bash
curl https://ai-can-read.vercel.app/api/gumroad-webhook
```

**Expected response:**
```json
{"status":"ready","service":"gumroad-webhook","timestamp":"2025-10-30T..."}
```

**If not responding:**
- Check if YouTube MVP is deployed: `curl https://ai-can-read.vercel.app/`
- If that works but webhook doesn't, contact dev team
- Webhook can be added manually later (not blocking)

**To manually configure webhook:**
1. Visit https://gumroad.com/settings/webhooks
2. Click "Add Webhook"
3. URL: `https://ai-can-read.vercel.app/api/gumroad-webhook`
4. Events: Select `sale.completed`
5. Save

---

### Issue 8: Gumroad account access denied

**Error:**
```
401 Unauthorized / Forbidden
```

**Solutions:**

**Check if you're logged into Gumroad:**
1. Visit https://gumroad.com/dashboard
2. If redirected to login, you're not authenticated
3. Log in to Gumroad account
4. Re-run script

**Check API token validity:**
1. Visit https://gumroad.com/settings/api
2. Verify token is correct
3. If token changed, update environment variable:
   ```bash
   export GUMROAD_ACCESS_TOKEN='new_token_here'
   ```

---

### Issue 9: Extension ZIP doesn't extract properly

**User Reports:**
```
"ZIP file is corrupted / won't extract"
```

**Solutions:**

**Test ZIP integrity:**
```bash
unzip -t /tmp/AiCan-Storybook-Capture-v1.0.0.zip
```

Should output: `All files tested OK`

**If test fails:**
1. Delete corrupted ZIP:
   ```bash
   rm /tmp/AiCan-Storybook-Capture-v1.0.0.zip
   ```
2. Re-create ZIP:
   ```bash
   cd /Users/nguythe/DevAge/chrome-extension
   zip -r /tmp/AiCan-Storybook-Capture-v1.0.0.zip \
     manifest.json popup.html popup.js content_script.js service_worker.js icons/ src/
   ```
3. Test again:
   ```bash
   unzip -t /tmp/AiCan-Storybook-Capture-v1.0.0.zip
   ```

---

### Issue 10: Script exits with "User aborted"

**What It Means:**
You pressed `Ctrl+C` or said "no" to a prompt.

**Solutions:**

**To resume:**
1. The script is safe to re-run - it checks what's already done
2. Just run again:
   ```bash
   bash /Users/nguythe/DevAge/EXTENSION_DEPLOYMENT_EXECUTABLE.sh
   ```
3. It will pick up where you left off

---

## General Troubleshooting

### Debug Mode: Run Script with Output

```bash
bash -x /Users/nguythe/DevAge/EXTENSION_DEPLOYMENT_EXECUTABLE.sh
```

The `-x` flag shows every command being executed, helpful for debugging.

### Check Logs

**After running script, check these files:**

```bash
# Check if ZIP was created
ls -lh /tmp/AiCan-Storybook-Capture-v1.0.0.zip

# Check your Gumroad account
curl -H "Authorization: Bearer $GUMROAD_ACCESS_TOKEN" \
  https://api.gumroad.com/v2/products
```

### Clear Everything and Start Over

If you want to start completely fresh:

```bash
# Remove old ZIP
rm /tmp/AiCan-Storybook-Capture-v1.0.0.zip

# Unset environment variable
unset GUMROAD_ACCESS_TOKEN

# Re-run from scratch
bash /Users/nguythe/DevAge/EXTENSION_DEPLOYMENT_EXECUTABLE.sh
```

---

## Still Not Working?

### Collect Debug Information

Before contacting support, gather this info:

```bash
# 1. Extension files present
ls -la /Users/nguythe/DevAge/chrome-extension/ | grep -E "manifest|popup|service_worker"

# 2. Script location
ls -la /Users/nguythe/DevAge/EXTENSION_DEPLOYMENT_EXECUTABLE.sh

# 3. ZIP file (if created)
ls -lh /tmp/AiCan-Storybook-Capture-v1.0.0.zip

# 4. Gumroad API accessible
curl -s https://api.gumroad.com/v2/products -H "Authorization: Bearer $GUMROAD_ACCESS_TOKEN" | head -1

# 5. YouTube MVP endpoint
curl -s https://ai-can-read.vercel.app/api/gumroad-webhook | head -1
```

Provide output of above commands to support.

---

## Contact Information

**Support Email:** support@aican.app
**Discord:** (if applicable)
**GitHub Issues:** (if applicable)

Include:
1. Error message from script
2. Output of debug commands above
3. What step you were on when it failed

---

## FAQ

**Q: Can I run the script multiple times?**
A: Yes! It's safe to run multiple times. It checks what's done and skips completed steps.

**Q: What if I want to change the price after uploading to Gumroad?**
A: You can edit the product directly on Gumroad dashboard. Changes take effect immediately.

**Q: What if the extension ZIP is already downloaded?**
A: Previous ZIP is deleted and a fresh one is created each time you run the script.

**Q: Do I need to do anything else after the script finishes?**
A: No! Gumroad product is live. Customers can buy immediately. Webhook is configured.

**Q: How long does Gumroad take to process a sale?**
A: Usually instant. Customer gets download link immediately.

**Q: Can I delete and re-upload the extension?**
A: Yes. Just create a new version on Gumroad dashboard. Customers will have access to both versions.

---

**Last Updated:** 2025-10-30
**Script Version:** 1.0.0
**Status:** Production Ready
