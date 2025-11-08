// File: backend/services/renderService.js
// AX1's implementation: Robust Two-Pass Parallel FFmpeg rendering
// Requires: npm install p-limit

const { execFile } = require('node:child_process');
const { promisify } = require('node:util');
const fs = require('node:fs').promises;
const path = require('node:path');
const pLimit = require('p-limit');
const exf = promisify(execFile);

const RESOLUTION = { w: 1920, h: 1080 };
const CRF = 18; // High quality (Visually near-lossless) for intermediates.
const CONCURRENCY = 4; // Adjust based on available server cores.

/**
 * Main pipeline entry point. Orchestrates validation and rendering.
 */
async function renderPipeline(manifest, assetDir, outputDir) {
    const startTime = Date.now();

    // Pass 0: Server-side validation and duration setting using ffprobe
    await validateAndSetDurations(manifest, assetDir);

    // Pass 1 & 2: Main Rendering
    const result = await renderTwoPassParallel(manifest, assetDir, outputDir);

    // Generate SRT based on validated timings
    const srtPath = path.join(outputDir, 'final_output.srt');
    await generateSRT(manifest, srtPath);
    result.srtPath = srtPath;

    const renderTimeS = (Date.now() - startTime) / 1000;
    result.renderTimeS = renderTimeS;
    result.updatedManifest = manifest; // Return manifest with accurate timings

    return result;
}

/**
 * Uses ffprobe to get precise audio duration in seconds.
 */
async function getAudioDuration(filePath) {
  const { stdout } = await exf('ffprobe', [
    '-v', 'error',
    '-show_entries', 'format=duration',
    '-of', 'default=noprint_wrappers=1:nokey=1',
    filePath
  ]);
  const duration = parseFloat(stdout.trim());
  if (isNaN(duration) || duration <= 0) {
      throw new Error(`Could not determine valid duration for ${filePath}`);
  }
  return duration;
}

/**
 * Iterates manifest, calculates durations via ffprobe, and updates manifest timings.
 */
async function validateAndSetDurations(manifest, assetDir) {
  let cumulativeTimeMs = 0;
  // Execute sequentially to ensure correct cumulative timing calculation
  for (const slide of manifest.slides) {
    const audioPath = path.join(assetDir, slide.audio_ref);
    const durationS = await getAudioDuration(audioPath);
    // Rounding to the nearest millisecond for manifest/SRT timings
    const durationMs = Math.round(durationS * 1000);

    slide.duration_ms = durationMs;
    slide.start_time_ms = cumulativeTimeMs;
    slide.end_time_ms = cumulativeTimeMs + durationMs;

    cumulativeTimeMs += durationMs;
  }
}

/**
 * Renders the OpenStory manifest using the robust Two-Pass Parallel Strategy.
 */
async function renderTwoPassParallel(manifest, assetDir, outputDir) {
    const intermediates = [];
    const concurrencyLimit = pLimit(CONCURRENCY);

    // --- Pass 1: Render Intermediate Segments (Parallel) ---
    const tasks = manifest.slides.map((slide, index) => {
        const imagePath = path.join(assetDir, slide.image_ref);
        const audioPath = path.join(assetDir, slide.audio_ref);
        // Use MPEG Transport Stream (.ts) for robust concatenation
        const outputPath = path.join(outputDir, `intermediate_${String(index).padStart(4, '0')}.ts`);
        intermediates[index] = outputPath;

        // FFmpeg command for Pass 1: Image + Audio -> TS segment
        const args = [
            '-y', // Overwrite output
            '-loop', '1', '-i', imagePath, // Loop the image
            '-i', audioPath,
            '-c:v', 'libx264',
            '-preset', 'fast', // Optimize speed for intermediates
            '-crf', CRF.toString(),
            '-c:a', 'aac', '-b:a', '192k',
            // Scale and Pad to 1080p, ensuring all segments match dimensions.
            '-vf', `scale=${RESOLUTION.w}:${RESOLUTION.h}:force_original_aspect_ratio=decrease,pad=${RESOLUTION.w}:${RESOLUTION.h}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1`,
            '-pix_fmt', 'yuv420p',
            '-shortest', // CRUCIAL (P1 KPI): Ensures video segment duration matches audio duration exactly.
            '-f', 'mpegts',
            outputPath
        ];

        // Wrap the execution in the concurrency limiter
        return concurrencyLimit(() => exf('ffmpeg', args));
    });

    await Promise.all(tasks);

    // --- Pass 2: Concatenate Segments (Serial, Stream Copy) ---
    const concatFilePath = path.join(outputDir, 'concat_list.txt');
    const concatListContent = intermediates.map(p => `file '${path.basename(p)}'`).join('\n');
    await fs.writeFile(concatFilePath, concatListContent);

    const finalVideoPath = path.join(outputDir, 'final_output.mp4');

    // FFmpeg command for Pass 2: Concat TS segments -> MP4
    const argsPass2 = [
        '-y',
        '-f', 'concat', // Use the concat demuxer
        '-safe', '0',   // Necessary when using file paths in the list
        '-i', concatFilePath,
        '-c', 'copy',   // CRUCIAL (P2 KPI): Stream copy, no re-encoding, fast.
        '-bsf:a', 'aac_adtstoasc', // Required when converting MPEG-TS container with AAC audio to MP4 container.
        '-movflags', '+faststart', // Optimize for web playback
        finalVideoPath
    ];

    // Execute Pass 2 within the output directory (important for relative paths in concat file)
    await exf('ffmpeg', argsPass2, { cwd: outputDir });

    console.log('Render complete:', finalVideoPath);
    return { videoPath: finalVideoPath };
}

async function generateSRT(manifest, srtPath) {
    let srtContent = '';

    // Helper to format time in SRT standard HH:MM:SS,mmm (Robust mathematical approach)
    const formatTime = (ms) => {
        const hours = Math.floor(ms / 3600000);
        const minutes = Math.floor((ms % 3600000) / 60000);
        const seconds = Math.floor((ms % 60000) / 1000);
        const milliseconds = ms % 1000;

        return `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')},${String(milliseconds).padStart(3, '0')}`;
    };

    manifest.slides.forEach((slide, index) => {
        // Use the validated timings set during Pass 0
        const startTimeMs = slide.start_time_ms;
        const endTimeMs = slide.end_time_ms;

        if (slide.transcript && slide.transcript.length > 0) {
            srtContent += `${index + 1}\n`;
            srtContent += `${formatTime(startTimeMs)} --> ${formatTime(endTimeMs)}\n`;
            srtContent += `${slide.transcript}\n\n`;
        }
    });
    await fs.writeFile(srtPath, srtContent);
}

module.exports = { renderPipeline };

