#!/usr/bin/env node
/**
 * DevTool Extractor - Storybook Index Loader
 * Implements CG's research: index.json (v8) → sb.json/stories.json (legacy) fallback
 * 
 * Usage:
 *   node indexer.mjs --base ./storybook-static
 *   node indexer.mjs --base https://design.example.com/storybook
 */

import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

/**
 * Load Storybook index with 3-path fallback:
 * 1. index.json (v8+)
 * 2. sb.json (v6/7 legacy)
 * 3. stories.json (older legacy)
 * 
 * @param {Object} options
 * @param {string} options.base - Path to storybook-static or URL
 * @returns {Promise<Array>} Normalized story list [{id, title, name, importPath}]
 */
export async function loadStoryIndex({ base }) {
  const candidates = ['index.json', 'sb.json', 'stories.json'];
  const isRemote = base.startsWith('http://') || base.startsWith('https://');
  
  for (const name of candidates) {
    try {
      let text;
      if (isRemote) {
        const url = `${base.replace(/\/$/, '')}/${name}`;
        const response = await fetch(url);
        if (!response.ok) continue;
        text = await response.text();
      } else {
        const filePath = path.join(base, name);
        text = await fs.readFile(filePath, 'utf8');
      }
      
      const idx = JSON.parse(text);
      console.log(`✅ Found ${name} in ${base}`);
      return normalizeIndex(idx, name);
    } catch (err) {
      // Try next candidate
      continue;
    }
  }
  
  throw new Error(`❌ No index file found in ${base}\nTried: ${candidates.join(', ')}`);
}

/**
 * Normalize different Storybook index formats to common schema
 * 
 * @param {Object} raw - Raw index JSON
 * @param {string} filename - Which file was loaded (for format detection)
 * @returns {Array} Normalized [{id, title, name, importPath}]
 */
function normalizeIndex(raw, filename) {
  // v8 index.json format: { v: 4, entries: { [id]: {...} } }
  // or { stories: { [id]: {...} } }
  // Legacy formats vary
  
  let stories;
  if (raw.entries) {
    // v8 format
    stories = raw.entries;
  } else if (raw.stories) {
    // Common legacy format
    stories = raw.stories;
  } else if (Array.isArray(raw)) {
    // Some legacy formats are arrays
    return raw.map(normalizeStory);
  } else {
    // Assume it's a key-value object
    stories = raw;
  }
  
  return Object.entries(stories).map(([id, story]) => normalizeStory({ id, ...story }));
}

/**
 * Normalize a single story entry
 * 
 * @param {Object} story - Raw story object
 * @returns {Object} Normalized {id, title, name, importPath, type}
 */
function normalizeStory(story) {
  return {
    id: story.id || story.kind + '--' + (story.story || story.name || 'default'),
    title: story.title || story.kind || 'Untitled',
    name: story.name || story.story || 'Unnamed',
    importPath: story.importPath || story.file || story.parameters?.fileName || null,
    type: story.type || 'story', // 'story' or 'docs'
  };
}

/**
 * Generate iframe URL for a story
 * 
 * @param {string} base - Base URL or path
 * @param {string} id - Story ID
 * @returns {string} Full iframe URL
 */
export function storyIframeUrl(base, id) {
  const root = base.replace(/\/$/, '');
  const isRemote = root.startsWith('http://') || root.startsWith('https://');
  
  if (isRemote) {
    return `${root}/iframe.html?id=${encodeURIComponent(id)}&viewMode=story`;
  } else {
    // For local paths, return file:// URL
    const absPath = path.resolve(root, 'iframe.html');
    return `file://${absPath}?id=${encodeURIComponent(id)}&viewMode=story`;
  }
}

/**
 * CLI Entry Point
 */
async function main() {
  const args = process.argv.slice(2);
  const baseIndex = args.indexOf('--base');
  
  if (baseIndex === -1 || !args[baseIndex + 1]) {
    console.error('Usage: node indexer.mjs --base <path-or-url>');
    console.error('Example: node indexer.mjs --base ./storybook-static');
    console.error('Example: node indexer.mjs --base https://design.example.com/storybook');
    process.exit(1);
  }
  
  const base = args[baseIndex + 1];
  
  try {
    console.log(`🔍 Loading Storybook index from: ${base}`);
    const stories = await loadStoryIndex({ base });
    
    console.log(`\n✅ Found ${stories.length} stories\n`);
    
    // Sample 10 stories for H0M validation
    const sample = stories.slice(0, Math.min(10, stories.length));
    
    console.log('📊 Sample Stories (first 10):');
    console.log('─'.repeat(80));
    
    sample.forEach((story, idx) => {
      console.log(`${idx + 1}. ${story.title} / ${story.name}`);
      console.log(`   ID: ${story.id}`);
      console.log(`   URL: ${storyIframeUrl(base, story.id)}`);
      console.log(`   Import: ${story.importPath || 'N/A'}`);
      console.log('');
    });
    
    console.log('─'.repeat(80));
    console.log(`\n💾 Saving to reconstructed-stories.json...`);
    
    const outputPath = path.join(process.cwd(), 'reconstructed-stories.json');
    await fs.writeFile(outputPath, JSON.stringify({ stories, sample }, null, 2));
    
    console.log(`✅ Saved ${stories.length} stories to ${outputPath}`);
    console.log(`\n🎯 H0M Validation: Test ≥90% pass rate on ${sample.length} stories`);
    
  } catch (error) {
    console.error(`\n❌ Error: ${error.message}`);
    process.exit(1);
  }
}

// Run CLI if executed directly
const isMainModule = process.argv[1] === fileURLToPath(import.meta.url);
if (isMainModule) {
  main();
}

