# DevTool Extractor v1.0

**Purpose:** Extract data FROM Gemini Storybook pages using Chrome DevTools Protocol (CDP)

---

## Quick Start

### Install Dependencies
```bash
cd /Users/nguythe/DevAge/devtool-extractor
npm install
```

### Extract Data from Gemini Storybook
```bash
node extractor.mjs https://gemini.google.com/gem/storybook/YOUR_STORYBOOK_ID
```

### With Output Directory
```bash
node extractor.mjs https://gemini.google.com/gem/storybook/YOUR_ID ./output
```

---

## What It Does

1. **Launches Chrome** with remote debugging enabled
2. **Connects via CDP** (Chrome DevTools Protocol)
3. **Navigates to Storybook** URL
4. **Extracts Data:**
   - Story index and metadata
   - Console logs (errors, warnings)
   - Network requests
   - Performance metrics
   - DOM snapshot
   - Individual story data
5. **Saves JSON** with all extracted data

---

## Output Format

```json
{
  "url": "https://gemini.google.com/gem/storybook/abc123",
  "extraction_start": "2025-10-25T18:30:00Z",
  "extraction_end": "2025-10-25T18:30:15Z",
  "duration_ms": 15000,
  "success": true,
  "metadata": {
    "source": "storyStore.raw",
    "title": "My Storybook",
    "stories": [
      {"id": "button--primary", "title": "Button/Primary"}
    ]
  },
  "stories": [
    {
      "id": "button--primary",
      "title": "Button/Primary",
      "url": "https://...",
      "data": {
        "title": "Button: Primary",
        "preview_src": "https://...",
        "preview_loaded": true,
        "preview_html": "<button>...</button>"
      }
    }
  ],
  "console_logs": [...],
  "network_requests": [...],
  "performance": {...},
  "errors": [],
  "dom_snapshot": {
    "html_length": 50000,
    "html_preview": "<!DOCTYPE html>...",
    "truncated": true
  }
}
```

---

## Use Cases

### 1. Ultra Audit Service ($1.5k-$2.5k)
Extract comprehensive data for client audits:
- Console errors and warnings
- Performance bottlenecks
- Network request analysis
- Story coverage gaps

### 2. Competitive Analysis
Harvest data from public Storybooks:
- Component patterns
- Design system structure
- Documentation quality

### 3. Automated Testing
Integrate with E2E pipelines:
- Validate all stories render
- Check for console errors
- Monitor performance regressions

---

## Options

```javascript
import { extractStorybookData } from './extractor.mjs';

const data = await extractStorybookData('https://...', {
  maxStories: 10,      // Limit number of stories to extract
  timeout: 30000,      // Max time per extraction (ms)
  headless: true       // Run Chrome headless
});
```

---

## Requirements

- **Node.js** ≥18.0.0
- **Chrome** or **Chromium** installed
- **Dependencies:**
  - `chrome-remote-interface` ^0.33.0
  - `chrome-launcher` ^1.1.0

---

## Troubleshooting

### "Chrome not found"
```bash
# macOS
brew install --cask google-chrome

# Verify
which google-chrome-stable
```

### "Connection refused"
Chrome might already be using port 9222. Kill existing instances:
```bash
pkill -f "chrome.*remote-debugging-port"
```

### Extraction times out
Increase timeout:
```bash
node extractor.mjs https://... --timeout 60000
```

---

## Integration Examples

### With MV3 Extension
```javascript
// Auto-configure extension based on extracted data
const data = await extractStorybookData(url);

chrome.runtime.sendMessage({
  type: 'CONFIGURE_CAPTURE',
  storyIds: data.stories.map(s => s.id),
  targetUrls: data.stories.map(s => s.url)
});
```

### Generate Audit Report
```javascript
import { extractStorybookData } from './extractor.mjs';

const data = await extractStorybookData(url);

const auditReport = {
  client: 'ACME Corp',
  date: new Date().toISOString(),
  summary: {
    total_stories: data.stories.length,
    errors: data.errors.length,
    warnings: data.console_logs.filter(l => l.level === 'warning').length
  },
  issues: data.errors.map(e => ({
    severity: 'high',
    message: e.message,
    recommendation: 'Fix runtime errors'
  }))
};

// Export as PDF, send to client for $2k
```

---

## Files

- `extractor.mjs` - Main extraction script (CDP-based)
- `indexer.mjs` - Legacy indexer (static file parsing)
- `package.json` - Dependencies
- `README_EXTRACTOR.md` - This file
- `DEVTOOL_EXTRACTOR_CORRECTED_SPEC.md` - Full specification

---

## Next Steps

1. ✅ **Test with Real Storybook** - Get a Gemini Storybook URL and run extraction
2. **Add Screenshot Capture** - Use `Page.captureScreenshot()` for visual diffs
3. **Build Audit Report Generator** - Format extracted data for Ultra Audit service
4. **Integrate with Extension** - Auto-discover stories for batch capture

---

**Correlation:** `cg-devtool-extractor-research-2025-10-25T17:45:00Z` (corrected per user clarification)

