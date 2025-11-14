#!/usr/bin/env node
/**
 * Gemini Storybook Extractor
 * 
 * Extracts all pages from a Gemini Storybook (digital story book)
 * - Navigates through all pages automatically
 * - Captures text content
 * - Takes screenshots of illustrations
 * - Saves structured data for AiCan Read App
 * 
 * Usage:
 *   node gemini-storybook-extractor.mjs <storybook-url>
 *   node gemini-storybook-extractor.mjs https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba
 */

import { launch } from 'chrome-launcher';
import CDP from 'chrome-remote-interface';
import fs from 'node:fs/promises';
import path from 'node:path';

async function extractGeminiStorybook(storybookUrl, options = {}) {
  const {
    outputDir = './extracted-storybooks',
    pageDelay = 3000, // Wait 3 seconds between pages
    screenshotQuality = 90
  } = options;

  console.log('📚 Gemini Storybook Extractor');
  console.log('📡 URL:', storybookUrl);
  console.log('📂 Output:', outputDir);
  console.log('');

  // Create output directory
  const timestamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
  const bookDir = path.join(outputDir, `book_${timestamp}`);
  await fs.mkdir(bookDir, { recursive: true });

  // Launch Chrome with user profile (for authentication)
  console.log('🚀 Launching Chrome...');
  const chrome = await launch({
    startingUrl: 'about:blank',
    chromePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    userDataDir: '/Users/nguythe/Library/Application Support/Google/Chrome/Default',
    chromeFlags: [
      '--no-headless', // Visible so user can see progress
      '--disable-gpu',
      '--no-sandbox',
      '--disable-dev-shm-usage',
      '--window-size=1920,1080'
    ]
  });

  console.log('✅ Chrome launched (PID:', chrome.pid, ')');
  console.log('⏳ Waiting for Chrome to initialize...');
  await new Promise(resolve => setTimeout(resolve, 2000));

  let client;
  const extractedData = {
    url: storybookUrl,
    title: '',
    author: '',
    totalPages: 0,
    pages: [],
    extractedAt: new Date().toISOString(),
    outputDir: bookDir
  };

  try {
    // Connect via CDP
    console.log('🔌 Connecting to Chrome DevTools Protocol...');
    client = await CDP({ port: chrome.port });
    const { Runtime, Page, DOM } = client;

    await Runtime.enable();
    await Page.enable();
    await DOM.enable();

    // Navigate to storybook
    console.log('📖 Opening storybook...');
    await Page.navigate({ url: storybookUrl });
    await Page.loadEventFired();
    await new Promise(resolve => setTimeout(resolve, 5000)); // Wait for full load

    // Extract metadata (title, author, page count)
    console.log('📊 Extracting metadata...');
    const metadataResult = await Runtime.evaluate({
      expression: `
        (function() {
          const titleEl = document.querySelector('h1, [class*="title"]');
          const authorEl = document.querySelector('[class*="author"]');
          const pageInfoEl = document.querySelector('[class*="page"]');
          
          // Try to find page count from UI (e.g., "1/25")
          let totalPages = 0;
          const pageText = pageInfoEl?.textContent || document.body.innerText;
          const match = pageText.match(/(\\d+)\\s*\\/\\s*(\\d+)/);
          if (match) {
            totalPages = parseInt(match[2]);
          }
          
          return {
            title: titleEl?.textContent?.trim() || document.title || 'Untitled',
            author: authorEl?.textContent?.trim() || '',
            totalPages: totalPages,
            currentPage: match ? parseInt(match[1]) : 1
          };
        })()
      `,
      returnByValue: true
    });

    if (metadataResult.result?.value) {
      const meta = metadataResult.result.value;
      extractedData.title = meta.title;
      extractedData.author = meta.author;
      extractedData.totalPages = meta.totalPages;
      
      console.log('✅ Metadata extracted:');
      console.log('   Title:', meta.title);
      console.log('   Author:', meta.author || 'Unknown');
      console.log('   Total Pages:', meta.totalPages || 'Unknown');
      console.log('');
    }

    // Determine total pages (fallback if not in metadata)
    const totalPages = extractedData.totalPages || 25; // Default to 25 if unknown
    
    console.log(`📄 Extracting ${totalPages} pages...`);
    console.log('');

    // Extract each page
    for (let pageNum = 1; pageNum <= totalPages; pageNum++) {
      console.log(`📖 Page ${pageNum}/${totalPages}`);

      // Extract page content
      const pageData = await Runtime.evaluate({
        expression: `
          (function() {
            // Find text content (right side of book)
            const textContent = document.querySelector('[class*="text"], [class*="content"]')?.textContent?.trim();
            
            // Get all visible text if specific element not found
            const allText = textContent || document.body.innerText;
            
            // Try to extract just the story text (exclude UI elements)
            const storyText = allText
              .split('\\n')
              .filter(line => {
                // Filter out UI text
                return line.trim() && 
                       !line.includes('Listen') && 
                       !line.includes('Edit') &&
                       !line.includes('Share') &&
                       line.length > 20; // Story text is usually longer
              })
              .join('\\n');
            
            return {
              pageNumber: ${pageNum},
              text: storyText || allText.substring(0, 1000),
              rawText: allText.substring(0, 2000)
            };
          })()
        `,
        returnByValue: true
      });

      const pageContent = pageData.result?.value || {};
      
      // Take screenshot
      const screenshotResult = await Page.captureScreenshot({
        format: 'jpeg',
        quality: screenshotQuality
      });
      
      const screenshotPath = path.join(bookDir, `page_${String(pageNum).padStart(3, '0')}.jpg`);
      await fs.writeFile(screenshotPath, Buffer.from(screenshotResult.data, 'base64'));

      // Save page data
      extractedData.pages.push({
        pageNumber: pageNum,
        text: pageContent.text,
        screenshot: path.basename(screenshotPath),
        extractedAt: new Date().toISOString()
      });

      console.log('   ✅ Text:', pageContent.text?.substring(0, 80) + '...');
      console.log('   ✅ Screenshot:', path.basename(screenshotPath));

      // Navigate to next page (if not last page)
      if (pageNum < totalPages) {
        console.log('   ⏭️  Next page...');
        
        // Click next button
        await Runtime.evaluate({
          expression: `
            (function() {
              // Find next button (right arrow)
              const nextBtn = document.querySelector('button[aria-label*="next"], button[class*="next"], [role="button"]:has(svg[class*="next"])');
              if (nextBtn) {
                nextBtn.click();
                return true;
              }
              
              // Try keyboard navigation
              document.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight' }));
              return false;
            })()
          `
        });

        // Wait for page transition
        await new Promise(resolve => setTimeout(resolve, pageDelay));
      }

      console.log('');
    }

    console.log('✅ Extraction complete!');
    console.log('');

    // Save structured data as JSON
    const jsonPath = path.join(bookDir, 'storybook.json');
    await fs.writeFile(jsonPath, JSON.stringify(extractedData, null, 2));

    // Generate markdown version
    const mdPath = path.join(bookDir, 'storybook.md');
    let markdown = `# ${extractedData.title}\n\n`;
    if (extractedData.author) {
      markdown += `**Author:** ${extractedData.author}\n\n`;
    }
    markdown += `**Pages:** ${extractedData.totalPages}\n\n`;
    markdown += `---\n\n`;
    
    extractedData.pages.forEach(page => {
      markdown += `## Page ${page.pageNumber}\n\n`;
      markdown += `![Page ${page.pageNumber}](${page.screenshot})\n\n`;
      markdown += `${page.text}\n\n`;
      markdown += `---\n\n`;
    });
    
    await fs.writeFile(mdPath, markdown);

    console.log('📊 SUMMARY');
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
    console.log('✅ Title:', extractedData.title);
    console.log('✅ Author:', extractedData.author || 'Unknown');
    console.log('✅ Pages extracted:', extractedData.pages.length);
    console.log('✅ Screenshots saved:', extractedData.pages.length);
    console.log('📂 Output directory:', bookDir);
    console.log('📄 JSON data:', jsonPath);
    console.log('📝 Markdown:', mdPath);
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
    console.log('');

  } catch (error) {
    console.error('❌ Error:', error.message);
    throw error;
  } finally {
    if (client) {
      await client.close();
    }
    await chrome.kill();
    console.log('🔌 Chrome closed');
  }

  return extractedData;
}

// CLI execution
if (import.meta.url === `file://${process.argv[1]}`) {
  const url = process.argv[2];
  
  if (!url) {
    console.error('❌ Usage: node gemini-storybook-extractor.mjs <storybook-url>');
    console.error('   Example: node gemini-storybook-extractor.mjs https://gemini.google.com/gem/storybook/abc123');
    process.exit(1);
  }

  try {
    await extractGeminiStorybook(url);
    console.log('✅ Success! Check the extracted-storybooks directory.');
  } catch (error) {
    console.error('❌ Failed:', error.message);
    process.exit(1);
  }
}

export { extractGeminiStorybook };

