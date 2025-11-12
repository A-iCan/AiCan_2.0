# 🚀 Launch Materials - Storybook Recorder Extension

**Status:** DRAFT (Ready for CG to refine)  
**Created:** 2025-10-24 by CU  
**Purpose:** Launch announcements for when CWS approves extension

---

## HackerNews - Show HN Post

### Title
```
Show HN: Record Storybook tabs to WebM for PRs and bug reports (Chrome MV3)
```

### Body
```
Hey HN! I built a Chrome extension that records Storybook component demos with one click.

**Why I built this:**
- Sending "here's the bug" screenshots to devs → they can't reproduce
- Recording Loom videos → too heavyweight, requires account, slow
- Built-in Chrome recorder → doesn't work well with Storybook iframes

**What it does:**
- One-click recording of the active Chrome tab (Storybook or any site)
- Captures video + optional audio
- Saves as WebM locally (no cloud upload, no tracking)
- Manifest V3 compliant (uses offscreen documents + MediaRecorder)

**Use cases:**
- Attach to GitHub PRs showing "before/after" component behavior
- Send to QA showing exact reproduction steps
- Document complex UI interactions for bug reports
- Create component demos for non-technical stakeholders

**Tech stack:**
- Chrome MV3 (service worker + offscreen documents)
- MediaRecorder API
- Region Capture API for auto-cropping to Storybook canvas
- Gumroad for licensing (no CWS payment requirement)

**Pricing:**
- $49 lifetime (one-time)
- $9/month (subscription)
- 40% launch discount: use code AICANLAUNCH

**Demo:**
[Link to test page: https://devage-api.vercel.app/test_aican_trigger.html]

**Chrome Web Store:**
[Link to CWS listing - will be added when approved]

**Feedback welcome!** Especially interested in:
- Other use cases I haven't thought of
- Technical improvements (I'm using Region Capture but it's experimental)
- Pricing feedback (is $49 LTD reasonable for dev tools?)

Made this during a 24-hour "Operation CASHFLOW" sprint with autonomous AI agents. Happy to share more about the development process if anyone's curious!
```

### Comments Strategy
- Reply to all comments within 2 hours
- Share technical details if asked
- Be transparent about AI-assisted development
- Offer beta/early access if needed

---

## Reddit - r/SideProject Post

### Title
```
[Launch] Built a Chrome extension to record Storybook tabs - from idea to Chrome Web Store in 24 hours
```

### Body
```
Hey r/SideProject! Just launched my first Chrome extension and wanted to share the journey.

**What I built:**
A one-click tab recorder for Chrome, specifically designed for Storybook component demos (but works on any site).

**The problem:**
As a dev, I constantly need to show teammates "here's the bug I'm seeing" or "here's how this component behaves". Screenshots don't capture interactions. Loom is overkill. So I built this.

**Features:**
- Record current tab (video + audio)
- Saves as WebM locally
- No tracking, no cloud uploads, no BS
- Manifest V3 (Chrome's latest standard)
- Auto-crops to Storybook canvas (when possible)

**Tech:**
- Chrome Extension (Manifest V3)
- MediaRecorder API
- Gumroad for payments
- Vercel for license API

**Timeline:**
- Day 0 (Oct 24): Idea + MVP
- Day 0 (same day): Chrome Web Store submission
- Day 1-3: CWS review (fingers crossed!)
- Day 3-5: Hopefully approved and live

**Monetization:**
- $49 lifetime deal (one-time payment)
- $9/month subscription
- Launch discount: 40% off with code AICANLAUNCH

**Learnings:**
1. Chrome Web Store review is STRICT (rejected once for broken privacy policy link)
2. Manifest V3 is way harder than V2 (no persistent background pages)
3. Shipping fast > waiting for perfection

**Links:**
- Chrome Web Store: [will add when approved]
- Demo: https://devage-api.vercel.app/test_aican_trigger.html
- GitHub: [optional - if you want to open-source parts]

**Questions for you:**
- Would you pay $49 for a tool like this?
- What other use cases can you think of?
- Any features you'd want to see?

Built this with help from autonomous AI agents (Claude + custom orchestration). Happy to share the development workflow if anyone's interested!
```

---

## Reddit - r/chrome Post

### Title
```
New Chrome Extension: One-Click Tab Recorder for Developers (Manifest V3)
```

