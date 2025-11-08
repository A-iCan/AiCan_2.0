#!/usr/bin/env tsx
/**
 * Publish 10-video monetization batch with bandit-selected titles/thumbnails
 * 
 * Usage:
 *   npx tsx scripts/batch-publish-10.ts
 */

import { YouTubeBandit } from '../lib/bandit';
import { promises as fs } from 'fs';
import * as path from 'path';

const RENDER_SERVICE_URL = process.env.RENDER_SERVICE_URL || 'http://localhost:8080/render';
const BANDIT_STATE_DIR = '/Users/nguythe/DevAge/outcome_locks';

// Sample title/thumbnail candidates
const TITLE_TEMPLATES = [
  'Amazing AI Story: {topic}',
  '{topic} - AI Generated Masterpiece',
  'Watch This: {topic} Story'
];

const THUMBNAIL_STYLES = [
  'vibrant-gradient',
  'dark-cinematic',
  'bright-minimal'
];

interface VideoConfig {
  topic: string;
  slides: number;
  category: string;
}

const VIDEO_CONFIGS: VideoConfig[] = [
  { topic: 'Ocean Adventure', slides: 13, category: 'Nature' },
  { topic: 'Space Exploration', slides: 15, category: 'Science' },
  { topic: 'Ancient Civilizations', slides: 12, category: 'History' },
  { topic: 'Future Cities', slides: 14, category: 'Technology' },
  { topic: 'Wildlife Safari', slides: 13, category: 'Nature' },
  { topic: 'Mountain Expedition', slides: 11, category: 'Adventure' },
  { topic: 'Robot Revolution', slides: 13, category: 'Technology' },
  { topic: 'Underwater World', slides: 16, category: 'Nature' },
  { topic: 'Time Travel', slides: 12, category: 'Sci-Fi' },
  { topic: 'Magic Forest', slides: 14, category: 'Fantasy' }
];

async function publishBatch() {
  console.log('🎬 Publishing 10-video monetization batch with bandit optimization\n');

  // Initialize bandit
  const bandit = new YouTubeBandit(BANDIT_STATE_DIR, 0.15); // 15% exploration
  await bandit.init();

  const results = [];

  for (let i = 0; i < VIDEO_CONFIGS.length; i++) {
    const config = VIDEO_CONFIGS[i];
    console.log(`\n[${i+1}/10] Processing: ${config.topic}`);

    // Generate title candidates
    const titleCandidates = TITLE_TEMPLATES.map(t => t.replace('{topic}', config.topic));
    
    // Pick title and thumbnail using bandit
    const metadata = bandit.pickMetadata(titleCandidates, THUMBNAIL_STYLES);
    
    console.log(`   Title: ${metadata.selectedTitle}`);
    console.log(`   Thumbnail: ${metadata.selectedThumbnail}`);

    try {
      // Generate manifest (in production, this comes from extension)
      const manifest = generateManifest(config);
      
      // Render and upload
      const response = await fetch(RENDER_SERVICE_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          manifest,
          bandit: {
            selectedTitle: metadata.selectedTitle,
            selectedDescription: `Explore ${config.topic} in this AI-generated visual story. Created with cutting-edge AI technology.`,
            tags: ['AI', 'Story', config.category, config.topic.toLowerCase().replace(/ /g, '-')]
          }
        })
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || 'Render failed');
      }

      console.log(`   ✅ Rendered in ${result.renderTimeS?.toFixed(1)}s`);
      if (result.videoId) {
        console.log(`   📺 YouTube: https://youtube.com/watch?v=${result.videoId}`);
      }

      results.push({
        config,
        metadata,
        result,
        success: true
      });

      // Store metadata for later reward (when CTR/RPM data is available)
      await fs.appendFile(
        path.join(BANDIT_STATE_DIR, 'batch_metadata.jsonl'),
        JSON.stringify({
          ts: new Date().toISOString(),
          videoId: result.videoId,
          titleArm: metadata.titleArm,
          thumbnailArm: metadata.thumbnailArm,
          topic: config.topic
        }) + '\n'
      );

    } catch (err: any) {
      console.error(`   ❌ Failed: ${err.message}`);
      results.push({
        config,
        success: false,
        error: err.message
      });
    }

    // Rate limit: wait 5s between videos
    if (i < VIDEO_CONFIGS.length - 1) {
      await new Promise(resolve => setTimeout(resolve, 5000));
    }
  }

  // Summary
  const successful = results.filter(r => r.success).length;
  console.log(`\n\n📊 Batch Complete: ${successful}/10 successful`);
  
  // Save batch summary
  await fs.writeFile(
    path.join(BANDIT_STATE_DIR, `batch_${Date.now()}.json`),
    JSON.stringify(results, null, 2)
  );

  console.log(`\n📝 Next steps:`);
  console.log(`1. Wait 24-48h for YouTube analytics`);
  console.log(`2. Run: npx tsx scripts/reward-bandit.ts`);
  console.log(`3. Monitor CTR/RPM improvements\n`);
}

function generateManifest(config: VideoConfig) {
  // Generate test slides (in production, use extension capture)
  const slides = Array.from({ length: config.slides }, (_, i) => ({
    image: `data:image/svg+xml;base64,${Buffer.from(`
      <svg width="1920" height="1080" xmlns="http://www.w3.org/2000/svg">
        <rect width="1920" height="1080" fill="#${Math.floor(Math.random()*16777215).toString(16)}"/>
        <text x="960" y="540" font-size="80" fill="white" text-anchor="middle">${config.topic} - Slide ${i+1}</text>
      </svg>
    `).toString('base64')}`,
    audio: `data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=`,
    transcript: `${config.topic} - Scene ${i+1}: An amazing visual journey through ${config.topic.toLowerCase()}.`
  }));

  return {
    version: "1.0",
    title: config.topic,
    image: slides.map(s => s.image),
    audio: slides.map(s => s.audio),
    transcript: slides.map(s => s.transcript)
  };
}

publishBatch().catch(err => {
  console.error('Fatal error:', err);
  process.exit(1);
});

