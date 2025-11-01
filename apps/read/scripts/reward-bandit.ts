#!/usr/bin/env tsx
/**
 * Reward bandit based on YouTube analytics
 * 
 * Fetches CTR, watch-time, RPM for published videos and rewards the bandit
 * 
 * Usage:
 *   npx tsx scripts/reward-bandit.ts
 */

import { YouTubeBandit } from '../lib/bandit';
import { promises as fs } from 'fs';
import * as path from 'path';
import { google } from 'googleapis';

const BANDIT_STATE_DIR = '/Users/nguythe/DevAge/outcome_locks';
const BATCH_METADATA_FILE = path.join(BANDIT_STATE_DIR, 'batch_metadata.jsonl');

interface VideoMetadata {
  ts: string;
  videoId: string;
  titleArm: string;
  thumbnailArm: string;
  topic: string;
}

interface YouTubeAnalytics {
  videoId: string;
  views: number;
  impressions: number;
  ctr: number;
  avgViewDuration: number;
  watchTime: number;
  estimatedRevenue: number;
}

async function getYouTubeAnalytics(videoIds: string[]): Promise<Map<string, YouTubeAnalytics>> {
  const { YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN } = process.env;
  
  if (!YT_CLIENT_ID || !YT_CLIENT_SECRET || !YT_REFRESH_TOKEN) {
    throw new Error('YouTube credentials not configured');
  }

  const oauth2Client = new google.auth.OAuth2(YT_CLIENT_ID, YT_CLIENT_SECRET);
  oauth2Client.setCredentials({ refresh_token: YT_REFRESH_TOKEN });
  
  const youtubeAnalytics = google.youtubeAnalytics({ version: 'v2', auth: oauth2Client });
  const youtube = google.youtube({ version: 'v3', auth: oauth2Client });

  const analyticsMap = new Map<string, YouTubeAnalytics>();

  for (const videoId of videoIds) {
    try {
      // Get video statistics
      const videoResponse = await youtube.videos.list({
        part: ['statistics'],
        id: [videoId]
      });

      const stats = videoResponse.data.items?.[0]?.statistics;
      
      // Get analytics (impressions, CTR, watch time)
      const startDate = new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0];
      const endDate = new Date().toISOString().split('T')[0];
      
      const analyticsResponse = await youtubeAnalytics.reports.query({
        ids: 'channel==MINE',
        startDate,
        endDate,
        metrics: 'views,estimatedMinutesWatched,averageViewDuration,cardImpressions,cardClickRate',
        dimensions: 'video',
        filters: `video==${videoId}`
      });

      const row = analyticsResponse.data.rows?.[0];
      
      if (stats && row) {
        const views = parseInt(stats.viewCount || '0');
        const impressions = row[3] as number || views; // Fallback to views if impressions unavailable
        const ctr = (row[4] as number) || (views / impressions) * 100;
        const watchTime = row[1] as number || 0;
        const avgViewDuration = row[2] as number || 0;

        analyticsMap.set(videoId, {
          videoId,
          views,
          impressions,
          ctr: ctr / 100, // Normalize to 0-1
          avgViewDuration,
          watchTime,
          estimatedRevenue: 0 // Would need YouTube Partner Program access
        });
      }
    } catch (err: any) {
      console.warn(`Warning: Could not fetch analytics for ${videoId}:`, err.message);
    }
  }

  return analyticsMap;
}

async function rewardBandit() {
  console.log('🎁 Rewarding bandit based on YouTube analytics\n');

  // Load batch metadata
  const content = await fs.readFile(BATCH_METADATA_FILE, 'utf-8');
  const metadata: VideoMetadata[] = content
    .trim()
    .split('\n')
    .map(line => JSON.parse(line));

  console.log(`Found ${metadata.length} videos to analyze\n`);

  // Fetch analytics
  const videoIds = metadata.map(m => m.videoId).filter(Boolean);
  const analytics = await getYouTubeAnalytics(videoIds);

  console.log(`Fetched analytics for ${analytics.size} videos\n`);

  // Initialize bandit
  const bandit = new YouTubeBandit(BANDIT_STATE_DIR, 0.20);  // 20% exploration for 9 arms
  await bandit.init();

  let rewardCount = 0;

  for (const meta of metadata) {
    const stats = analytics.get(meta.videoId);
    
    if (!stats) {
      console.log(`⏭️  ${meta.topic}: No analytics yet`);
      continue;
    }

    console.log(`📊 ${meta.topic}:`);
    console.log(`   Views: ${stats.views}`);
    console.log(`   Impressions: ${stats.impressions}`);
    console.log(`   CTR: ${(stats.ctr * 100).toFixed(2)}%`);
    console.log(`   Avg view duration: ${stats.avgViewDuration}s`);
    console.log(`   Watch time: ${stats.watchTime}min`);

    // Reward the bandit
    await bandit.rewardVideo(
      meta.titleArm,
      meta.thumbnailArm,
      {
        ctr: stats.ctr,
        watchTime: stats.watchTime,
        avgViewDuration: stats.avgViewDuration
      }
    );

    console.log(`   ✅ Rewarded\n`);
    rewardCount++;
  }

  // Show rankings
  console.log('\n📈 Current Rankings:\n');
  const rankings = bandit.getRankings();
  
  console.log('Titles:');
  rankings.titles.slice(0, 5).forEach((r, i) => {
    console.log(`   ${i+1}. ${r.arm} - ${(r.avgReward * 100).toFixed(2)}% (n=${r.pulls}, ${r.confidence})`);
  });

  console.log('\nThumbnails:');
  rankings.thumbnails.slice(0, 5).forEach((r, i) => {
    console.log(`   ${i+1}. ${r.arm} - ${(r.avgReward * 100).toFixed(2)}% (n=${r.pulls}, ${r.confidence})`);
  });

  console.log(`\n✅ Rewarded ${rewardCount} videos\n`);
}

rewardBandit().catch(err => {
  console.error('Fatal error:', err);
  process.exit(1);
});

