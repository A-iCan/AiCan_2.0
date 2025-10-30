# AiCan Storybook Capture Extension - Gumroad Deployment Guide

**Version:** 1.0.0 (Ready for Production)
**Status:** ✅ Code Complete - Ready for Gumroad Publishing
**Created:** 2025-10-30

---

## Extension Details

| Aspect | Value |
|--------|-------|
| **Name** | AiCan Storybook Capture |
| **Version** | 1.0.0 |
| **Type** | Chrome/Chromium Extension (MV3) |
| **Target Sites** | Gemini (https://gemini.google.com) |
| **Key Features** | Automatic storybook extraction, screen recording, interactive playback |
| **Permissions** | Minimal required (storage, activeTab, scripting) |
| **Location** | `/Users/nguythe/DevAge/chrome-extension/` |

---

## Pre-Deployment Verification Checklist

### Code Quality
- ✅ Manifest.json: Valid MV3 format, all required fields present
- ✅ Service Worker: Properly configured (`src/background/sw.js`)
- ✅ Content Scripts: Configured for all URLs with proper run_at timing
- ✅ Icons: Present (`icons/icon-128.png`)
- ✅ Popup UI: Complete (`popup.html`, `popup.js`)
- ✅ Privacy: Justified in `PRIVACY_JUSTIFICATION.md`

### Functional Testing (From Prior Session)
- ✅ **Extraction Test Passed**: Successfully extracted Gemini story to `/Users/nguythe/aican-backend/extractions/extraction_1761712798452/storybook.html`
- ✅ **Backend Integration**: Extension properly communicates with backend at `http://localhost:4820/api/extract`
- ✅ **Storybook Generation**: Output format validated and functional

---

## Deployment Steps

### Step 1: Prepare Extension Files

#### Option A: Direct Packaging (Simple)
```bash
cd /Users/nguythe/DevAge/chrome-extension

# Create a clean zip for upload
zip -r AiCan-Storybook-Capture-v1.0.0.zip \
  manifest.json \
  popup.html \
  popup.js \
  content_script.js \
  service_worker.js \
  icons/ \
  src/

# File location: /Users/nguythe/DevAge/chrome-extension/AiCan-Storybook-Capture-v1.0.0.zip
```

#### Option B: Chrome Web Store Submission (Recommended for Long-term)
If planning to submit to Chrome Web Store:
1. Ensure all privacy policies are in place
2. Remove debug logging
3. Obtain developer account (Google Play account with $5 registration fee)
4. Submit through Chrome Web Store Developer Dashboard

### Step 2: Create Gumroad Product

1. **Log in to Gumroad**: https://gumroad.com/dashboard
2. **Create New Product**:
   - **Product Name**: "AiCan Storybook Capture Extension"
   - **Product Description**:
     ```
     Automatically capture Gemini stories with one click.

     - 🎬 Automatic screen recording and playback
     - 📖 Generates interactive storybooks with timing
     - 🚀 Seamless backend integration for AI-powered enhancements
     - 🔒 Privacy-first design - no data collection beyond your stories

     Perfect for content creators, educators, and AI enthusiasts.
     ```
   - **Price**: $2.99 (or your preferred price)
   - **Product Type**: Software/Digital Product
   - **License Type**: Single-use license (per installation)

3. **Upload Files**:
   - Upload `AiCan-Storybook-Capture-v1.0.0.zip` as the main file
   - Add `INSTALLATION_GUIDE.md` as additional documentation

### Step 3: Configure Monetization

#### Gumroad API Setup
1. **Get Gumroad API Key**:
   - Gumroad Settings → API
   - Copy `access_token`

2. **Store Credentials**:
   ```bash
   # Add to environment variables (or Vercel for production)
   GUMROAD_ACCESS_TOKEN="your_token_here"
   GUMROAD_PRODUCT_ID="your_product_id_here"  # Available after product creation
   ```

#### Webhook Configuration (Optional but Recommended)
- Set up Gumroad webhooks to notify your backend of sales:
  - Webhook URL: `https://youtube-mvp-url/api/gumroad-webhook`
  - Events: `sale.completed`

### Step 4: Update YouTube MVP Integration

Edit `/Users/nguythe/DevAge/projects/AiCan_Read/src/pages/api/gumroad-webhook.ts`:

```typescript
export default async function handler(req: NextApiRequest, res: NextApiResponse) {
  if (req.method !== 'POST') return res.status(405).json({ error: 'Method not allowed' });

  try {
    const { type, data } = req.body;

    if (type === 'sale.completed') {
      const { id, product_id, email, price } = data;

      // Log sale to database/analytics
      console.log(`✅ Extension Sale: ${email} - $${price}`);

      // Send license key (can be pre-generated or generated on-the-fly)
      // Gumroad will email the customer the license file

      res.status(200).json({ success: true, sale_id: id });
    }
  } catch (error) {
    console.error('Webhook error:', error);
    res.status(500).json({ error: String(error.message) });
  }
}
```

### Step 5: Installation Guide for Users

Create `INSTALLATION_GUIDE.md` for Gumroad distribution:

```markdown
# Installation Instructions

1. **Download** the extension zip file from this product
2. **Extract** the zip file to a folder on your computer
3. **Open Chrome**: Navigate to `chrome://extensions/`
4. **Enable Developer Mode**: Toggle in top-right corner
5. **Load Unpacked**: Click "Load unpacked" button
6. **Select** the extracted extension folder
7. **Done!** Extension is now installed

## Troubleshooting
- If you see "Extension ID" but it's disabled, click the toggle to enable
- For "Installation not allowed", check that your Chrome profile allows extensions
- For "File not found", ensure you extracted the zip completely

## Support
Contact: support@aican.com (or your contact method)
```

---

## Post-Launch Checklist

- [ ] Product published on Gumroad
- [ ] Gumroad API key stored in environment
- [ ] Webhook configured and tested
- [ ] Installation guide accessible to users
- [ ] Revenue tracking dashboard integrated
- [ ] Monitor sales metrics in real-time
- [ ] Plan Version 2 features based on user feedback

---

## Revenue Projections

| Scenario | Monthly Sales | Annual Revenue |
|----------|---------------|-----------------|
| Conservative (10 sales/mo) | $29.90 | $359 |
| Moderate (50 sales/mo) | $149.50 | $1,794 |
| Optimistic (200 sales/mo) | $598 | $7,176 |
| Aggressive (500 sales/mo) | $1,495 | $17,940 |

---

## Next Steps

1. **Immediate** (Today):
   - Package extension for Gumroad
   - Create Gumroad product listing
   - Configure webhook

2. **Short-term** (This week):
   - Publish product
   - Set up revenue tracking
   - Market to initial users

3. **Medium-term** (Next month):
   - Collect user feedback
   - Plan Version 2 features
   - Consider Chrome Web Store submission

---

**Status**: ✅ Ready for Gumroad Deployment
**Estimated Time to Revenue**: 30 minutes from now
**Owner**: CC2 (ready to execute)
