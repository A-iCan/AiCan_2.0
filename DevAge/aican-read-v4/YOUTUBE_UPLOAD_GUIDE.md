# YouTube Upload Implementation Guide

## Current Status: **NOT IMPLEMENTED** (Placeholder Only)

The YouTube upload functionality is **structurally complete** but requires additional implementation for video generation.

---

## What's Included

### ✅ **Already Implemented**
- YouTube API client setup (`lib/youtube.ts`)
- OAuth 2.0 authentication structure
- Upload function signature
- Type definitions

### ❌ **Not Implemented** (Requires Work)
- **Video generation** (images + audio → MP4 via ffmpeg)
- **OAuth flow** (user authorization callback)
- **Chunked upload** (for large video files)
- **Progress tracking** (upload percentage)

---

## Implementation Steps

### **Phase 1: OAuth Setup** (1-2 hours)

#### 1.1 Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create new project: "AiCan Read YouTube"
3. Enable APIs:
   - YouTube Data API v3

#### 1.2 Create OAuth 2.0 Credentials

1. Go to **APIs & Services** → **Credentials**
2. Click **Create Credentials** → **OAuth 2.0 Client ID**
3. Application type: **Web application**
4. Add authorized redirect URIs:
   ```
   http://localhost:3000/api/youtube/callback
   https://your-domain.vercel.app/api/youtube/callback
   ```
5. Save **Client ID** and **Client Secret**

#### 1.3 Add Environment Variables

```bash
# .env.local
YOUTUBE_CLIENT_ID=your_client_id_here
YOUTUBE_CLIENT_SECRET=your_client_secret_here
YOUTUBE_REDIRECT_URI=http://localhost:3000/api/youtube/callback
```

---

### **Phase 2: OAuth Flow** (2-3 hours)

#### 2.1 Create Authorization Route

Create `app/api/youtube/auth/route.ts`:

```typescript
import { NextResponse } from 'next/server';
import { getYouTubeClient, getAuthUrl } from '@/lib/youtube';

export async function GET() {
  try {
    const oauth2Client = getYouTubeClient();
    const authUrl = getAuthUrl(oauth2Client);

    return NextResponse.json({ authUrl });
  } catch (error: any) {
    return NextResponse.json(
      { error: error.message },
      { status: 500 }
    );
  }
}
```

#### 2.2 Create Callback Route

Create `app/api/youtube/callback/route.ts`:

```typescript
import { NextRequest, NextResponse } from 'next/server';
import { getYouTubeClient, getTokens } from '@/lib/youtube';

export async function GET(req: NextRequest) {
  const searchParams = req.nextUrl.searchParams;
  const code = searchParams.get('code');

  if (!code) {
    return NextResponse.json(
      { error: 'No authorization code provided' },
      { status: 400 }
    );
  }

  try {
    const oauth2Client = getYouTubeClient();
    const tokens = await getTokens(oauth2Client, code);

    // TODO: Save tokens securely (database or encrypted cookie)
    // For development, you can log refresh_token and add to .env.local
    console.log('Refresh Token:', tokens.refresh_token);

    return NextResponse.json({
      success: true,
      message: 'Authorization successful! Add refresh_token to .env.local'
    });
  } catch (error: any) {
    return NextResponse.json(
      { error: error.message },
      { status: 500 }
    );
  }
}
```

---

### **Phase 3: Video Generation** (8-12 hours) ⚠️ **COMPLEX**

This is the most complex part requiring ffmpeg integration.

#### 3.1 Install ffmpeg

**For Vercel**:
```bash
# Add to package.json
"dependencies": {
  "@ffmpeg-installer/ffmpeg": "^1.1.0"
}
```

**For Local Development**:
```bash
# macOS
brew install ffmpeg

# Linux (Ubuntu/Debian)
apt-get install ffmpeg

# Verify
ffmpeg -version
```

#### 3.2 Create Video Generator

Create `lib/videoGenerator.ts`:

