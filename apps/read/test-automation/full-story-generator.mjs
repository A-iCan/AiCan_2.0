#!/usr/bin/env node
// Generate complete stories with images + audio (comparison test)
import { GoogleGenerativeAI } from '@google/generative-ai';
import fs from 'fs';
import path from 'path';
import 'dotenv/config';

const apiKey = process.env.VITE_GEMINI_API_KEY || process.env.GEMINI_API_KEY;
if (!apiKey) {
  console.error('❌ No API key found!');
  process.exit(1);
}

const genAI = new GoogleGenerativeAI(apiKey);

async function generateStoryText(prompt, length = 3) {
  const model = genAI.getGenerativeModel({ model: 'gemini-2.0-flash-exp' });
  const fullPrompt = `Create a ${length}-page children's story about: ${prompt}.\n\nFormat each page as:\nPAGE 1: [page text]\nPAGE 2: [page text]\netc.`;
  
  const result = await model.generateContent(fullPrompt);
  const text = result.response.text();
  
  // Extract pages
  const pageMatches = text.match(/PAGE\s+\d+:\s*(.+?)(?=PAGE\s+\d+:|$)/gis) || [];
  return pageMatches.slice(0, length).map((pageText, idx) => ({
    pageNum: idx + 1,
    text: pageText.replace(/PAGE\s+\d+:\s*/i, '').trim()
  }));
}

async function generateImage(text) {
  try {
    const model = genAI.getGenerativeModel({ model: 'gemini-2.0-flash-exp' });
    const prompt = `Children's book illustration: ${text}. Vibrant, child-friendly watercolor style.`;
    
    const result = await model.generateContent({
      contents: [{ role: 'user', parts: [{ text: prompt }] }]
    });

    const response = await result.response;
    // Note: Image generation might need special config - this is simplified
    console.log('⚠️  Image generation API call made (check if returning image data)');
    return null; // Placeholder
  } catch (err) {
    console.error('Image gen error:', err.message);
    return null;
  }
}

async function generateAudio(text) {
  try {
    const model = genAI.getGenerativeModel({ model: 'gemini-2.0-flash-exp' });
    
    const result = await model.generateContent({
      contents: [{ role: 'user', parts: [{ text }] }]
    });

    const response = await result.response;
    // Note: TTS might need special config - this is simplified
    console.log('⚠️  TTS API call made (check if returning audio data)');
    return null; // Placeholder
  } catch (err) {
    console.error('Audio gen error:', err.message);
    return null;
  }
}

async function generateCompleteStory(prompt) {
  console.log(`\n🎨 Generating story: "${prompt}"...`);
  
  // Step 1: Generate text
  console.log('📝 Step 1: Generating text...');
  const start = Date.now();
  const pages = await generateStoryText(prompt);
  const textTime = Date.now() - start;
  console.log(`✅ Text generated: ${pages.length} pages (${textTime}ms)`);
  
  // Step 2: Generate assets in parallel for each page
  console.log('🎨 Step 2: Generating images + audio...');
  const assetStart = Date.now();
  const enhancedPages = await Promise.all(
    pages.map(async (page) => {
      const [imageUrl, audioData] = await Promise.all([
        generateImage(page.text),
        generateAudio(page.text)
      ]);
      return { ...page, imageUrl, audioData };
    })
  );
  const assetTime = Date.now() - assetStart;
  console.log(`✅ Assets generated (${assetTime}ms)`);
  
  const totalTime = Date.now() - start;
  
  return {
    prompt,
    pages: enhancedPages,
    timing: {
      text: textTime,
      assets: assetTime,
      total: totalTime
    }
  };
}

// Test stories
const testPrompts = [
  'A curious cat discovers a magical library',
  'A young inventor builds a flying bicycle'
];

const results = [];
for (const prompt of testPrompts) {
  try {
    const story = await generateCompleteStory(prompt);
    results.push({ success: true, ...story });
    
    // Save to file
    const filename = prompt.toLowerCase().replace(/[^a-z0-9]+/g, '_');
    const outputPath = path.join('test-automation', 'full-stories', `${filename}.json`);
    fs.mkdirSync(path.dirname(outputPath), { recursive: true });
    fs.writeFileSync(outputPath, JSON.stringify(story, null, 2));
    console.log(`💾 Saved: ${outputPath}`);
  } catch (err) {
    console.error(`❌ Failed: ${prompt}`, err.message);
    results.push({ success: false, prompt, error: err.message });
  }
  
  await new Promise(r => setTimeout(r, 2000)); // Rate limit
}

// Summary
const summary = {
  total: results.length,
  successful: results.filter(r => r.success).length,
  avgTiming: results
    .filter(r => r.success && r.timing)
    .reduce((acc, r) => ({
      text: acc.text + r.timing.text,
      assets: acc.assets + r.timing.assets,
      total: acc.total + r.timing.total
    }), { text: 0, assets: 0, total: 0 })
};

if (summary.successful > 0) {
  summary.avgTiming.text = Math.round(summary.avgTiming.text / summary.successful);
  summary.avgTiming.assets = Math.round(summary.avgTiming.assets / summary.successful);
  summary.avgTiming.total = Math.round(summary.avgTiming.total / summary.successful);
}

console.log(`\n📊 SUMMARY: ${summary.successful}/${summary.total} successful`);
if (summary.successful > 0) {
  console.log(`⏱️  Avg timing: text ${summary.avgTiming.text}ms, assets ${summary.avgTiming.assets}ms, total ${summary.avgTiming.total}ms`);
}

fs.writeFileSync(
  'test-automation/full-stories/summary.json',
  JSON.stringify({ timestamp: new Date().toISOString(), results, summary }, null, 2)
);

console.log('✅ Complete! Check test-automation/full-stories/');
process.exit(summary.successful === summary.total ? 0 : 1);
