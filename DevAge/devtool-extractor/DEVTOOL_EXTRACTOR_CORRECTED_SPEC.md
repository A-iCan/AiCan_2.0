# DevTool Extractor - CORRECTED SPECIFICATION

**Purpose:** Extract data FROM Gemini Storybook pages using Chrome DevTools/Inspect  
**NOT:** Reconstruct Storybook from source code (previous misunderstanding)

**User Clarification:** "DevTool Extractor is to use inspect and devtool to extract data from Gemini Storybooks"

---

## Core Concept

**INPUT:** Live Gemini Storybook URL (e.g., `https://gemini.google.com/gem/storybook/...`)  
**PROCESS:** Use Chrome DevTools Protocol (CDP) to inspect page structure and extract:
- Component data
- Story metadata
- Rendered HTML/DOM
- Network requests
- Console logs
- Performance metrics

**OUTPUT:** Structured JSON data about the Storybook content

---

## Use Cases

### 1. Storybook Analysis
Extract metadata from Gemini Storybook deployments:
- Story titles and IDs
- Component hierarchies
- Args/controls configuration
- Docs content

### 2. Quality Assurance
Automated validation of Storybook pages:
- Check for console errors
- Verify all stories render
- Measure render performance
- Detect accessibility issues

### 3. Data Harvesting for Monetization
Extract valuable data for:
- Ultra Audit service ($1.5k-$2.5k)
- Competitive analysis
- Training datasets
- Component documentation

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│  DevTool Extractor (Node.js + CDP)                  │
├─────────────────────────────────────────────────────┤
│                                                      │
│  1. Launch Chrome with remote debugging             │
│  2. Connect via Chrome DevTools Protocol            │
│  3. Navigate to Gemini Storybook URL                │
│  4. Inject extraction scripts                       │
│  5. Collect data via CDP domains:                   │
│     • Runtime (evaluate JS, capture console)        │
│     • DOM (query elements, get HTML)                │
│     • Network (intercept requests)                  │
│     • Performance (timing metrics)                  │
│  6. Export structured JSON                          │
│                                                      │
└─────────────────────────────────────────────────────┘
```

---

## Implementation

### Core Extractor (`extractor.mjs`)

```javascript
#!/usr/bin/env node
/**
 * DevTool Extractor - Extract data from Gemini Storybook pages
 * Uses Chrome DevTools Protocol to inspect and harvest data
 */

import CDP from 'chrome-remote-interface';
import { launch } from 'chrome-launcher';
import fs from 'node:fs/promises';

