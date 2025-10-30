// npm i express node-fetch@2 ffmpeg-static p-limit googleapis
const express = require("express");
const fetch = require("node-fetch");
const { spawn, execFile } = require("child_process");
const { promisify } = require("util");
const fs = require("fs");
const path = require("path");
const os = require("os");
const ffmpegPath = require("ffmpeg-static");
const pLimit = require("p-limit");
const { google } = require("googleapis");

const exf = promisify(execFile);
const app = express();
app.use(express.json({ limit:"50mb" }));

// Optional auth for /render endpoint
app.use((req, res, next) => {
  const required = process.env.RENDER_API_KEY;
  if (!required) return next();
  if (req.path === "/render") {
    const got = req.get("x-render-key");
    if (got !== required) return res.status(401).json({ error:"unauthorized" });
  }
  next();
});

// Health check
app.get("/health", (req, res) => res.json({ ok:true, service:"aican-render", ffmpeg:!!ffmpegPath }));

app.post("/render", async (req, res) => {
  const startTime = Date.now();
  const { manifest, bandit } = req.body || {};
  
  // Accept either OpenStoryManifest or sourceUrl+extractor (legacy)
  if (!manifest && !req.body.sourceUrl) {
    return res.status(400).json({ error:"manifest or sourceUrl required" });
  }

  const work = fs.mkdtempSync(path.join(os.tmpdir(), "aican-"));
  try {
    let storyManifest = manifest;
    
    // Legacy path: extract from sourceUrl
    if (!manifest && req.body.sourceUrl) {
      const { sourceUrl, extractor } = req.body;
      const xr = await fetch(extractor, {
        method:"POST", headers:{ "content-type":"application/json" },
        body: JSON.stringify({ url: sourceUrl })
      });
      if (!xr.ok) throw new Error(`extractor ${xr.status}`);
      const bundle = await xr.json();
      storyManifest = toOpenStoryManifest(bundle);
    }

    // P0 Gate: audio.length === image.length
    if (storyManifest.audio?.length !== storyManifest.image?.length) {
      return res.status(400).json({ 
        error:"P0 gate failed", 
        reason:"audio.length !== image.length",
        audio: storyManifest.audio?.length,
        images: storyManifest.image?.length
      });
    }

    // Download assets to work dir
    const assets = await downloadAssets(storyManifest, work);
    
    // Pass 1: Parallel render of image+audio → .ts segments
    const segs = await renderSegmentsParallel(assets, work);
    
    // Pass 2: Concatenate segments → MP4
    const outMp4 = path.join(work, "output.mp4");
    const outSrt = path.join(work, "captions.srt");
    await concatenateSegments(segs, outMp4);
    
    // Generate SRT from manifest
    fs.writeFileSync(outSrt, buildSrt(storyManifest));

    // P2 Gate: render_time_s ≤ 120 @ 13 slides
    const renderTimeS = (Date.now() - startTime) / 1000;
    
    // Dynamic P2 gate (CG directive: cg-bandit-metadata-20251029-01)
    // Per-slide timing instead of fixed 120s threshold
    const EXPECTED_TIME_PER_SLIDE = 7;   // Baseline from measurements
    const OVERHEAD = 15;                  // Concat/upload prep baseline
    const expected = assets.length * EXPECTED_TIME_PER_SLIDE + OVERHEAD;
    const threshold = expected * 1.2;     // 20% buffer
    
    if (renderTimeS > threshold) {
      console.warn(`P2 gate warning: ${renderTimeS}s > ${threshold}s (expected: ${expected}s for ${assets.length} slides)`);
      // Future: emit metric for monitoring
      // metrics.emit('render_time_exceeded', { slides: assets.length, actual: renderTimeS, expected });
    }

    // YouTube upload with bandit-selected metadata
    const videoId = process.env.YT_OFF ? null : await uploadYouTube(outMp4, outSrt, bandit);

    res.json({ 
      ok:true, 
      videoId, 
      renderTimeS,
      slides: assets.length,
      videoPath: outMp4,
      srtPath: outSrt
    });
  } catch (e) {
    console.error("Render error:", e);
    res.status(500).json({ error:String(e.message||e) });
  } finally {
    // Cleanup temp dir after response
    setTimeout(() => {
      try { fs.rmSync(work, { recursive:true, force:true }); } catch {}
    }, 5000);
  }
});

