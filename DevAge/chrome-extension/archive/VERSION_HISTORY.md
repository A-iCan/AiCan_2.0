# AiCan Rec Extension - Version History

## 📦 Current Production Version
- **v1.1.8** (Oct 24, 2025) - `aican-rec-extension-v1.1.8-CORRECT.zip`
  - Applied CG's coordination changes
  - Version bump: 1.1.6 → 1.1.8
  - Privacy URL: `/api/privacy` → `/privacy`
  - Fixed popup path: `src/popup/popup.html` → `popup.html`
  - Ready for GWS resubmission
  - Correlation ID: `cg-coord-cws-privacy-001`

---

## 🗄️ Archived Versions

### v1.1.6 (Oct 24, 2025)
- **Files:** Various intermediate builds
- **Status:** Rejected by GWS (Privacy Policy Link Issue)
- **Rejection ID:** Purple Nickel
- **Issue:** `homepage_url` pointed to `/api/privacy` (404)
- **Archived:** All v1.1.6 ZIPs moved to `archive/versions/`

### v1.1.5 (Oct 24, 2025) - HOTFIX
- **File:** `storybook-recorder-v1.1.5-HOTFIX.zip`
- **Status:** Emergency fix for corrupted service worker
- **Changes:**
  - Restored correct `sw.js` (351 lines)
  - Fixed git corruption issue
  - Deployed to GWS but rejected (privacy policy)
- **Archived:** Moved to `archive/versions/`

### v1.1.4 (Oct 23, 2025)
- **Status:** First GWS submission
- **Issue:** Service worker contained git error output instead of code
- **Root Cause:** Shell alias issue during deployment
- **Archived:** Replaced by v1.1.5 hotfix

---

## 📋 Version Naming Convention
- **Production Ready:** `aican-rec-extension-v{X.Y.Z}-CORRECT.zip`
- **Hotfixes:** `aican-rec-extension-v{X.Y.Z}-HOTFIX.zip`
- **Test Builds:** `aican-rec-extension-v{X.Y.Z}-{DESCRIPTOR}.zip`

---

## 🔄 Archive Policy
- Keep last 3 production versions
- Archive all rejected/superseded builds
- Document rejection reasons for learning

---

## 📊 GWS Submission History

| Version | Date | Status | Rejection Reason | Resolution |
|---------|------|--------|------------------|------------|
| v1.1.8 | Oct 24, 2025 | Pending | - | Current submission |
| v1.1.6 | Oct 24, 2025 | Rejected | Privacy policy link 404 | Fixed URL to /privacy |
| v1.1.5 | Oct 24, 2025 | Rejected | Privacy policy link broken | Fixed endpoint |
| v1.1.4 | Oct 23, 2025 | Rejected | Corrupted service worker | Emergency hotfix |

---

## 🎯 Current Status
**Production Version:** v1.1.8  
**Location:** `/Users/nguythe/DevAge/aican-rec-extension-v1.1.8-CORRECT.zip`  
**GWS Status:** Ready for upload  
**Last Updated:** Oct 24, 2025 18:05 PST

---

## 🔧 Recovery Instructions
To restore a previous version:
```bash
cd /Users/nguythe/DevAge/chrome-extension/archive/versions
unzip -l <version-file>.zip  # List contents
unzip <version-file>.zip -d ~/restore-temp  # Extract to temp dir
```

---

**Maintained by:** CU (Cursor IDE AI)  
**Coordination:** Per AiCan Unified SOP v13.0  
**Git Repository:** `teano-uTTu-9788/AiCan_2.0`
