import express from 'express';
import path from 'path';
import { fileURLToPath } from 'url';
import { extractBundle, zipBundle } from './extractor.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const PORT = process.env.PORT || 8787;
const app = express();
app.use(express.json({ limit: '5mb' }));

// Enable CORS
app.use((req, res, next) => {
  res.header('Access-Control-Allow-Origin', '*');
  res.header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.header('Access-Control-Allow-Headers', 'Content-Type');
  if (req.method === 'OPTIONS') {
    return res.sendStatus(200);
  }
  next();
});

// Optional: serve the static client when --with-web flag is passed
if (process.argv.includes('--with-web')) {
  const webDir = path.join(__dirname, '..', 'web');
  app.use(express.static(webDir));
  app.get('/', (_, res) => res.sendFile(path.join(webDir, 'index.html')));
}

app.post('/api/extract', async (req, res) => {
  try {
    const { url, waitUntil = 'networkidle', timeoutMs = 45000, userAgent, zip } = req.body || {};
    if (!url || typeof url !== 'string') {
      return res.status(400).json({ error: 'Missing or invalid url' });
    }

    console.log('📡 Extracting:', url);
    const bundle = await extractBundle({ url, waitUntil, timeoutMs, userAgent });

    if (zip) {
      res.setHeader('Content-Type', 'application/zip');
      res.setHeader('Content-Disposition', 'attachment; filename="reconstruction.zip"');
      await zipBundle(bundle, res);
      res.end();
      return;
    }

    res.json(bundle);
  } catch (err) {
    console.error('❌ Error:', err);
    res.status(500).json({ error: String(err?.message || err) });
  }
});

app.listen(PORT, () => {
  console.log(`🚀 Gemini Storybook Reconstructor server listening on http://localhost:${PORT}`);
  if (process.argv.includes('--with-web')) {
    console.log(`   Open http://localhost:${PORT} in your browser`);
  } else {
    console.log(`   To serve web UI: npm run serve:web`);
  }
});

