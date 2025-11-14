#!/usr/bin/env node
/**
 * DevTool Extractor - Extract data from Gemini Storybook pages
 * Uses Chrome DevTools Protocol to inspect and harvest data
 * 
 * Usage: node extractor.mjs <storybook-url>
 * Example: node extractor.mjs https://gemini.google.com/gem/storybook/abc123
 */

import CDP from 'chrome-remote-interface';
import { launch } from 'chrome-launcher';
import fs from 'node:fs/promises';
import path from 'node:path';

export async function extractStorybookData(storybookUrl, options = {}) {
  const {
    maxStories = 10,
    timeout = 30000,
    headless = true
  } = options;
  
  console.log(`🔍 DevTool Extractor v1.0`);
  console.log(`📡 Target: ${storybookUrl}`);
  console.log(`⚙️  Config: maxStories=${maxStories}, timeout=${timeout}ms, headless=${headless}\n`);
  
  // Launch Chrome with remote debugging
  // Use user profile to access authenticated Google session
  const chrome = await launch({
    startingUrl: 'about:blank',
    chromePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    userDataDir: '/Users/nguythe/Library/Application Support/Google/Chrome/Default',
    chromeFlags: [
      '--no-headless', // Must be visible to use existing session
      '--disable-gpu',
      '--no-sandbox',
      '--disable-dev-shm-usage'
    ]
  });
  
  console.log(`✅ Chrome launched (PID: ${chrome.pid}, Port: ${chrome.port})`);
  
  // Wait for Chrome to be ready
  console.log('⏳ Waiting for Chrome to initialize...');
  await new Promise(resolve => setTimeout(resolve, 2000));
  
  let client;
  const extractedData = {
    url: storybookUrl,
    extraction_start: new Date().toISOString(),
    extraction_end: null,
    duration_ms: null,
    stories: [],
    metadata: {},
    console_logs: [],
    network_requests: [],
    performance: {},
    errors: [],
    dom_snapshot: null,
    success: false
  };
  
  const startTime = Date.now();
  
  try {
    // Connect to Chrome via CDP
    console.log('🔌 Connecting to Chrome DevTools Protocol...');
    client = await CDP({ port: chrome.port });
    const { Runtime, Page, Network, DOM, Performance, Console } = client;
    
    // Enable domains
    await Runtime.enable();
    await Page.enable();
    await Network.enable();
    await DOM.enable();
    await Performance.enable();
    await Console.enable();
    console.log('✅ CDP domains enabled\n');
    
    // Capture console messages
    Console.messageAdded(({ message }) => {
      extractedData.console_logs.push({
        level: message.level,
        text: message.text,
        url: message.url,
        line: message.line,
        timestamp: new Date().toISOString()
      });
      
      // Log errors to console
      if (message.level === 'error') {
        console.log(`  ⚠️  Console error: ${message.text.substring(0, 80)}...`);
      }
    });
    
    // Capture network requests
    Network.requestWillBeSent(({ request }) => {
      extractedData.network_requests.push({
        url: request.url,
        method: request.method,
        type: request.resourceType,
        timestamp: new Date().toISOString()
      });
    });
    
    // Capture runtime errors
    Runtime.exceptionThrown(({ exceptionDetails }) => {
      const error = {
        message: exceptionDetails.exception?.description || exceptionDetails.text,
        stack: exceptionDetails.exception?.stackTrace,
        line: exceptionDetails.lineNumber,
        column: exceptionDetails.columnNumber,
        url: exceptionDetails.url,
        timestamp: new Date().toISOString()
      };
      extractedData.errors.push(error);
      console.log(`  ❌ Runtime error: ${error.message}`);
    });
    
    // Navigate to Storybook
    console.log('📡 Navigating to Storybook...');
    await Page.navigate({ url: storybookUrl });
    await Page.loadEventFired();
    console.log('✅ Page loaded\n');
    
    // Wait for Storybook to initialize
    console.log('⏳ Waiting for Storybook initialization (3s)...');
    await new Promise(resolve => setTimeout(resolve, 3000));
    
    // Extract Storybook index data
    console.log('📊 Extracting story index...');
    const indexResult = await Runtime.evaluate({
      expression: `
        (function() {
          try {
            // Try multiple methods to find Storybook data
            const storyStore = window.__STORYBOOK_STORY_STORE__ || 
                              window.__STORYBOOK_CLIENT_API__ ||
                              window.storyStore;
            
            if (storyStore && storyStore.raw) {
              const raw = storyStore.raw();
              return {
                source: 'storyStore.raw',
                data: raw
              };
            }
            
            // Fallback: try to read from DOM
            const storybookData = {
              source: 'DOM_extraction',
              title: document.title,
              stories: []
            };
            
            // Look for story elements in the sidebar
            const storyLinks = document.querySelectorAll('[data-item-id], [data-nodeid], [data-item-id^="story"]');
            storyLinks.forEach(link => {
              const id = link.getAttribute('data-item-id') || 
                        link.getAttribute('data-nodeid') ||
                        link.getAttribute('data-story-id');
              if (id && id.includes('--')) {  // Storybook ID format
                storybookData.stories.push({
                  id: id,
                  title: link.textContent.trim(),
                  href: link.getAttribute('href')
                });
              }
            });
            
            return storybookData;
          } catch (e) {
            return {
              error: e.message,
              stack: e.stack
            };
          }
        })()
      `,
      returnByValue: true,
      awaitPromise: true
    });
    
    if (indexResult.result && indexResult.result.value) {
      extractedData.metadata = indexResult.result.value;
      const storyCount = extractedData.metadata.stories?.length || 
                        (extractedData.metadata.data ? Object.keys(extractedData.metadata.data).length : 0);
      console.log(`✅ Story index extracted (${extractedData.metadata.source})`);
      console.log(`   Found ${storyCount} stories\n`);
    } else {
      console.log('⚠️  No story index found\n');
    }
    
    // Extract DOM structure
    console.log('🌳 Extracting DOM snapshot...');
    try {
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
        html_preview: outerHTML.outerHTML.substring(0, 10000),
        truncated: outerHTML.outerHTML.length > 10000
      };
      console.log(`✅ DOM snapshot captured (${(extractedData.dom_snapshot.html_length / 1024).toFixed(1)} KB)\n`);
    } catch (e) {
      console.log(`⚠️  DOM extraction failed: ${e.message}\n`);
    }
    
    // Collect performance metrics
    console.log('⚡ Collecting performance metrics...');
    try {
      const perfMetrics = await Performance.getMetrics();
      const perfTiming = await Runtime.evaluate({
        expression: 'JSON.stringify(window.performance.timing)',
        returnByValue: true
      });
      
      extractedData.performance = {
        metrics: perfMetrics.metrics,
        timing: perfTiming.result?.value ? JSON.parse(perfTiming.result.value) : null
      };
      console.log(`✅ Performance data collected (${perfMetrics.metrics.length} metrics)\n`);
    } catch (e) {
      console.log(`⚠️  Performance collection failed: ${e.message}\n`);
    }
    
    // Extract individual stories if we found them
    const stories = extractedData.metadata.stories || [];
    if (stories.length > 0) {
      const storiesToExtract = stories.slice(0, maxStories);
      console.log(`📖 Extracting individual story data (${storiesToExtract.length}/${stories.length})...\n`);
      
      for (let i = 0; i < storiesToExtract.length; i++) {
        const story = storiesToExtract[i];
        console.log(`  [${i+1}/${storiesToExtract.length}] ${story.title || story.id}`);
        
        const storyUrl = story.href ? 
          (story.href.startsWith('http') ? story.href : `${storybookUrl}${story.href}`) :
          `${storybookUrl}?path=/story/${story.id}`;
        
        try {
          await Page.navigate({ url: storyUrl });
          await Page.loadEventFired();
          await new Promise(resolve => setTimeout(resolve, 2000));
          
          // Extract story-specific data
          const storyData = await Runtime.evaluate({
            expression: `
              (function() {
                try {
                  const iframe = document.querySelector('#storybook-preview-iframe');
                  return {
                    title: document.title,
                    preview_src: iframe?.src,
                    preview_loaded: iframe?.contentDocument ? true : false,
                    preview_html: iframe?.contentDocument?.body?.innerHTML?.substring(0, 1000),
                    url: window.location.href
                  };
                } catch (e) {
                  return {
                    error: e.message
                  };
                }
              })()
            `,
            returnByValue: true
          });
          
          extractedData.stories.push({
            id: story.id,
            title: story.title,
            url: storyUrl,
            data: storyData.result?.value,
            extracted_at: new Date().toISOString()
          });
          
          console.log(`      ✅ Extracted`);
        } catch (e) {
          console.log(`      ❌ Failed: ${e.message}`);
          extractedData.stories.push({
            id: story.id,
            title: story.title,
            url: storyUrl,
            error: e.message
          });
        }
      }
      console.log('');
    }
    
    extractedData.success = true;
    console.log('✅ Extraction complete!');
    
  } catch (error) {
    console.error('❌ Extraction failed:', error.message);
    extractedData.errors.push({
      message: error.message,
      stack: error.stack,
      fatal: true
    });
  } finally {
    extractedData.extraction_end = new Date().toISOString();
    extractedData.duration_ms = Date.now() - startTime;
    
    if (client) {
      await client.close();
    }
    await chrome.kill();
    console.log(`🔌 Chrome closed\n`);
  }
  
  return extractedData;
}