// Convert bundle to OpenStoryManifest v1
function toOpenStoryManifest(bundle) {
  const cand = bundle.storyCandidate || {};
  return {
    version: "1.0",
    title: cand.title || "AI Story",
    image: (cand.slides||[]).map(s => s.image).filter(Boolean),
    audio: (cand.slides||[]).map(s => s.audio).filter(Boolean),
    transcript: (cand.slides||[]).map(s => s.text||"")
  };
}

// Download assets from URLs to local paths
async function downloadAssets(manifest, workDir) {
  const assets = [];
  for (let i=0; i<manifest.image.length; i++) {
    const imgUrl = manifest.image[i];
    const audUrl = Array.isArray(manifest.audio) ? manifest.audio[i] : null;
    const imgPath = path.join(workDir, `img_${String(i).padStart(4,"0")}.jpg`);
    const audPath = path.join(workDir, `aud_${String(i).padStart(4,"0")}.mp3`);
    
    // Download image
    if (imgUrl.startsWith("data:")) {
      const b64 = imgUrl.split(",")[1];
      fs.writeFileSync(imgPath, Buffer.from(b64, "base64"));
    } else {
      const r = await fetch(imgUrl);
      const buf = await r.buffer();
      fs.writeFileSync(imgPath, buf);
    }
    
    // Download audio
    let finalAudPath = null;
    if (audUrl) {
      if (typeof audUrl === 'string' && audUrl.startsWith("data:")) {
        const b64 = audUrl.split(",")[1];
        fs.writeFileSync(audPath, Buffer.from(b64, "base64"));
        finalAudPath = audPath;
      } else if (typeof audUrl === 'string') {
        const r = await fetch(audUrl);
        const buf = await r.buffer();
        fs.writeFileSync(audPath, buf);
        finalAudPath = audPath;
      }
    }
    
    assets.push({ 
      imagePath: imgPath, 
      audioPath: finalAudPath, 
      transcript: manifest.transcript[i]||""
    });
  }
  return assets;
}

// Parallel rendering with concurrency limit
async function renderSegmentsParallel(assets, workDir) {
  const limit = pLimit(4); // 4 concurrent ffmpeg processes
  const segs = [];
  
  const tasks = assets.map((asset, i) => limit(async () => {
    const segPath = path.join(workDir, `seg_${String(i).padStart(4,"0")}.ts`);
    await ffmpegImageAudioToTs(asset.imagePath, asset.audioPath, segPath);
    segs[i] = segPath;
  }));
  
  await Promise.all(tasks);
  return segs;
}

// Concatenate .ts segments to final MP4
async function concatenateSegments(segments, outputPath) {
  const listPath = outputPath.replace(".mp4", "_concat.txt");
  fs.writeFileSync(listPath, segments.map(s=>`file '${path.basename(s)}'`).join("\n"));
  
  // Check if any segment has audio stream
  let hasAudio = false;
  for (const seg of segments) {
    try {
      const result = await execFile(ffmpegPath, [
        "-v", "error",
        "-select_streams", "a:0",
        "-show_entries", "stream=codec_type",
        "-of", "csv=p=0",
        seg
      ]);
      if (result.stdout && result.stdout.trim()) {
        hasAudio = true;
        break;
      }
    } catch (e) {
      // No audio stream in this segment, continue checking
    }
  }
  
  const args = [
    "-y", "-f", "concat", "-safe", "0", "-i", listPath,
    "-c", "copy",
    ...(hasAudio ? ["-bsf:a", "aac_adtstoasc"] : []),
    "-movflags", "+faststart",
    outputPath
  ];
  
  await exf(ffmpegPath, args, { maxBuffer: 10 * 1024 * 1024 }); // 10MB buffer for stderr
}