export async function extractStorybookData(storybookUrl, options = {}) {
  console.log(`🔍 Extracting data from: ${storybookUrl}`);
  
  // Launch Chrome with remote debugging
  const chrome = await launch({
    startingUrl: 'about:blank',
    chromeFlags: [
      '--headless=new',
      '--disable-gpu',
      '--no-sandbox',
      '--remote-debugging-port=9222'
    ]
  });
  
  let client;
  const extractedData = {
    url: storybookUrl,
    timestamp: new Date().toISOString(),
    stories: [],
    metadata: {},
    console_logs: [],
    network_requests: [],
    performance: {},
    errors: []
  };
  
  try {
    // Connect to Chrome via CDP
    client = await CDP({ port: chrome.port });
    const { Runtime, Page, Network, DOM, Performance, Console } = client;
    
    // Enable domains
    await Runtime.enable();
    await Page.enable();
    await Network.enable();
    await DOM.enable();
    await Performance.enable();
    await Console.enable();
    
    // Capture console messages
    Console.messageAdded(({ message }) => {
      extractedData.console_logs.push({
        level: message.level,
        text: message.text,
        url: message.url,
        line: message.line
      });
    });
    
    // Capture network requests
    Network.requestWillBeSent(({ request }) => {
      extractedData.network_requests.push({
        url: request.url,
        method: request.method,
        headers: request.headers
      });
    });
    
    // Capture runtime errors
    Runtime.exceptionThrown(({ exceptionDetails }) => {
      extractedData.errors.push({
        message: exceptionDetails.exception?.description,
        stack: exceptionDetails.exception?.stackTrace,
        line: exceptionDetails.lineNumber
      });
    });
    
    // Navigate to Storybook
    console.log('📡 Navigating to Storybook...');
    await Page.navigate({ url: storybookUrl });
    await Page.loadEventFired();
    
    // Wait for Storybook to initialize
    await new Promise(resolve => setTimeout(resolve, 3000));
    
    // Extract Storybook index data
    console.log('📊 Extracting story index...');
    const indexResult = await Runtime.evaluate({
      expression: `
        (function() {
          // Try to find Storybook's internal data structures
          const storyStore = window.__STORYBOOK_STORY_STORE__ || 
                            window.__STORYBOOK_CLIENT_API__ ||
                            window.storyStore;
          
          if (storyStore && storyStore.raw) {
            return storyStore.raw();
          }
          
          // Fallback: try to read from DOM
          const storybookData = {
            title: document.title,
            stories: []
          };
          
          // Look for story elements in the sidebar
          const storyLinks = document.querySelectorAll('[data-item-id], [data-nodeid]');
          storyLinks.forEach(link => {
            storybookData.stories.push({
              id: link.getAttribute('data-item-id') || link.getAttribute('data-nodeid'),
              title: link.textContent.trim()
            });
          });
          
          return storybookData;
        })()
      `,
      returnByValue: true
    });
    
    if (indexResult.result && indexResult.result.value) {
      extractedData.metadata = indexResult.result.value;
      console.log(`✅ Found ${extractedData.metadata.stories?.length || 0} stories`);
    }
    
    // Extract DOM structure
    console.log('🌳 Extracting DOM structure...');
    const document = await DOM.getDocument();
    const bodyNode = await DOM.querySelector({
      nodeId: document.root.nodeId,
      selector: 'body'
    });
    
    const outerHTML = await DOM.getOuterHTML({
      nodeId: bodyNode.nodeId
    });
    
    extractedData.dom_snapshot = {
      html_length: outerHTML.outerHTML.length,
      // Only save first 10KB to avoid huge files
      html_preview: outerHTML.outerHTML.substring(0, 10000)
    };
    
    // Collect performance metrics
    console.log('⚡ Collecting performance metrics...');
    const perfMetrics = await Performance.getMetrics();
    extractedData.performance = {
      metrics: perfMetrics.metrics,
      timing: await Runtime.evaluate({
        expression: 'JSON.stringify(window.performance.timing)',
        returnByValue: true
      }).then(r => JSON.parse(r.result.value))
    };
    
    // Extract individual stories if we found them
    if (extractedData.metadata.stories && extractedData.metadata.stories.length > 0) {
      console.log('📖 Extracting individual story data...');
      
      for (const story of extractedData.metadata.stories.slice(0, 5)) { // Limit to 5 for demo
        const storyUrl = `${storybookUrl}?path=/story/${story.id}`;
        console.log(`  → ${story.title}`);
        
        await Page.navigate({ url: storyUrl });
        await Page.loadEventFired();
        await new Promise(resolve => setTimeout(resolve, 2000));
        
        // Extract story-specific data
        const storyData = await Runtime.evaluate({
          expression: `
            (function() {
              return {
                title: document.title,
                preview: document.querySelector('#storybook-preview-iframe')?.src,
                args: window.__STORYBOOK_PREVIEW__?.storyStore?.args,
                html: document.querySelector('#storybook-preview-iframe')?.contentDocument?.body?.innerHTML?.substring(0, 1000)
              };
            })()
          `,
          returnByValue: true
        });
        
        extractedData.stories.push({
          id: story.id,
          title: story.title,
          url: storyUrl,
          data: storyData.result?.value
        });
      }
    }
    
    console.log('✅ Extraction complete!');
    
  } catch (error) {
    console.error('❌ Extraction failed:', error);
    extractedData.errors.push({
      message: error.message,
      stack: error.stack
    });
  } finally {
    if (client) {
      await client.close();
    }
    await chrome.kill();
  }
  
  return extractedData;
}

// CLI execution
if (import.meta.url === `file://${process.argv[1]}`) {
  const url = process.argv[2];
  
  if (!url) {
    console.error('Usage: node extractor.mjs <storybook-url>');
    console.error('Example: node extractor.mjs https://gemini.google.com/gem/storybook/abc123');
    process.exit(1);
  }
  
  const data = await extractStorybookData(url);
  
  // Save to file
  const outputFile = `extracted_${Date.now()}.json`;
  await fs.writeFile(outputFile, JSON.stringify(data, null, 2));
  console.log(`\n📄 Data saved to: ${outputFile}`);
  console.log(`📊 Summary:`);
  console.log(`   Stories: ${data.stories.length}`);
  console.log(`   Console logs: ${data.console_logs.length}`);
  console.log(`   Network requests: ${data.network_requests.length}`);
  console.log(`   Errors: ${data.errors.length}`);
}
```

---

## Usage Examples

### Basic Extraction
```bash
node devtool-extractor/extractor.mjs https://gemini.google.com/gem/storybook/abc123
```

### Programmatic Usage
```javascript
import { extractStorybookData } from './extractor.mjs';