// CLI execution
if (import.meta.url === `file://${process.argv[1]}`) {
  const url = process.argv[2];
  const outputDir = process.argv[3] || '.';
  
  if (!url) {
    console.error('❌ Usage: node extractor.mjs <storybook-url> [output-dir]');
    console.error('   Example: node extractor.mjs https://gemini.google.com/gem/storybook/abc123');
    process.exit(1);
  }
  
  const data = await extractStorybookData(url);
  
  // Generate output filename
  const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
  const outputFile = path.join(outputDir, `extracted_${timestamp}.json`);
  
  // Save to file
  await fs.writeFile(outputFile, JSON.stringify(data, null, 2));
  
  // Print summary
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('📊 EXTRACTION SUMMARY');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log(`✅ Success: ${data.success}`);
  console.log(`⏱️  Duration: ${(data.duration_ms / 1000).toFixed(2)}s`);
  console.log(`📖 Stories extracted: ${data.stories.length}`);
  console.log(`📝 Console logs: ${data.console_logs.length}`);
  console.log(`🌐 Network requests: ${data.network_requests.length}`);
  console.log(`❌ Errors: ${data.errors.length}`);
  console.log(`📄 Output: ${outputFile}`);
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  
  if (data.errors.length > 0) {
    console.log('⚠️  ERRORS DETECTED:');
    data.errors.forEach((err, i) => {
      console.log(`   ${i+1}. ${err.message}`);
    });
    console.log('');
  }
}

