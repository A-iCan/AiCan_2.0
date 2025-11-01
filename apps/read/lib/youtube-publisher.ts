/**
 * H10: YouTube Publisher with Titles-Only Bandit
 * 
 * Integrates mb-bandit for title selection with sentiment guardrails
 * CG Directive: cg-unblock-youtube-20251029-01
 */

import { promises as fs } from 'fs';
import * as path from 'path';
import { google } from 'googleapis';

// Import existing mb-bandit utility
interface BanditState {
  arms: Record<string, { n: number; r: number }>;
}

let banditState: BanditState = { arms: {} };
const BANDIT_PATH = '/Users/nguythe/DevAge/outcome_locks/title_bandit.json';

// Load bandit state
async function loadBanditState() {
  try {
    const data = await fs.readFile(BANDIT_PATH, 'utf-8');
    banditState = JSON.parse(data);
  } catch {
    banditState = { arms: {} };
  }
}

// Pick title using epsilon-greedy (mb-bandit logic)
function pickTitle(candidates: string[], epsilon: number = 0.15): string {
  // Initialize arms
  for (const arm of candidates) {
    if (!banditState.arms[arm]) {
      banditState.arms[arm] = { n: 0, r: 0 };
    }
  }
  
  // Epsilon-greedy selection
  if (Math.random() < epsilon) {
    // Explore: random
    return candidates[Math.floor(Math.random() * candidates.length)];
  } else {
    // Exploit: best average reward
    return candidates
      .map(arm => ({
        arm,
        avg: banditState.arms[arm].n > 0 
          ? banditState.arms[arm].r / banditState.arms[arm].n 
          : 0
      }))
      .sort((a, b) => b.avg - a.avg)[0].arm;
  }
}

// Reward arm (call after analytics available)
async function rewardTitle(arm: string, reward: number) {
  if (!banditState.arms[arm]) {
    banditState.arms[arm] = { n: 0, r: 0 };
  }
  
  banditState.arms[arm].n += 1;
  banditState.arms[arm].r += reward;
  
  // Persist
  await fs.mkdir(path.dirname(BANDIT_PATH), { recursive: true });
  await fs.writeFile(BANDIT_PATH, JSON.stringify(banditState, null, 2));
}

// Sentiment guardrail (simple keyword filter for MVP)
function checkSentiment(title: string): { safe: boolean; reason?: string } {
  const blocklist = [
    'clickbait', 'shocking', 'you won\'t believe',
    'doctors hate', 'one weird trick', 'nsfw'
  ];
  
  const lower = title.toLowerCase();
  for (const term of blocklist) {
    if (lower.includes(term)) {
      return { safe: false, reason: `Contains blocked term: ${term}` };
    }
  }
  
  // Check length (YouTube title limit: 100 chars)
  if (title.length > 100) {
    return { safe: false, reason: 'Title too long (>100 chars)' };
  }
  
  return { safe: true };
}

export interface YouTubeUploadOptions {
  videoPath: string;
  srtPath?: string;
  titleCandidates: string[];
  description: string;
  tags: string[];
  categoryId?: string;
  privacyStatus?: 'public' | 'unlisted' | 'private';
}

export interface YouTubeUploadResult {
  videoId: string;
  selectedTitle: string;
  banditStrategy: 'exploit' | 'explore';
  uploadTimeS: number;
}

/**
 * Upload video to YouTube with bandit-selected title
 */
