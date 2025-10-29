import { google } from 'googleapis';
import fs from 'node:fs';

const CLIENT_ID = process.env.YT_CLIENT_ID!;
const CLIENT_SECRET = process.env.YT_CLIENT_SECRET!;
const REFRESH_TOKEN = process.env.YT_REFRESH_TOKEN!;

const oauth2 = new google.auth.OAuth2(CLIENT_ID, CLIENT_SECRET);
oauth2.setCredentials({ refresh_token: REFRESH_TOKEN });
const yt = google.youtube({ version: 'v3', auth: oauth2 });

export async function uploadVideo({
  videoPath, srtPath, title, description, tags, thumbnailPath
}: { videoPath: string; srtPath?: string; title: string; description: string; tags?: string[]; thumbnailPath?: string; }) {
  const res = await yt.videos.insert({
    part: ['snippet','status'],
    requestBody: { snippet: { title, description, tags, categoryId: '28' }, status: { privacyStatus: 'private' } },
    media: { mimeType: 'video/mp4', body: fs.createReadStream(videoPath) }
  });
  const videoId = res.data.id!;
  if (thumbnailPath) await yt.thumbnails.set({ videoId, media: { mimeType: 'image/jpeg', body: fs.createReadStream(thumbnailPath) }});
  if (srtPath) {
    await yt.captions.insert({
      part: ['snippet'],
      requestBody: { snippet: { videoId, language: 'en', name: 'English (auto)', isDraft: false } },
      media: { mimeType: 'application/x-subrip', body: fs.createReadStream(srtPath) }
    });
  }
  return videoId;
}