```typescript
import ffmpeg from 'fluent-ffmpeg';
import { OpenStoryManifest } from './types';
import fs from 'fs/promises';
import path from 'path';
import { tmpdir } from 'os';

export async function generateVideo(manifest: OpenStoryManifest): Promise<string> {
  const tempDir = await fs.mkdtemp(path.join(tmpdir(), 'aican-story-'));

  try {
    // 1. Save all images to temp directory
    for (let i = 0; i < manifest.slides.length; i++) {
      const slide = manifest.slides[i];

      // Extract base64 data from data URI
      const imageData = slide.image?.split(',')[1];
      if (!imageData) continue;

      const imagePath = path.join(tempDir, `slide-${i}.png`);
      await fs.writeFile(imagePath, Buffer.from(imageData, 'base64'));
    }

    // 2. Create ffmpeg concat file
    const concatFilePath = path.join(tempDir, 'concat.txt');
    const concatContent = manifest.slides
      .map((slide, i) => {
        const duration = slide.durationSec || 4.0;
        return `file 'slide-${i}.png'\nduration ${duration}`;
      })
      .join('\n');

    await fs.writeFile(concatFilePath, concatContent);

    // 3. Generate video
    const outputPath = path.join(tempDir, 'output.mp4');

    await new Promise<void>((resolve, reject) => {
      ffmpeg()
        .input(concatFilePath)
        .inputOptions(['-f concat', '-safe 0'])
        .outputOptions([
          '-vf scale=1920:1080',  // HD resolution
          '-c:v libx264',
          '-pix_fmt yuv420p',
          '-r 30',
          '-movflags +faststart'
        ])
        .output(outputPath)
        .on('end', () => resolve())
        .on('error', (err) => reject(err))
        .run();
    });

    return outputPath;

  } catch (error) {
    // Clean up temp directory on error
    await fs.rm(tempDir, { recursive: true, force: true });
    throw error;
  }
}
```

---

### **Phase 4: Upload Implementation** (2-3 hours)

Update `lib/youtube.ts`:

```typescript
import fs from 'fs';
import { generateVideo } from './videoGenerator';

export async function uploadStoryToYouTube(
  manifest: OpenStoryManifest,
  config: YouTubeUploadConfig
): Promise<{ videoId: string; url: string }> {
  const oauth2Client = getYouTubeClient();
  const youtube = google.youtube({ version: 'v3', auth: oauth2Client });

  // 1. Generate video file
  console.log('Generating video...');
  const videoPath = await generateVideo(manifest);

  try {
    // 2. Upload to YouTube
    console.log('Uploading to YouTube...');
    const res = await youtube.videos.insert({
      part: ['snippet', 'status'],
      requestBody: {
        snippet: {
          title: config.title,
          description: config.description,
          tags: config.tags || ['AI', 'Storybook', 'Children', 'Education'],
          categoryId: config.categoryId || '27',  // Education
        },
        status: {
          privacyStatus: config.privacyStatus || 'unlisted',
        },
      },
      media: {
        body: fs.createReadStream(videoPath),
      },
    });

    const videoId = res.data.id!;

    // 3. Clean up temp file
    await fs.promises.unlink(videoPath);
    const tempDir = path.dirname(videoPath);
    await fs.promises.rm(tempDir, { recursive: true, force: true });

    return {
      videoId,
      url: `https://www.youtube.com/watch?v=${videoId}`,
    };

  } catch (error) {
    // Clean up on error
    await fs.promises.unlink(videoPath).catch(() => {});
    throw error;
  }
}
```

---

### **Phase 5: API Route** (1 hour)

Create `app/api/youtube/upload/route.ts`:

```typescript
import { NextRequest, NextResponse } from 'next/server';
import { uploadStoryToYouTube } from '@/lib/youtube';
import type { OpenStoryManifest } from '@/lib/types';

export const maxDuration = 300;  // 5 minutes for video generation + upload