function buildSrt(manifest){
  let idx=1, t=0, srt="";
  const transcripts = manifest.transcript || [];
  
  for (let i=0; i<transcripts.length; i++){
    // Use 3.5s default; in production, use ffprobe for exact duration
    const durMs = 3500;
    const start=t, end=t+durMs; t=end;
    srt += `${idx++}\n${ts(start)} --> ${ts(end)}\n${transcripts[i]||""}\n\n`;
  }
  return srt;
}

function ts(ms){ 
  const h=String(Math.floor(ms/3600000)).padStart(2,"0"); 
  const m=String(Math.floor((ms%3600000)/60000)).padStart(2,"0"); 
  const s=String(Math.floor((ms%60000)/1000)).padStart(2,"0"); 
  const mm=String(ms%1000).padStart(3,"0"); 
  return `${h}:${m}:${s},${mm}`;
}

async function ffmpegImageAudioToTs(img, aud, out){
  const vf = `scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1`;
  const args = ["-y", "-loop","1","-i", img, ...(aud?["-i",aud]:[]),
    "-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-vf",vf,
    ...(aud?["-c:a","aac","-b:a","192k","-shortest"]:["-t","3.5"]),
    "-f","mpegts", out];
  await exf(ffmpegPath, args, { maxBuffer: 10 * 1024 * 1024 }); // 10MB buffer for stderr
}

async function uploadYouTube(mp4Path, srtPath, banditMeta){
  // Check YouTube env vars
  // Support both YT_* and YOUTUBE_* env families
  const pick = (a, b) => process.env[a] || process.env[b];
  const YT_CLIENT_ID = pick('YT_CLIENT_ID', 'YOUTUBE_CLIENT_ID');
  const YT_CLIENT_SECRET = pick('YT_CLIENT_SECRET', 'YOUTUBE_CLIENT_SECRET');
  const YT_REFRESH_TOKEN = pick('YT_REFRESH_TOKEN', 'YOUTUBE_REFRESH_TOKEN');
  if (!YT_CLIENT_ID || !YT_CLIENT_SECRET || !YT_REFRESH_TOKEN) {
    console.warn("YouTube credentials not configured; skipping upload");
    return null;
  }

  try {
    // OAuth2 client
    const oauth2Client = new google.auth.OAuth2(YT_CLIENT_ID, YT_CLIENT_SECRET);
    oauth2Client.setCredentials({ refresh_token: YT_REFRESH_TOKEN });
    
    const youtube = google.youtube({ version: 'v3', auth: oauth2Client });
    
    // Use bandit-selected title/description if provided
    const title = banditMeta?.selectedTitle || "AI-Generated Story";
    const description = banditMeta?.selectedDescription || "Created with AiCan pipeline";
    const tags = banditMeta?.tags || ["AI","Story","Gemini"];
    
    // Upload video
    const response = await youtube.videos.insert({
      part: ['snippet', 'status'],
      requestBody: {
        snippet: {
          title,
          description,
          tags,
          categoryId: '22', // People & Blogs
          defaultLanguage: 'en'
        },
        status: {
          privacyStatus: process.env.YT_UPLOAD_PRIVACY || 'private',
          selfDeclaredMadeForKids: false
        }
      },
      media: {
        body: fs.createReadStream(mp4Path)
      }
    });
    
    const videoId = response.data.id;
    console.log(`✅ Uploaded to YouTube: ${videoId}`);
    
    // Upload captions if SRT exists
    if (fs.existsSync(srtPath)) {
      try {
        await youtube.captions.insert({
          part: ['snippet'],
          requestBody: {
            snippet: {
              videoId,
              language: 'en',
              name: 'English captions',
              isDraft: false
            }
          },
          media: {
            mimeType: 'application/x-subrip',
            body: fs.createReadStream(srtPath)
          }
        });
        console.log(`✅ Captions uploaded for ${videoId}`);
      } catch (captionErr) {
        console.warn("Caption upload failed:", captionErr.message);
      }
    }
    
    return videoId;
  } catch (err) {
    console.error("YouTube upload error:", err);
    throw err;
  }
}

const PORT = process.env.PORT || 8080;
app.listen(PORT, ()=> console.log(`Render service on :${PORT}`));

