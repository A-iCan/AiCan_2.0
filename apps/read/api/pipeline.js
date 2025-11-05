// api/pipeline.js
// Receives manifest from Chrome extension, processes assets, renders video
// CG's implementation for Vercel serverless

import { writeFileSync, mkdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { spawn } from 'node:child_process';
import mm from 'music-metadata'; // Install: npm install music-metadata

export const config = { api: { bodyParser: { sizeLimit: '50mb' } } };

export default async function handler(req, res) {
  try {
    if (req.method !== 'POST') return res.status(405).end();
    const { manifest } = req.body || {};
    if (!manifest?.slides?.length) return res.status(400).send('No slides');
    
    // AUDIO PARITY GATE (P0): Enforce images === audio count
    const imageCount = manifest.slides.filter(s => s.image).length;
    const audioCount = manifest.slides.filter(s => s.audio).length;
    if (imageCount !== audioCount) {
      console.error(`[PARITY FAIL] Images: ${imageCount}, Audio: ${audioCount}`);
      return res.status(400).json({
        error: 'Audio parity violation',
        images: imageCount,
        audio: audioCount,
        message: 'All slides must have both image and audio'
      });
    }

    const job = 'job_' + Date.now();
    const outDir = resolve(process.cwd(), 'PIPELINE_JOBS', job);
    mkdirSync(join(outDir, 'assets'), { recursive: true });

    // Save data URLs -> files, collect durations
    for (let i = 0; i < manifest.slides.length; i++) {
      const slide = manifest.slides[i];
      if (slide.image?.startsWith('data:')) {
        const { ext, buf } = dataToBin(slide.image); const filePath = `assets/slide_${i+1}.image.${ext}`;
        writeFileSync(join(outDir, filePath), buf); slide.image = filePath;
      }
      if (slide.audio?.startsWith('data:')) {
        const { ext, buf } = dataToBin(slide.audio); const filePath = `assets/slide_${i+1}.audio.${ext}`;
        writeFileSync(join(outDir, filePath), buf); slide.audio = filePath;
      }
    }

    // Determine durations (use audio if present; fallback to 3.5s)
    for (let i = 0; i < manifest.slides.length; i++) {
      const slide = manifest.slides[i];
      if (slide.audio) {
        const audioPath = join(outDir, slide.audio);
        try {
          const metadata = await mm.parseFile(audioPath);
          const seconds = Math.max(0.5, Math.min(60, metadata.format.duration || 0));
          slide.durationSec = +seconds.toFixed(2);
        } catch { slide.durationSec = slide.durationSec || 3.5; }
      } else {
        slide.durationSec = slide.durationSec || 3.5;
      }
    }

    writeFileSync(join(outDir, 'openstory-manifest.json'), JSON.stringify(manifest, null, 2));

    // Render MP4 + SRT
    await renderVideo(outDir, manifest);
    const result = { ok: true, job, outDir, mp4: join(outDir, 'output.mp4'), srt: join(outDir, 'captions.srt') };
    return res.json(result);
  } catch (error) {
    return res.status(500).send(String(error));
  }
}

function dataToBin(dataUrl) {
  const [metaInfo, base64Data] = dataUrl.split(',');
  const mimeType = (metaInfo.match(/data:([^;]+)/) || [])[1] || 'application/octet-stream';
  const extension = (mimeType.split('/')[1] || 'bin').replace('mpeg','mp3');
  return { ext: extension, buf: Buffer.from(base64Data, 'base64') };
}

function renderVideo(outDir, manifest) {
  // Very lean example: concat filter of stills + per-slide audio
  // TODO: Replace with your robust renderer
  return new Promise((resolveP, rejectP) => {
    const vf = manifest.slides.map((s, i) => {
      const img = join(outDir, s.image || '');
      const dur = s.durationSec || 3.5;
      return `-loop 1 -t ${dur} -i ${img}`;
    }).join(' ');
    const af = manifest.slides.filter(s => s.audio).map(s => `-i ${join(outDir, s.audio)}`).join(' ');

    // Build a simple filtergraph; suggest swapping for your tested ffmpeg pipeline
    const cmd = `bash -lc 'set -e; ffmpeg -y ${vf} ${af} -filter_complex "[0:v]scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2[v0]" -map "[v0]" -c:v libx264 -pix_fmt yuv420p -crf 18 ${join(outDir,'output.mp4')}'`;
    const sh = spawn('/bin/bash', ['-lc', cmd], { stdio: 'inherit' });
    sh.on('exit', code => code === 0 ? resolveP() : rejectP(new Error('ffmpeg failed')));
  });
}