export async function POST(req: NextRequest) {
  try {
    const { manifest, title, description, tags } = await req.json();

    if (!manifest || !title) {
      return NextResponse.json(
        { error: 'Missing required fields: manifest, title' },
        { status: 400 }
      );
    }

    const result = await uploadStoryToYouTube(manifest as OpenStoryManifest, {
      title,
      description: description || `${title} - Generated by AiCan Read`,
      tags: tags || ['AI', 'Storybook', 'Education'],
      categoryId: '27',
      privacyStatus: 'unlisted'
    });

    return NextResponse.json(result);

  } catch (error: any) {
    console.error('[YouTube Upload Error]', error);
    return NextResponse.json(
      { error: error.message },
      { status: 500 }
    );
  }
}
```

---

### **Phase 6: UI Integration** (2-3 hours)

Add YouTube upload button to `components/StoryViewer.tsx`:

```typescript
const [uploading, setUploading] = useState(false);
const [youtubeUrl, setYoutubeUrl] = useState<string | null>(null);

async function handleYouTubeUpload() {
  if (!confirm('Upload this story to YouTube?')) return;

  setUploading(true);
  try {
    const res = await fetch('/api/youtube/upload', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({
        manifest,
        title: manifest.title,
        description: `${manifest.title} - An AI-generated children's storybook`,
        tags: ['AI', 'Storybook', 'Education', 'Children']
      })
    });

    if (!res.ok) throw new Error(await res.text());

    const { url } = await res.json();
    setYoutubeUrl(url);
    alert(`Uploaded successfully! ${url}`);

  } catch (error: any) {
    alert(`Upload failed: ${error.message}`);
  } finally {
    setUploading(false);
  }
}

// Add button to UI
<button
  onClick={handleYouTubeUpload}
  disabled={uploading}
  className="px-4 py-2 rounded bg-red-600 text-white"
>
  {uploading ? 'Uploading...' : 'Upload to YouTube'}
</button>
```

---

## Estimated Implementation Time

| Phase | Time | Complexity |
|-------|------|-----------|
| 1. OAuth Setup | 1-2 hours | Easy |
| 2. OAuth Flow | 2-3 hours | Medium |
| 3. Video Generation | 8-12 hours | **Hard** |
| 4. Upload Implementation | 2-3 hours | Medium |
| 5. API Route | 1 hour | Easy |
| 6. UI Integration | 2-3 hours | Medium |
| **Total** | **16-24 hours** | - |

---

## Alternative Approaches

### **Option A: Client-Side Video Generation**
- Use `ffmpeg.wasm` in browser
- Slower but no server resources needed
- Larger bundle size (~30MB)

### **Option B: Use Video Generation Service**
- Services: Cloudinary, Mux, AWS MediaConvert
- Pay per video
- No ffmpeg setup needed

### **Option C: Pre-rendered Videos**
- Generate videos on-demand
- Store in cloud storage (S3, Cloud Storage)
- Upload to YouTube in batch

---

## Testing Checklist

- [ ] OAuth flow completes successfully
- [ ] Refresh token saved
- [ ] Video generation produces valid MP4
- [ ] Video plays in media player
- [ ] Upload completes without errors
- [ ] Video appears in YouTube account
- [ ] Video metadata correct (title, description, tags)
- [ ] Video privacy set correctly

---

## Deployment Considerations

### **Vercel Limitations**
- ⚠️ **Serverless functions timeout**: Max 300 seconds (5 minutes)
- ⚠️ **Ephemeral filesystem**: No persistent /tmp
- ⚠️ **Memory limit**: 1024 MB on Pro plan

### **Recommended Alternatives for Production**
1. **Background jobs** (Vercel Cron + Queue)
2. **Separate video service** (dedicated server with ffmpeg)
3. **Cloud Functions** (Google Cloud Functions, AWS Lambda with EFS)

---

## Next Steps

1. **Immediate**: Add OAuth setup instructions to README
2. **Short-term**: Implement video generation
3. **Long-term**: Add progress tracking & queue system

---

**Status**: Placeholder implementation complete
**Next Milestone**: Video generation (Phase 3)
**Blocker**: Requires ffmpeg setup + testing environment