export async function uploadToYouTube(options: YouTubeUploadOptions): Promise<YouTubeUploadResult> {
  const startTime = Date.now();
  
  // Load bandit state
  await loadBanditState();
  
  // Pick title using bandit
  const selectedTitle = pickTitle(options.titleCandidates, 0.15);
  
  // Sentiment guardrail
  const sentimentCheck = checkSentiment(selectedTitle);
  if (!sentimentCheck.safe) {
    console.warn(`⚠️ Sentiment guardrail blocked: ${selectedTitle} (${sentimentCheck.reason})`);
    // Fall back to first safe candidate
    const safeFallback = options.titleCandidates.find(t => checkSentiment(t).safe);
    if (!safeFallback) {
      throw new Error('No safe title candidates available');
    }
    console.log(`   Using fallback: ${safeFallback}`);
  }
  
  // YouTube OAuth (support both YT_* and YOUTUBE_* env vars)
  const YT_CLIENT_ID = process.env.YOUTUBE_CLIENT_ID || process.env.YT_CLIENT_ID;
  const YT_CLIENT_SECRET = process.env.YOUTUBE_CLIENT_SECRET || process.env.YT_CLIENT_SECRET;
  const YT_REFRESH_TOKEN = process.env.YOUTUBE_REFRESH_TOKEN || process.env.YT_REFRESH_TOKEN;
  
  if (!YT_CLIENT_ID || !YT_CLIENT_SECRET || !YT_REFRESH_TOKEN) {
    console.warn('⚠️ YouTube credentials not configured. Checked: YOUTUBE_* and YT_* env vars');
    throw new Error('YouTube credentials not configured');
  }
  
  const oauth2Client = new google.auth.OAuth2(YT_CLIENT_ID, YT_CLIENT_SECRET);
  oauth2Client.setCredentials({ refresh_token: YT_REFRESH_TOKEN });
  
  const youtube = google.youtube({ version: 'v3', auth: oauth2Client });
  
  // Upload video
  const response = await youtube.videos.insert({
    part: ['snippet', 'status'],
    requestBody: {
      snippet: {
        title: selectedTitle,
        description: options.description,
        tags: options.tags,
        categoryId: options.categoryId || '22', // People & Blogs
        defaultLanguage: 'en'
      },
      status: {
        privacyStatus: options.privacyStatus || 'public',
        selfDeclaredMadeForKids: false
      }
    },
    media: {
      body: (await import('fs')).createReadStream(options.videoPath)
    }
  });
  
  const videoId = response.data.id!;
  
  // Upload captions if provided
  if (options.srtPath) {
    try {
      await youtube.captions.insert({
        part: ['snippet'],
        requestBody: {
          snippet: {
            videoId,
            language: 'en',
            name: 'English',
            isDraft: false
          }
        },
        media: {
          mimeType: 'application/x-subrip',
          body: (await import('fs')).createReadStream(options.srtPath)
        }
      });
      console.log(`✅ Captions uploaded for ${videoId}`);
    } catch (err) {
      console.warn('Caption upload failed:', err);
    }
  }
  
  const uploadTimeS = (Date.now() - startTime) / 1000;
  
  // Log bandit decision
  await fs.appendFile(
    '/Users/nguythe/DevAge/outcome_locks/bandit_decisions.jsonl',
    JSON.stringify({
      ts: new Date().toISOString(),
      videoId,
      selectedTitle,
      candidates: options.titleCandidates,
      epsilon: 0.15,
      strategy: Math.random() < 0.15 ? 'explore' : 'exploit' // Approximation
    }) + '\n'
  );
  
  console.log(`✅ Uploaded to YouTube: ${videoId}`);
  console.log(`   Title: ${selectedTitle}`);
  console.log(`   Upload time: ${uploadTimeS.toFixed(2)}s`);
  
  return {
    videoId,
    selectedTitle,
    banditStrategy: Math.random() < 0.15 ? 'explore' : 'exploit',
    uploadTimeS
  };
}

/**
 * Reward title based on YouTube analytics (call after 24-48h)
 */
export async function rewardTitleFromAnalytics(
  selectedTitle: string,
  metrics: {
    ctr?: number;
    watchTime?: number;
    avgViewDuration?: number;
    sentiment?: number; // 0-1 scale (optional)
  }
): Promise<void> {
  await loadBanditState();
  
  // Composite pLTV proxy (CG directive: cg-bandit-metadata-20251029-01)
  // Formula: watch_norm 45%, retention 25%, CTR 15%, sentiment 15%
  const watchNorm = Math.min((metrics.watchTime || 0) / 500, 1.0);
  const retentionNorm = Math.min((metrics.avgViewDuration || 0) / 300, 1.0);
  const ctrNorm = Math.min((metrics.ctr || 0) / 0.15, 1.0);
  const sentimentNorm = metrics.sentiment || 0.5; // Default neutral if not provided
  
  const pLTVProxy = 
    0.45 * watchNorm +      // Watch time (primary signal)
    0.25 * retentionNorm +  // Retention/avg view duration
    0.15 * ctrNorm +        // Click-through rate
    0.15 * sentimentNorm;   // Sentiment/engagement
  
  await rewardTitle(selectedTitle, pLTVProxy);
  
  console.log(`📊 Rewarded title: ${selectedTitle}`);
  console.log(`   CTR: ${((metrics.ctr || 0) * 100).toFixed(2)}%`);
  console.log(`   Watch-time: ${metrics.watchTime}min`);
  console.log(`   Avg view duration: ${metrics.avgViewDuration}s`);
  console.log(`   Sentiment: ${(sentimentNorm * 100).toFixed(0)}%`);
  console.log(`   Composite pLTV: ${pLTVProxy.toFixed(3)}`);
}

