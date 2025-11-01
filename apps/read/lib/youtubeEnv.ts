// apps/read/lib/youtubeEnv.ts
// Dual environment family reader (YOUTUBE_* + YT_*)
// Correlation ID: CORR-20251030-yt-01

let warned = false;

function pick(a: string, b: string): string | undefined {
  const v = process.env[a] || process.env[b];
  if (!v && !warned) {
    console.warn(`[yt-env] missing ${a}/${b}`);
    warned = true;
  }
  return v;
}

// Support both YOUTUBE_* (original) and YT_* (new convention)
export const YT_CLIENT_ID = pick('YOUTUBE_CLIENT_ID', 'YT_CLIENT_ID');
export const YT_CLIENT_SECRET = pick('YOUTUBE_CLIENT_SECRET', 'YT_CLIENT_SECRET');
export const YT_REFRESH_TOKEN = pick('YOUTUBE_REFRESH_TOKEN', 'YT_REFRESH_TOKEN');
export const RENDER_SERVICE_URL = process.env.RENDER_SERVICE_URL || '';

// Log active convention (once)
if (typeof window === 'undefined' && !process.env.__YT_CONVENTION_LOGGED) {
  const convention = process.env.YOUTUBE_CLIENT_ID ? 'YOUTUBE_*' : 'YT_*';
  console.log(`[yt-env] Using ${convention} convention`);
  process.env.__YT_CONVENTION_LOGGED = '1';
}