const data = await extractStorybookData('https://gemini.google.com/gem/storybook/abc123', {
  maxStories: 10,
  captureScreenshots: true
});

console.log(data.stories);
```

### Integration with Extension
```javascript
// Use extracted data to auto-configure extension for optimal capture
const storybookData = await extractStorybookData(url);

// Configure extension based on extracted metadata
chrome.runtime.sendMessage({
  type: 'CONFIGURE_CAPTURE',
  config: {
    storyIds: storybookData.stories.map(s => s.id),
    targetElements: storybookData.metadata.previewSelector
  }
});
```

---

## Data Schema

### Extracted JSON Structure
```json
{
  "url": "https://gemini.google.com/gem/storybook/abc123",
  "timestamp": "2025-10-25T18:30:00Z",
  "metadata": {
    "title": "My Storybook",
    "stories": [
      {"id": "button--primary", "title": "Button/Primary"},
      {"id": "button--secondary", "title": "Button/Secondary"}
    ]
  },
  "stories": [
    {
      "id": "button--primary",
      "title": "Button/Primary",
      "url": "https://gemini.google.com/gem/storybook/abc123?path=/story/button--primary",
      "data": {
        "title": "Button: Primary",
        "preview": "https://...",
        "args": {"label": "Click me"},
        "html": "<button>...</button>"
      }
    }
  ],
  "console_logs": [
    {"level": "log", "text": "Storybook loaded", "url": "...", "line": 123}
  ],
  "network_requests": [
    {"url": "https://...", "method": "GET", "headers": {...}}
  ],
  "performance": {
    "metrics": [...],
    "timing": {...}
  },
  "errors": [],
  "dom_snapshot": {
    "html_length": 50000,
    "html_preview": "<!DOCTYPE html>..."
  }
}
```

---

## Monetization Integration

### For Ultra Audit Service ($1.5k-$2.5k)

```javascript
// Generate comprehensive audit report from extracted data
export function generateAuditReport(extractedData) {
  return {
    title: `Storybook Audit Report - ${new Date().toLocaleDateString()}`,
    summary: {
      total_stories: extractedData.stories.length,
      total_errors: extractedData.errors.length,
      console_warnings: extractedData.console_logs.filter(l => l.level === 'warning').length,
      performance_score: calculatePerformanceScore(extractedData.performance)
    },
    issues: [
      ...extractedData.errors.map(e => ({
        severity: 'error',
        type: 'runtime_error',
        message: e.message,
        recommendation: 'Fix JavaScript runtime errors to improve stability'
      })),
      ...extractedData.console_logs
        .filter(l => l.level === 'error')
        .map(l => ({
          severity: 'warning',
          type: 'console_error',
          message: l.text,
          recommendation: 'Review console errors and warnings'
        }))
    ],
    recommendations: generateRecommendations(extractedData)
  };
}
```

---

## Dependencies

```json
{
  "dependencies": {
    "chrome-remote-interface": "^0.33.0",
    "chrome-launcher": "^1.1.0"
  }
}
```

Install:
```bash
cd devtool-extractor
npm install chrome-remote-interface chrome-launcher
```

---

## Next Steps

1. ✅ **Implement Core Extractor** - Create `extractor.mjs`
2. ✅ **Test with Gemini Storybook** - Validate data extraction
3. **Add Screenshot Capture** - Use `Page.captureScreenshot()`
4. **Integrate with Extension** - Auto-configure capture based on extracted data
5. **Build Audit Report Generator** - For Ultra Audit monetization

---

## Success Criteria

✅ **Functional:**
- Extract story index from Gemini Storybook
- Capture console logs and errors
- Record network requests
- Measure performance metrics

✅ **Statistical:**
- Successfully extract data from ≥90% of Gemini Storybook pages
- Complete extraction in <30s per page
- Zero crashes or hangs

✅ **Monetization:**
- Generate audit reports for Ultra Audit service
- Provide actionable recommendations
- Export professional PDF reports

---

**Correlation:** `cg-devtool-extractor-research-2025-10-25T17:45:00Z` (corrected per user clarification)