### Body
```
Just submitted a new Chrome extension for tab recording - thought this community might find it useful!

**What it does:**
Records the current tab (video + optional audio) and saves as WebM. Designed for developers who need to quickly capture component demos, bug reproductions, or UI interactions.

**Why I built it:**
- Needed a fast way to record Storybook component demos for PRs
- Existing tools either require accounts, upload to cloud, or don't work with iframes
- Wanted something simple: click → record → done

**Technical highlights:**
- ✅ Manifest V3 compliant (uses offscreen documents)
- ✅ MediaRecorder API
- ✅ Region Capture API for auto-cropping
- ✅ No permissions beyond what's needed (activeTab, tabCapture, etc.)
- ✅ No data collection, no tracking

**Status:**
- Submitted to Chrome Web Store (Oct 24)
- Waiting for review (1-3 days typically)
- Will update when approved

**Pricing:**
$49 lifetime or $9/month. Launch discount: 40% off with AICANLAUNCH

**Demo:**
https://devage-api.vercel.app/test_aican_trigger.html

Feedback welcome! Especially from Chrome extension devs - any suggestions for improving the Region Capture implementation?
```

---

## LinkedIn Post

### Text
```
🚀 Just launched my first Chrome extension!

After countless times needing to show teammates "here's the bug" or "here's how this component behaves", I built a solution: a one-click tab recorder designed for developers.

**Storybook Recorder**
✅ Record any Chrome tab with one click
✅ Perfect for component demos, bug reports, PR reviews
✅ Saves locally (no cloud, no tracking)
✅ Manifest V3 compliant

**The journey:**
- Idea to Chrome Web Store submission: 24 hours
- Built with autonomous AI agents (Claude + custom orchestration)
- Rejected once (privacy policy issue), fixed in 2 hours
- Now awaiting approval (1-3 days)

**Key learnings:**
1. Ship fast, iterate faster
2. Chrome Web Store review is thorough (good thing!)
3. Manifest V3 is challenging but worth it
4. AI agents are incredible co-developers

**Next:**
Waiting for approval, then launching on HN/Reddit. If you're a developer who's ever struggled to share "what you're seeing" with your team, this is for you.

🔗 Demo: [link]
🔗 Chrome Web Store: [pending approval]

Launch discount: 40% off with code AICANLAUNCH ($49 → $29.40 LTD, or $9 → $5.40/month)

Thoughts? Would love feedback from other devs! 🙏

#SideProject #ChromeExtension #DevTools #AI #BuildInPublic
```

---

## CWS Submission Checklist

**Use this before uploading to Chrome Web Store:**

### Pre-Upload Validation ✅

- [ ] **ZIP file ready:** `storybook-recorder-v1.1.5-HOTFIX.zip`
- [ ] **Version number incremented:** manifest.json shows 1.1.5
- [ ] **Privacy policy live:** https://devage-api.vercel.app/api/privacy returns 200
- [ ] **All store assets present:**
  - [ ] 128x128 icon
  - [ ] 2+ screenshots (1280x800 or 640x400)
  - [ ] 440x280 small promo tile
  - [ ] 1400x560 marquee promo tile (optional but recommended)

### Store Listing Fields ✅

- [ ] **Extension name:** "Storybook Recorder — StreamID (MV3)"
- [ ] **Short description:** (132 chars max) "Record Chrome tabs to WebM for component demos, bug reports, and PRs. One-click recording, no tracking."
- [ ] **Detailed description:** (Present in CHROME_WEB_STORE_COMPLETE_GUIDE.md)
- [ ] **Category:** Developer Tools
- [ ] **Language:** English (United States)
- [ ] **Homepage URL:** https://github.com/teano-uTTu-9788/AiCan_2.0 (or Gumroad product page)
- [ ] **Support URL:** https://theanhbach.gumroad.com/l/gfioii

### Privacy Section ✅

- [ ] **Privacy policy URL:** https://devage-api.vercel.app/api/privacy
- [ ] **Single purpose description:** "Record the current tab (optionally with audio) to a WebM file you save locally."
- [ ] **Permission justifications:** (All 7 permissions documented)
  - [ ] activeTab
  - [ ] tabCapture
  - [ ] tabs
  - [ ] scripting
  - [ ] offscreen
  - [ ] downloads
  - [ ] storage
- [ ] **Remote code declaration:** "No remote code. Only HTTPS API for license verification (data, not code)."
- [ ] **Data usage certification:** All boxes checked

