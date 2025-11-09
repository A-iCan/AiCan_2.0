/**
 * YouTube API integration for uploading storybook videos
 * Requires Google OAuth 2.0 credentials
 */

import { google } from 'googleapis';
import type { OpenStoryManifest } from './types';

export type YouTubeUploadConfig = {
  title: string;
  description: string;
  tags?: string[];
  categoryId?: string;  // 27 = Education
  privacyStatus?: 'private' | 'unlisted' | 'public';
};

/**
 * Get YouTube OAuth2 client
 */
export function getYouTubeClient() {
  const clientId = process.env.YOUTUBE_CLIENT_ID;
  const clientSecret = process.env.YOUTUBE_CLIENT_SECRET;
  const redirectUri = process.env.YOUTUBE_REDIRECT_URI || 'http://localhost:3000/api/youtube/callback';

  if (!clientId || !clientSecret) {
    throw new Error(
      'YouTube credentials not configured. Set:\n' +
      '- YOUTUBE_CLIENT_ID\n' +
      '- YOUTUBE_CLIENT_SECRET\n' +
      '- YOUTUBE_REDIRECT_URI (optional)'
    );
  }

  const oauth2Client = new google.auth.OAuth2(
    clientId,
    clientSecret,
    redirectUri
  );

  // If we have a refresh token, set it
  const refreshToken = process.env.YOUTUBE_REFRESH_TOKEN;
  if (refreshToken) {
    oauth2Client.setCredentials({
      refresh_token: refreshToken
    });
  }

  return oauth2Client;
}

/**
 * Generate OAuth URL for user authorization
 */
export function getAuthUrl(oauth2Client: any): string {
  const scopes = [
    'https://www.googleapis.com/auth/youtube.upload',
    'https://www.googleapis.com/auth/youtube'
  ];

  return oauth2Client.generateAuthUrl({
    access_type: 'offline',
    scope: scopes,
    prompt: 'consent'  // Force consent to get refresh token
  });
}

/**
 * Exchange authorization code for tokens
 */
export async function getTokens(oauth2Client: any, code: string) {
  const { tokens } = await oauth2Client.getToken(code);
  oauth2Client.setCredentials(tokens);
  return tokens;
}

/**
 * Upload video to YouTube
 *
 * NOTE: This is a placeholder that shows the structure.
 * Actual implementation requires:
 * 1. Video file generation (ffmpeg: images + audio → MP4)
 * 2. OAuth flow completion
 * 3. Stream upload to YouTube
 */
export async function uploadStoryToYouTube(
  manifest: OpenStoryManifest,
  config: YouTubeUploadConfig
): Promise<{ videoId: string; url: string }> {
  const oauth2Client = getYouTubeClient();
  const youtube = google.youtube({ version: 'v3', auth: oauth2Client });

  // TODO: Generate video file from manifest
  // This requires:
  // 1. Create temp directory
  // 2. Save all images to temp dir
  // 3. Use ffmpeg to combine images + audio into MP4
  // 4. Upload the MP4 file

  throw new Error(
    'Video generation not yet implemented.\n' +
    'Required steps:\n' +
    '1. Install ffmpeg on server\n' +
    '2. Implement image + audio → MP4 conversion\n' +
    '3. Implement chunked upload to YouTube\n\n' +
    'See: YOUTUBE_UPLOAD_GUIDE.md for implementation details'
  );

  // Example upload (once video file is ready):
  /*
  const res = await youtube.videos.insert({
    part: ['snippet', 'status'],
    requestBody: {
      snippet: {
        title: config.title,
        description: config.description,
        tags: config.tags || [],
        categoryId: config.categoryId || '27',  // Education
      },
      status: {
        privacyStatus: config.privacyStatus || 'unlisted',
      },
    },
    media: {
      body: videoFileStream,  // ReadStream of MP4 file
    },
  });

  const videoId = res.data.id!;
  return {
    videoId,
    url: `https://www.youtube.com/watch?v=${videoId}`,
  };
  */
}
