import { ActionPanel, Action, List, Detail, showToast, Toast } from "@raycast/api";
import { useState } from "react";
import { exec } from "child_process";
import { promisify } from "util";

const execAsync = promisify(exec);

export default function RunDiagnostic() {
  const [isRunning, setIsRunning] = useState(false);
  const [result, setResult] = useState<string>("");

  async function runDiagnostic() {
    setIsRunning(true);
    showToast({
      style: Toast.Style.Animated,
      title: "Running diagnostic...",
    });

    try {
      // Create diagnostic script
      const diagnosticScript = `
const puppeteer = require('puppeteer');

(async () => {
  const browser = await puppeteer.launch({ headless: false });
  const page = await browser.newPage();
  
  // Navigate to local app
  await page.goto('http://localhost:3003', { waitUntil: 'networkidle0' });
  
  // Run diagnostic in browser context
  const diagnosticResult = await page.evaluate(() => {
    const store = window.useStoryStore?.getState?.();
    const manifest = store?.manifest;
    const pages = store?.storyPages;
    
    const report = {
      timestamp: new Date().toISOString(),
      store: {
        exists: !!store,
        manifest: {
          exists: !!manifest,
          slidesCount: manifest?.slides?.length || 0,
          firstSlide: manifest?.slides?.[0] ? {
            hasImage: !!manifest.slides[0].image,
            hasAudio: !!manifest.slides[0].audio,
            imagePrefix: manifest.slides[0].image?.slice(0, 30),
            audioPrefix: manifest.slides[0].audio?.slice(0, 30),
          } : null,
        },
        storyPages: {
          count: pages?.length || 0,
          firstPage: pages?.[0] ? {
            hasText: !!pages[0].text,
            hasImageUrl: !!pages[0].imageUrl,
            hasAudioData: !!pages[0].audioData,
          } : null,
        },
      },
      dom: {
        imageElement: !!document.querySelector('.page-image'),
        audioElement: !!document.querySelector('audio'),
        imageSrc: document.querySelector('.page-image')?.src?.slice(0, 50),
        audioSrc: document.querySelector('audio')?.src?.slice(0, 50),
      },
    };
    
    return JSON.stringify(report, null, 2);
  });
  
  console.log(diagnosticResult);
  await browser.close();
})();
      `;

      // For now, show instructions to run diagnostic manually
      const instructions = `
# AiCan Read Diagnostic Results

## ⚠️ MANUAL DIAGNOSTIC REQUIRED

### Run this in your browser console (http://localhost:3003):

\`\`\`javascript
const store = window.useStoryStore?.getState?.();
const manifest = store?.manifest;
const pages = store?.storyPages;

console.log('=== DIAGNOSTIC REPORT ===');
console.log('manifest.slides:', manifest?.slides?.length || 0);
console.log('storyPages:', pages?.length || 0);

if (manifest?.slides?.[0]) {
  const s = manifest.slides[0];
  console.log('\\nFirst Slide:');
  console.log('- hasImage:', !!s.image);
  console.log('- imagePrefix:', s.image?.slice(0, 30));
  console.log('- hasAudio:', !!s.audio);
  console.log('- audioPrefix:', s.audio?.slice(0, 30));
}

const img = document.querySelector('.page-image');
const audio = document.querySelector('audio');
console.log('\\nDOM:');
console.log('- img exists:', !!img);
console.log('- img.src:', img?.src?.slice(0, 50));
console.log('- audio exists:', !!audio);
console.log('- audio.src:', audio?.src?.slice(0, 50));
\`\`\`

### Expected Output:

✅ **If Working:**
- manifest.slides: 3-5
- hasImage: true
- imagePrefix: "data:image/svg+xml;base64,..."
- hasAudio: true
- audioPrefix: "data:audio/wav;base64,..."

❌ **If Broken:**
- manifest.slides: 0 (data not in store)
- OR hasImage: false (normalization failed)
- OR img.src: undefined (viewer not rendering)

---

## Quick Actions

### Start Dev Server:
\`\`\`bash
cd /Users/nguythe/DevAge/projects/AiCan_Read && npm run dev
\`\`\`

### Check Latest Commit:
\`\`\`bash
cd /Users/nguythe/DevAge/projects/AiCan_Read && git log -1 --oneline
\`\`\`

### Run Build:
\`\`\`bash
cd /Users/nguythe/DevAge/projects/AiCan_Read && npm run build
\`\`\`
      `;

      setResult(instructions);
      showToast({
        style: Toast.Style.Success,
        title: "Diagnostic ready",
        message: "Copy and run in browser",
      });
    } catch (error: any) {
      showToast({
        style: Toast.Style.Failure,
        title: "Diagnostic failed",
        message: error.message,
      });
      setResult(`Error: ${error.message}`);
    } finally {
      setIsRunning(false);
    }
  }

  if (!result) {
    return (
      <List>
        <List.Item
          title="Run Full Diagnostic"
          subtitle="Checks store, manifest, DOM, and assets"
          actions={
            <ActionPanel>
              <Action
                title="Run Diagnostic"
                onAction={runDiagnostic}
              />
            </ActionPanel>
          }
        />
      </List>
    );
  }

  return (
    <Detail
      markdown={result}
      actions={
        <ActionPanel>
          <Action.CopyToClipboard
            title="Copy Diagnostic Script"
            content={result}
          />
          <Action
            title="Run Again"
            onAction={() => {
              setResult("");
              runDiagnostic();
            }}
          />
          <Action.OpenInBrowser
            title="Open App"
            url="http://localhost:3003"
          />
        </ActionPanel>
      }
    />
  );
}