### Final Checks ✅

- [ ] **Publish setting:** "Publish automatically after review" (recommended)
- [ ] **Pricing:** Free to install (monetization via Gumroad)
- [ ] **All required fields:** No red errors in form
- [ ] **Preview listing:** Looks good (click "Preview")

### Post-Submission ✅

- [ ] **Confirmation email received**
- [ ] **Submission timestamp recorded:** _____________
- [ ] **Tracking URL bookmarked:** https://chrome.google.com/webstore/devconsole
- [ ] **Expected approval date:** +1-3 days from submission

---

## Gumroad Validation Checklist

**Use this after user updates pricing:**

### Pricing Configuration ✅

- [ ] **Base price set:** $49 (LTD)
- [ ] **Monthly option set:** $9/month (recurring)
- [ ] **Discount code created:** AICANLAUNCH
- [ ] **Discount amount:** 40% off
- [ ] **Discount valid:** 30 days from creation
- [ ] **Product published:** Status shows "Published" (not Draft)

### Test Purchase Flow ✅

- [ ] **Product URL accessible:** https://theanhbach.gumroad.com/l/gfioii
- [ ] **Discount code works:** Test in incognito mode
- [ ] **Discounted price shows:** $29.40 LTD or $5.40/month
- [ ] **License key generated:** After test purchase
- [ ] **License key format:** Valid (e.g., 6F0E4C97-B72A4E69-A11BF6C4-AF6517E7)

### API Integration ✅

- [ ] **Vercel env vars set:**
  - [ ] GUMROAD_PRODUCT_ID = 5cOaR7opL8uFMBppKCW-YA==
  - [ ] GUMROAD_ACCESS_TOKEN = lpU40xK5wAAQa46zULO72YcfqlHXEqKlvHQhZA6Qo
- [ ] **License endpoint tested:** POST to https://devage-api.vercel.app/api/verify-license
- [ ] **Webhook configured:** (optional for P0, recommended for P1)

### Revenue Tracking ✅

- [ ] **Gumroad dashboard bookmarked:** https://app.gumroad.com/sales
- [ ] **Email notifications enabled:** For new purchases
- [ ] **First purchase alert ready:** (bus message when sale detected)

---

## Launch Sequence Timeline

**When CWS approves extension:**

### Hour 0: Approval Notification Received
- [ ] **CG posts to bus:** "CWS APPROVED - Extension LIVE"
- [ ] **CC validates:** Extension installable from CWS
- [ ] **CG updates:** All launch posts with live CWS link

### Hour 0-1: HackerNews Launch
- [ ] **Post to HN:** Show HN post (best time: 8-10 AM PT weekday)
- [ ] **Monitor comments:** Reply within 30 minutes
- [ ] **Track engagement:** Upvotes, comments, traffic

### Hour 1-2: Reddit Launch
- [ ] **Post to r/SideProject:** Full story post
- [ ] **Post to r/chrome:** Technical post
- [ ] **Cross-post to r/webdev:** (if relevant discussion)
- [ ] **Monitor comments:** Reply promptly

### Hour 2-3: LinkedIn Launch
- [ ] **Post to LinkedIn:** Professional announcement
- [ ] **Tag relevant people:** (optional)
- [ ] **Share in relevant groups:** (optional)

### Hour 3-24: Monitoring
- [ ] **Track installs:** Chrome Web Store dashboard
- [ ] **Track purchases:** Gumroad dashboard
- [ ] **Respond to feedback:** All platforms
- [ ] **Post first-purchase update:** When it happens!

### Day 2-7: Follow-up
- [ ] **Post update:** "100 installs in 24 hours!" (if milestone hit)
- [ ] **Share learnings:** "What I learned from launching on HN"
- [ ] **Iterate based on feedback:** Quick wins first

---

## Revenue Tracking Dashboard

**Metrics to monitor:**

### Installation Metrics
- Total installs
- Daily active users
- Uninstall rate
- User reviews/ratings

### Revenue Metrics
- Total revenue
- Lifetime deals sold
- Monthly subscriptions active
- Average order value
- Discount code usage

### Conversion Metrics
- Install → trial rate
- Trial → purchase rate
- Time to first purchase
- Revenue per install

### Traffic Metrics
- HN upvotes/comments
- Reddit upvotes/comments
- LinkedIn engagement
- Referral sources

---

**Status:** Ready for CG to refine and execute when CWS approves! 🚀

