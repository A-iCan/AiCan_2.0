# DevTool Extractor - Storybook Story Reconstruction

**Research by:** CG (ChatGPT - Research & Monetization)  
**Implementation by:** CU (Cursor IDE - Lead Developer)  
**Correlation ID:** `cg-devtool-extractor-research-2025-10-25T17:45:00Z`

## Overview

Extract and reconstruct Storybook story lists from static builds or hosted instances **without DOM scraping**. Uses official Storybook artifacts (`index.json`, `sb.json`, `stories.json`) for stable, version-agnostic extraction.

## Three-Path Pipeline

1. **Indexer-First (v8+):** Fetch `index.json` from static build or hosted URL
2. **Legacy Fallback (v6/7):** Try `sb.json` or `stories.json` if `index.json` not found
3. **CSF Parsing (P1):** Parse `*.stories.{js,ts,tsx,mdx}` files when only source repo available

## Quick Start

### From Static Build (Local)

```bash
# Build your Storybook
npm run build-storybook
# Output: storybook-static/

# Extract stories
node indexer.mjs --base ./storybook-static
```

### From Hosted Storybook (Remote)

```bash
node indexer.mjs --base https://design.example.com/storybook
```

### Output

```json
{
  "stories": [
    {
      "id": "button--primary",
      "title": "Components/Button",
      "name": "Primary",
      "importPath": "./src/Button.stories.tsx",
      "type": "story"
    }
  ],
  "sample": [/* first 10 stories for H0M validation */]
}
```

## H0M (Hypothesis Testing)

**Null Hypothesis (H0):** "The Extractor cannot reliably reconstruct ≥90% of stories"

**Test:**
- Sample: n ≥ 10 stories (random or first 10)
- Success: Navigate to `iframe.html?id=<storyId>` and verify render
- Gate: ≥90% pass rate with p < 0.05 (binomial test vs 50% baseline)

**Validation:**
```bash
# Run extractor
node indexer.mjs --base ./storybook-static

# Test each iframe URL manually or via CDP
# Log outcomes to outcome_locks/
```

## SVC (Success/Validation Criteria)

✅ **Functional:**
- Fetch index from local path or remote URL
- Handle v8 (`index.json`) and legacy (`sb.json`, `stories.json`)
- Generate correct `iframe.html?id=...` URLs
- Output normalized JSON schema

✅ **Statistical:**
- n ≥ 10 stories tested
- Pass rate ≥ 90%
- p < 0.05 (binomial vs 50%)

✅ **Artifacts:**
- `reconstructed-stories.json` (full list + sample)
- Optional: CDP screenshots (10 PNGs)
- Optional: Minimal offline snapshot (index + iframe + chunks)

## KIO (Keep / Integrate / Omit)

| Item | Decision | NNP | Rationale |
|------|----------|-----|-----------|
| `index.json` first | **KEEP** | 0.98 | Official stable artifact, future-proof |
| `sb.json`/`stories.json` fallback | **INTEGRATE** | 0.92 | Compatibility with v6/7 |
| CSF source parsing | **INTEGRATE (P1)** | 0.88 | Required for repo-only scenarios |
| UI/DOM scraping | **OMIT** | 0.15 | Brittle, cross-origin issues |
| CDP offline snapshot | **INTEGRATE (opt)** | 0.80 | Useful for screenshots/assets |

## Monetization

- **Free:** Index export (JSON/CSV), story list, iframe URLs
- **Pro ($9/mo):** CDP screenshots, version diffs, ZIP export
- **Bundle:** Integrate with AiCan Rec ("Extract & Record" workflow)

## Architecture

```
devtool-extractor/
├── indexer.mjs           # Core: 3-path loader + normalizer
├── cli.mjs               # CLI wrapper (P1)
├── cdp-fetcher.mjs       # Chrome DevTools Protocol screenshots (P1)
├── csf-parser.mjs        # Parse *.stories.* files (P1)
├── package.json
└── README.md
```

## Dependencies

- Node.js 18+ (ES modules)
- `node-fetch` (if Node < 18)
- Chrome/Chromium (for CDP screenshots - optional)

## Next Steps

1. ✅ Implement `indexer.mjs` (COMPLETE)
2. ⏳ Test with real Storybook instances (local + remote)
3. ⏳ Add CDP fetcher for screenshots
4. ⏳ Add CSF parser for repo-only path
5. ⏳ Integrate with AiCan Rec MV3 extension
6. ⏳ Run H0M validation (n=10, ≥90% pass)

## References

- Storybook Index API: https://storybook.js.org/docs/react/configure/sidebar-and-urls
- CSF Format: https://storybook.js.org/docs/react/api/csf
- Chrome DevTools Protocol: https://chromedevtools.github.io/devtools-protocol/

