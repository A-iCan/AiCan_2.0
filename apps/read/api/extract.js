// api/extract.js - Serverless proxy to extractor service
// Per integration audit 2025-10-27

/**
 * Serverless function that proxies to self-hosted Playwright extractor
 * 
 * ENV required:
 * - EXTRACTOR_ENDPOINT: URL to your Playwright extractor service
 *   e.g., http://localhost:3001/api/extract or https://your-extractor.run/api/extract
 * 
 * Why proxy instead of direct Playwright?
 * - Playwright binaries are ~300MB, kill serverless cold starts
 * - Self-hosted extractor gives reliability + control
 * - Serverless stays lean and fast
 */

export default async function handler(req, res) {
  if (req.method !== 'POST') {
    return res.status(405).end('Method Not Allowed');
  }

  try {
    const { url, waitUntil = 'networkidle', zip = false, timeoutMs = 45000, userAgent } = req.body || {};
    
    if (!url) {
      return res.status(400).json({ error: 'Missing url parameter' });
    }

    // Proxy to self-hosted extractor
    const EXTRACTOR_ENDPOINT = process.env.EXTRACTOR_ENDPOINT;
    
    if (!EXTRACTOR_ENDPOINT) {
      return res.status(500).json({ 
        error: 'EXTRACTOR_ENDPOINT not configured',
        hint: 'Set EXTRACTOR_ENDPOINT environment variable to your Playwright extractor service'
      });
    }

    console.log(`[extract] Proxying to: ${EXTRACTOR_ENDPOINT}`);
    console.log(`[extract] Target URL: ${url}`);

    const response = await fetch(EXTRACTOR_ENDPOINT, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ url, waitUntil, timeoutMs, userAgent, zip })
    });

    if (!response.ok) {
      const errorText = await response.text().catch(() => `HTTP ${response.status}`);
      console.error(`[extract] Extractor failed: ${errorText}`);
      return res.status(response.status).json({ 
        error: `Extractor service error: ${errorText}` 
      });
    }

    if (zip) {
      // Return ZIP file
      res.setHeader('Content-Type', 'application/zip');
      res.setHeader('Content-Disposition', 'attachment; filename="reconstruction.zip"');
      const buffer = Buffer.from(await response.arrayBuffer());
      console.log(`[extract] Returning ZIP (${buffer.length} bytes)`);
      return res.send(buffer);
    } else {
      // Return JSON bundle
      const json = await response.json();
      console.log(`[extract] Returning bundle (${json.assets?.length || 0} assets)`);
      return res.json(json);
    }
  } catch (error) {
    console.error('[extract] Error:', error);
    return res.status(500).json({ 
      error: String(error?.message || error),
      stack: process.env.NODE_ENV === 'development' ? error?.stack : undefined
    });
  }
}

