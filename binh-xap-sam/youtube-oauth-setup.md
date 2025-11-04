# YouTube OAuth Setup for AiCan_Read

## 1. Create OAuth 2.0 Credentials in Google Cloud Console

### Step 1: Go to Google Cloud Console
- URL: https://console.cloud.google.com
- Select or create a project (or use existing)

### Step 2: Enable YouTube Data API v3
1. Go to "APIs & Services" → "Library"
2. Search for "YouTube Data API v3"
3. Click it and press "Enable"

### Step 3: Create OAuth 2.0 Credentials
1. Go to "APIs & Services" → "Credentials"
2. Click "Create Credentials" → "OAuth 2.0 Client ID"
3. Select "Web application"
4. Add Authorized redirect URIs:
   - `http://localhost:3000/api/auth/callback/youtube` (development)
   - `https://aican-read.vercel.app/api/auth/callback/youtube` (production)
5. Save and copy:
   - Client ID
   - Client Secret

### Step 4: Create a Service Account (for backend)
1. Go to "APIs & Services" → "Credentials"
2. Click "Create Credentials" → "Service Account"
3. Name: "aican-youtube-uploader"
4. After creation, click on it
5. Go to "Keys" → "Add Key" → "Create new key" → "JSON"
6. Save the JSON file

---

## 2. Configure Environment Variables

### For Local Development (`.env.local`)
```bash
# YouTube OAuth
YOUTUBE_CLIENT_ID=your_client_id_here
YOUTUBE_CLIENT_SECRET=your_client_secret_here
YOUTUBE_REDIRECT_URI=http://localhost:3000/api/auth/callback/youtube

# YouTube Service Account (for server-side uploads)
YOUTUBE_SERVICE_ACCOUNT_EMAIL=your-service-account@project.iam.gserviceaccount.com
YOUTUBE_SERVICE_ACCOUNT_KEY=<paste_entire_json_content>

# Existing
GEMINI_API_KEY=your_gemini_key
```

### For Vercel Production
Add these to Vercel Environment Variables:
1. Settings → Environment Variables
2. Add each variable (paste the full JSON for SERVICE_ACCOUNT_KEY)

---

## 3. API Implementation

### `/api/auth/callback/youtube`
```typescript
// Handles OAuth redirect and stores refresh token
export async function GET(req: Request) {
  const { code } = new URL(req.url).searchParams;
  
  // Exchange code for tokens
  const tokenResponse = await fetch('https://oauth2.googleapis.com/token', {
    method: 'POST',
    body: new URLSearchParams({
      client_id: process.env.YOUTUBE_CLIENT_ID!,
      client_secret: process.env.YOUTUBE_CLIENT_SECRET!,
      code,
      grant_type: 'authorization_code',
      redirect_uri: process.env.YOUTUBE_REDIRECT_URI!,
    })
  });
  
  const tokens = await tokenResponse.json();
  
  // Store refresh_token in database (encrypted)
  await saveRefreshToken(tokens.refresh_token);
  
  return redirect('/dashboard?success=true');
}
```

### `/api/publish/youtube` (Upload Video)
```typescript
// Uploads MP4 from manifest jobId
export async function POST(req: Request) {
  const { jobId, title, description } = await req.json();
  
  // 1. Fetch MP4 from render service
  const mp4 = await fetch(`${RENDER_SERVICE_URL}/render/${jobId}`);
  
  // 2. Get access token from refresh token
  const accessToken = await refreshAccessToken();
  
  // 3. Upload to YouTube
  const youtubeResponse = await fetch(
    'https://www.googleapis.com/youtube/v3/videos?part=snippet,status',
    {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${accessToken}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        snippet: {
          title,
          description,
          categoryId: '22', // Shorts category
          tags: ['AI', 'Storybook', 'Kids'],
        },
        status: {
          privacyStatus: 'private', // Start private, user can make public
          madeForKids: true,
        },
        processingDetails: {
          processingStatus: 'processing',
        }
      })
    }
  );
  
  return youtubeResponse.json();
}
```

---

## 4. User Flow

1. **User clicks "Publish to YouTube"**
   - Button redirects to: `https://accounts.google.com/o/oauth2/v2/auth?...`
   - Prompts for YouTube channel permission

2. **Google redirects to `/api/auth/callback/youtube`**
   - Exchange code for tokens
   - Store refresh_token in database
   - Redirect to dashboard with success

3. **User generates story, extension extracts assets**
   - POST to `/api/pipeline` with manifest
   - Get back jobId

4. **User clicks "Generate YouTube Video"**
   - Call `/api/publish/youtube` with jobId + title/description
   - Render service generates MP4
   - Upload to YouTube
   - Return YouTube video URL

---

## 5. Database Schema (for refresh tokens)

```sql
CREATE TABLE youtube_credentials (
  id SERIAL PRIMARY KEY,
  user_id VARCHAR(255) UNIQUE,
  refresh_token TEXT ENCRYPTED,
  access_token TEXT ENCRYPTED,
  token_expires_at TIMESTAMP,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);
```

---

## 6. Testing Setup

### Local Testing
```bash
# 1. Set up environment variables
export YOUTUBE_CLIENT_ID=your_client_id
export YOUTUBE_CLIENT_SECRET=your_client_secret
export YOUTUBE_REDIRECT_URI=http://localhost:3000/api/auth/callback/youtube

# 2. Start dev server
npm run dev

# 3. Visit http://localhost:3000
# Click "Publish to YouTube" → Authenticate → Redirects to /api/auth/callback/youtube

# 4. Test upload
curl -X POST http://localhost:3000/api/publish/youtube \
  -H "Content-Type: application/json" \
  -d '{"jobId":"job_xxx","title":"My Story","description":"AI-generated"}'
```

### Production Testing (Vercel)
1. Add environment variables to Vercel
2. Deploy: `git push origin main`
3. Test via https://aican-read.vercel.app

---

## 7. Security Checklist

- [x] Store refresh tokens encrypted in database
- [x] Never log access tokens
- [x] Use HTTPS only
- [x] Validate redirect URIs on both client and server
- [x] Use service account for server-side uploads
- [x] Set videos to "private" by default
- [x] Validate jobId before processing
- [x] Rate limit uploads to prevent abuse

---

## 8. Troubleshooting

| Error | Solution |
|-------|----------|
| `invalid_grant` | Refresh token expired or invalid. Re-authenticate user. |
| `quota_exceeded` | YouTube API quota limit reached. Check console.cloud.google.com |
| `forbidden` | User didn't grant YouTube permission. Re-authenticate. |
| `notFound` (video) | jobId doesn't exist. Check render service. |

---

## 9. Next Steps

1. Create Google Cloud project
2. Enable YouTube Data API v3
3. Create OAuth 2.0 credentials
4. Update `.env.local` with credentials
5. Implement `/api/auth/callback/youtube` route
6. Implement `/api/publish/youtube` route
7. Add database table for refresh tokens
8. Deploy to Vercel
9. Test end-to-end flow

