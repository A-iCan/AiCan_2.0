// File: backend/services/youtubePublisher.js
// Requires: npm install googleapis

const { google } = require('googleapis');
const fs = require('node:fs');

// Configuration (Load securely from environment variables or a secret manager)
const CLIENT_ID = process.env.YOUTUBE_CLIENT_ID || process.env.YT_CLIENT_ID;
const CLIENT_SECRET = process.env.YOUTUBE_CLIENT_SECRET || process.env.YT_CLIENT_SECRET;
// The REFRESH_TOKEN must be obtained via an initial OAuth flow and stored securely for headless access.
const REFRESH_TOKEN = process.env.YOUTUBE_REFRESH_TOKEN || process.env.YT_REFRESH_TOKEN;

if (!process.env.YOUTUBE_CLIENT_ID && process.env.YT_CLIENT_ID) {
  console.warn("[YOUTUBE AUTH] Using YT_* env fallback (compat). Prefer YOUTUBE_* in future.");
}

// Initialize OAuth2 Client for server-to-server communication
const oauth2Client = new google.auth.OAuth2(CLIENT_ID, CLIENT_SECRET);

if (REFRESH_TOKEN) {
  oauth2Client.setCredentials({ refresh_token: REFRESH_TOKEN });
} else {
    console.error("[YOUTUBE AUTH] YOUTUBE_REFRESH_TOKEN not set. Cannot automate uploads.");
}

const youtube = google.youtube({ version: 'v3', auth: oauth2Client });

/**
 * Uploads the video, metadata, thumbnails, and captions to YouTube.
 * @param {string} videoPath
 * @param {string} srtPath
 * @param {object} metadata - Contains titles (array), descriptions (array), tags, thumbnailPaths (array).
 */
async function uploadToYouTube(videoPath, srtPath, metadata) {
    if (!REFRESH_TOKEN) return;

    // A/B Testing Logic: Select Title and Description
    const selectedTitle = selectVariant(metadata.titles);
    const selectedDescription = selectVariant(metadata.descriptions);

    const requestBody = {
        snippet: {
            title: selectedTitle,
            description: selectedDescription,
            tags: metadata.tags || ['AI', 'Automation', 'Storybook'],
            categoryId: '28', // Science & Technology
        },
        status: {
            privacyStatus: process.env.YT_UPLOAD_PRIVACY || 'private', // Start as private for canary safety
        },
    };

    const media = {
        mimeType: 'video/mp4',
        body: fs.createReadStream(videoPath),
    };

    try {
        console.log('[YOUTUBE] Uploading video...');
        const res = await youtube.videos.insert({
            part: ['snippet', 'status'],
            requestBody,
            media,
        });

        const videoId = res.data.id;
        console.log(`[YOUTUBE] Video uploaded successfully. ID: ${videoId}`);

        // Upload Thumbnail (A/B Selection)
        const selectedThumbnailPath = selectThumbnail(metadata.thumbnailPaths);
        await uploadThumbnail(videoId, selectedThumbnailPath);

        // Upload Captions (SRT)
        await uploadCaptions(videoId, srtPath);

        // Final step: Set to public or scheduled (requires separate 'videos.update' if scheduling)
        // await setPrivacy(videoId, 'public');

        return videoId;

    } catch (error) {
        // Handle quota errors (403) with retry logic/exponential backoff
        console.error('[YOUTUBE] Error during publishing workflow:', error.message);
        throw error;
    }
}

// Helper stubs for A/B selection (Implement predictive CTR logic here)
function selectVariant(variants) { return variants && variants.length > 0 ? variants[0] : "Default Title"; }
function selectThumbnail(paths) { return paths && paths.length > 0 ? paths[0] : null; }

async function uploadThumbnail(videoId, thumbnailPath) {
    if (!thumbnailPath) return;
    try {
        await youtube.thumbnails.set({
            videoId: videoId,
            media: {
                mimeType: 'image/jpeg',
                body: fs.createReadStream(thumbnailPath),
            },
        });
        console.log('[YOUTUBE] Thumbnail uploaded.');
    } catch (error) {
        console.error('[YOUTUBE] Thumbnail upload failed (non-fatal):', error.message);
    }
}

async function uploadCaptions(videoId, srtPath) {
    if (!srtPath) return;
    try {
        await youtube.captions.insert({
            part: ['snippet'],
            sync: true, // Process synchronously with the video
            requestBody: {
                snippet: {
                    videoId: videoId,
                    language: 'en-US',
                    name: 'English (Accurate)',
                    isDraft: false
                }
            },
            media: {
                mimeType: 'application/x-subrip',
                body: fs.createReadStream(srtPath)
            }
        });
        console.log(`[YOUTUBE] Captions uploaded.`);
    } catch (error) {
        // Captions API has separate quotas and often fails if the video isn't fully processed.
        console.error('[YOUTUBE] Caption upload failed (non-fatal):', error.message);
    }
}

async function setPrivacy(videoId, privacyStatus) {
     await youtube.videos.update({
        part: ['status'],
        requestBody: {
            id: videoId,
            status: { privacyStatus: privacyStatus }
        }
    });
    console.log(`[YOUTUBE] Privacy set to ${privacyStatus}.`);
}

module.exports = { uploadToYouTube };

