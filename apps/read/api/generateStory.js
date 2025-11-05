// api/generateStory.js
const ALLOW_ORIGIN = '*'; // or lock to "https://gemini.google.com"

// Simple rate limiting (in-memory, resets on function restart)
const rateLimit = new Map();
const RATE_LIMIT_WINDOW = 60 * 1000; // 1 minute
const RATE_LIMIT_MAX = 10; // 10 requests per minute per IP

function checkRateLimit(ip) {
  const now = Date.now();
  const windowStart = now - RATE_LIMIT_WINDOW;
  
  // Clean old entries
  for (const [key, timestamp] of rateLimit.entries()) {
    if (timestamp < windowStart) {
      rateLimit.delete(key);
    }
  }
  
  // Check current IP
  const ipRequests = Array.from(rateLimit.entries())
    .filter(([key, timestamp]) => key.startsWith(ip) && timestamp > windowStart)
    .length;
    
  if (ipRequests >= RATE_LIMIT_MAX) {
    return false;
  }
  
  // Add current request
  rateLimit.set(`${ip}-${now}`, now);
  return true;
}

export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', ALLOW_ORIGIN);
  res.setHeader('Access-Control-Allow-Methods', 'POST,OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  if (req.method === 'OPTIONS') return res.status(204).end();

  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  if (req.method !== 'POST') return res.status(405).json({ error: 'Method not allowed' });

  // Rate limiting check
  const clientIP = req.headers['x-forwarded-for'] || req.connection?.remoteAddress || 'unknown';
  if (!checkRateLimit(clientIP)) {
    return res.status(429).json({ error: 'Rate limit exceeded. Please try again later.' });
  }

  try {
    const { prompt, storyLength = 5, voice = 'Kore' } = (req.body || {});
    if (!process.env.GEMINI_API_KEY) {
      return res.status(500).json({ error: 'GEMINI_API_KEY is not set' });
    }
    if (!prompt) return res.status(400).json({ error: 'Missing prompt' });

    // Optimized prompt for faster generation
    const optimizedPrompt = `Write a brief ${storyLength}-page children's story about: ${prompt}

Format your response as a simple list:
TITLE: [Story Title]

PAGE 1:
[2-3 sentences for page 1]

PAGE 2:
[2-3 sentences for page 2]

(continue for ${storyLength} pages)

Keep it simple and concise. Each page should be exactly 2-3 sentences.`;

    const url = `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key=${process.env.GEMINI_API_KEY}`;
    const body = {
      contents: [{ role: 'user', parts: [{ text: optimizedPrompt }]}],
      generationConfig: {
        temperature: 0.9,
        maxOutputTokens: 1024, // Reduced for faster response
      }
    };

    // Add timeout protection
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 50000); // 50s timeout

    const response = await fetch(url, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(body),
      signal: controller.signal
    }).catch(err => {
      clearTimeout(timeoutId);
      if (err.name === 'AbortError') {
        throw new Error('Request timeout - story generation took too long');
      }
      throw err;
    });

    clearTimeout(timeoutId);

    const text = await response.text();
    let json;
    try { json = JSON.parse(text); }
    catch { return res.status(502).json({ error: 'Upstream non-JSON', body: text.slice(0, 200) }); }

    if (!response.ok) return res.status(response.status).json(json);

    // Parse Gemini response into frontend-compatible format
    const generatedText = json.candidates?.[0]?.content?.parts?.[0]?.text || '';
    
    // Extract title
    const titleMatch = generatedText.match(/TITLE:\s*(.+?)(?:\n|$)/i);
    const title = titleMatch ? titleMatch[1].trim() : 'Untitled Story';
    
    // Extract pages
    const pageMatches = generatedText.match(/PAGE\s+\d+:\s*(.+?)(?=PAGE\s+\d+:|$)/gis) || [];
    const pages = pageMatches.slice(0, storyLength).map((pageText, idx) => {
      const text = pageText.replace(/PAGE\s+\d+:\s*/i, '').trim();
      return {
        text: text || `Page ${idx + 1} content`,
        imageUrl: null, // TODO: Generate with Imagen API
        audioData: null // TODO: Generate with TTS API
      };
    });

    // Ensure we have the requested number of pages
    while (pages.length < storyLength) {
      pages.push({
        text: `Page ${pages.length + 1} of the story.`,
        imageUrl: null,
        audioData: null
      });
    }

    // Return frontend-compatible response
    return res.status(200).json({ 
      title, 
      pages,
      backgroundAudioData: null // TODO: Generate background music
    });
  } catch (e) {
    return res.status(500).json({ error: String(e?.message || e) });
  }
}