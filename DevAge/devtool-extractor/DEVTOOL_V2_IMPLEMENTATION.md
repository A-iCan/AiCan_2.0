# DevTool Extractor v2 - Implementation Plan

**Based on:** CG's R&D (correlation: `cg-devtool-extractor-research-2025-10-25T17:45:00Z`)  
**Implements:** KASD/RCA/KIO with NNP scoring + best practices  
**Status:** Ready for implementation

---

## Executive Summary

DevTool Extractor v2 transforms story discovery and capture from manual/brittle to deterministic/automated:

1. **Repo Scanner** - Discover `*.stories.{tsx,jsx,mdx}` + components
2. **Ephemeral Storybook** - Bootstrap minimal Storybook for discovered stories
3. **MCP-Driven Capture** - Chrome DevTools Protocol + MV3 extension
4. **Golden Signals** - Latency/Errors/Traffic/Saturation telemetry

---

## KASD Analysis (from CG)

### KNOW
- Need robust Storybook reconstruction from source
- MV3 extension must capture with minimal permissions
- Support cross-origin frames via Region Capture fallback

### ASSESS (RCA)
- ✅ **Version Drift Fixed** - Now normalized to 1.2.2
- ⚠️ **Observability Blackout** - monitoring_v2 reports zeros
- ✅ **Region Capture** - Already implemented in content/main.js
- ⚠️ **Auto-inject Friction** - Host permissions vs activeTab

### STRATEGIZE
Three-phase pipeline:
1. Scan repo → discover stories (CSF/MDX)
2. Bootstrap ephemeral Storybook (or use existing)
3. Capture via MCP + MV3 with telemetry

### DELEGATE
- **CU**: Repo scanner + ephemeral Storybook
- **CC**: MCP runners + monitoring_v2 fixes
- **CG**: Best practices + monetization

---

## KIO Decisions (NNP Scoring)

| Item | NNP | Decision | Rationale |
|------|-----|----------|-----------|
| Popup-first capture (activeTab) | 0.95 | **KEEP** | User gesture, minimal permissions, Chrome-blessed |
| Minimal host_permissions | 0.92 | **KEEP** | Only gemini.google.com/*, *.chromatic.com/* |
| Region Capture fallback | 0.90 | **INTEGRATE** | Already in main.js, tolerant to cross-origin |
| Storybook Composition | 0.88 | **INTEGRATE** | Aggregate multiple story sources |
| MCP-driven E2E | 0.86 | **INTEGRATE** | Deterministic, already have scripts |
| Broad host_permissions | 0.10 | **OMIT** | CWS friction, privacy concerns |

**Citations:**
- [Chrome Host Permissions (MV3)](https://developer.chrome.com/docs/extensions/mv3/declare_permissions/)
- [Storybook Composition](https://storybook.js.org/docs/react/sharing/composition)
- [SRE Golden Signals](https://sre.google/sre-book/monitoring-distributed-systems/)

---

## Implementation Phases

### Phase 1: Repo Scanner (Week 1)

**Goal:** Discover all stories from source files

**Files to Create:**
```
devtool-extractor/
├── scanner.mjs           # CSF/MDX parser
├── story-discovery.mjs   # File system walker
└── bootstrap.mjs         # Ephemeral Storybook generator
```

**scanner.mjs** - Parse CSF/MDX:
```javascript
import fs from 'node:fs/promises';
import path from 'node:path';
import { parse } from '@babel/parser';
import traverse from '@babel/traverse';

export async function scanStoryFile(filePath) {
  const source = await fs.readFile(filePath, 'utf8');
  const ast = parse(source, {
    sourceType: 'module',
    plugins: ['jsx', 'typescript']
  });
  
  let meta = null;
  const stories = [];
  
  traverse(ast, {
    ExportDefaultDeclaration(path) {
      // Extract meta: { title, component }
      meta = extractMeta(path.node.declaration);
    },
    ExportNamedDeclaration(path) {
      // Extract story exports
      const story = extractStory(path.node);
      if (story) stories.push(story);
    }
  });
  
  return { meta, stories, file: filePath };
}
```

**story-discovery.mjs** - Walk file system:
```javascript
import { glob } from 'glob';

export async function discoverStories(rootDir) {
  const patterns = [
    '**/*.stories.tsx',
    '**/*.stories.ts',
    '**/*.stories.jsx',
    '**/*.stories.js',
    '**/*.stories.mdx'
  ];
  
  const files = await glob(patterns, {
    cwd: rootDir,
    ignore: ['**/node_modules/**', '**/dist/**', '**/.storybook/**']
  });
  
  return files;
}
```

**bootstrap.mjs** - Generate ephemeral Storybook:
```javascript
export async function bootstrapStorybook(stories, outputDir) {
  // Create minimal .storybook/main.ts
  const mainConfig = `
export default {
  stories: ${JSON.stringify(stories.map(s => s.file))},
  framework: '@storybook/react-vite',
  addons: []
};
  `.trim();
  
  await fs.writeFile(
    path.join(outputDir, '.storybook/main.ts'),
    mainConfig
  );
  
  // Create preview.ts
  const previewConfig = `
export const parameters = {
  actions: { argTypesRegex: '^on[A-Z].*' },
  controls: { matchers: { color: /(background|color)$/i, date: /Date$/ } }
};
  `.trim();
  
  await fs.writeFile(
    path.join(outputDir, '.storybook/preview.ts'),
    previewConfig
  );
}
```

### Phase 2: MCP Integration (Week 2)

**Goal:** Deterministic capture with telemetry

**Enhance Existing:**
- `/Users/nguythe/DevAge/bin/debug_aican_read.mjs` → Generic story capturer
- Add Golden Signals collection

**capture-story.mjs**:
```javascript
import CDP from 'chrome-remote-interface';
import { launch } from 'chrome-launcher';

export async function captureStory(storyUrl, options = {}) {
  const start = Date.now();
  const chrome = await launch({
    startingUrl: storyUrl,
    chromeFlags: [
      '--load-extension=/Users/nguythe/DevAge/chrome-extension',
      '--disable-extensions-except=/Users/nguythe/DevAge/chrome-extension'
    ]
  });
  
  const protocol = await CDP({ port: chrome.port });
  const { Runtime, Page, Network } = protocol;
  
  await Runtime.enable();
  await Page.enable();
  await Network.enable();
  
  // Telemetry
  const telemetry = {
    url: storyUrl,
    start_ts: new Date().toISOString(),
    errors: [],
    network_failures: []
  };
  
  // Capture errors
  Runtime.exceptionThrown(({ exceptionDetails }) => {
    telemetry.errors.push({
      message: exceptionDetails.exception?.description,
      stack: exceptionDetails.exception?.stackTrace
    });
  });
  
  Network.loadingFailed(({ errorText }) => {
    telemetry.network_failures.push(errorText);
  });
  
  // Navigate and wait for stable
  await Page.navigate({ url: storyUrl });
  await Page.loadEventFired();
  await new Promise(resolve => setTimeout(resolve, 2000));
  
  // Trigger capture via extension
  await Runtime.evaluate({
    expression: `
      chrome.runtime.sendMessage({type: 'AICAN_START'});
    `
  });
  
  await new Promise(resolve => setTimeout(resolve, 5000));
  
  await Runtime.evaluate({
    expression: `
      chrome.runtime.sendMessage({type: 'AICAN_STOP'});
    `
  });
  
  telemetry.end_ts = new Date().toISOString();
  telemetry.latency_ms = Date.now() - start;
  telemetry.success = telemetry.errors.length === 0;
  
  await protocol.close();
  await chrome.kill();
  
  return telemetry;
}
```

### Phase 3: Golden Signals & H0M (Week 3)

**Goal:** ≥90% pass rate validation

**metrics.mjs**:
```javascript
export function calculateGoldenSignals(telemetryArray) {
  const latencies = telemetryArray.map(t => t.latency_ms);
  const errors = telemetryArray.filter(t => !t.success).length;
  
  return {
    // Latency (P95)
    latency_p95_ms: percentile(latencies, 0.95),
    
    // Errors (rate)
    error_rate_pct: (errors / telemetryArray.length) * 100,
    
    // Traffic (throughput)
    throughput_ops_hour: telemetryArray.length / 
      ((telemetryArray[telemetryArray.length-1].end_ts - 
        telemetryArray[0].start_ts) / 3600000),
    
    // Saturation (CPU - requires separate monitoring)
    saturation_cpu_pct: null // CC's monitoring_v2 to provide
  };
}

function percentile(arr, p) {
  const sorted = arr.sort((a, b) => a - b);
  const index = Math.ceil(sorted.length * p) - 1;
  return sorted[index];
}
```

**H0M Validation:**
```javascript
export async function runH0MValidation(stories) {
  console.log('🧪 H0M Validation: n=10, target ≥90% pass, p<0.05');
  
  const sample = stories.slice(0, 10);
  const results = [];
  
  for (const story of sample) {
    const telemetry = await captureStory(story.url);
    results.push(telemetry);
  }
  
  const signals = calculateGoldenSignals(results);
  const passRate = (1 - signals.error_rate_pct / 100) * 100;
  
  console.log(`✅ Pass Rate: ${passRate.toFixed(1)}%`);
  console.log(`✅ Latency P95: ${signals.latency_p95_ms}ms`);
  
  // Binomial test: p = 0.5 (H0), observed = passRate/100, n = 10
  const pValue = binomialTest(results.filter(r => r.success).length, 10, 0.5);
  
  if (passRate >= 90 && pValue < 0.05) {
    console.log(`✅ H0 REJECTED: System is reliable (p=${pValue.toFixed(4)})`);
    return { pass: true, signals, pValue };
  } else {
    console.log(`❌ H0 RETAINED: System not proven reliable`);
    return { pass: false, signals, pValue };
  }
}
```

---

## CG's Assessment Actions - Status

✅ **Action 1:** Attach `.cu_live_transcript_config.json` - DONE  
✅ **Action 2:** Normalize extension version - DONE (1.2.2)  
⏳ **Action 3:** CC enable monitoring_v2 - DELEGATED TO CC  
✅ **Action 4:** Keep host_permissions minimal - DONE (gemini + chromatic only)

---

## Next Steps (Priority Order)

1. **Immediate (P0):**
   - Implement repo scanner (scanner.mjs, story-discovery.mjs)
   - Test with user's actual codebase

2. **Short-term (P1):**
   - Implement ephemeral Storybook bootstrap
   - Enhance MCP capture scripts with telemetry

3. **Medium-term (P2):**
   - Run H0M validation (n=10, ≥90% pass)
   - Package extension v1.2.2 for CWS

---

## Success Criteria (SVC)

✅ **Functional:**
- Discover ≥90% of stories in test repo
- Bootstrap ephemeral Storybook successfully
- Capture 10/10 stories via MCP + MV3

✅ **Statistical:**
- Pass rate ≥90% (n≥10)
- p < 0.05 (binomial vs 50% baseline)
- Latency P95 < 10s

✅ **Artifacts:**
- WebM recordings (10 files)
- Telemetry JSON with Golden Signals
- H0M validation report

---

## Files to Create/Modify

**New:**
- `devtool-extractor/scanner.mjs`
- `devtool-extractor/story-discovery.mjs`
- `devtool-extractor/bootstrap.mjs`
- `devtool-extractor/capture-story.mjs`
- `devtool-extractor/metrics.mjs`
- `devtool-extractor/h0m-validation.mjs`

**Enhance:**
- `bin/debug_aican_read.mjs` → Generic story capturer
- `bin/test_extension_cdp.mjs` → Add telemetry

**Dependencies:**
```bash
npm install --save @babel/parser @babel/traverse glob chrome-launcher chrome-remote-interface
```

---

**ETA:** 3 weeks (45min/phase × 3 phases = ~2h15min actual work, spread for testing)

**Correlation:** Links to `cg-devtool-extractor-research-2025-10-25T17:45:00Z`

