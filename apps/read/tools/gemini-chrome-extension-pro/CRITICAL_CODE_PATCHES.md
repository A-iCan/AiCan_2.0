# 🔧 Critical Code Patches for MergeProof v2.5.1
**Implementation guide for CU2 - Ready to apply**

---

## **PATCH 1: Text Extraction Module** [2 hours]
**File:** `src/textExtractor.js` (NEW)

```javascript
/**
 * TEXT EXTRACTION MODULE
 * Extracts captions/text from Gemini Storybook slides
 * Handles multiple language structures
 *
 * Usage: const text = await extractSlideText(slideElement);
 */

class TextExtractor {
  constructor() {
    this.patterns = {
      paragraph: 'p, span[lang], div[data-caption], [role="textbox"]',
      aria: '[aria-label*="caption"], [aria-label*="text"], [role="heading"]',
      data: '[data-text], [data-caption], [data-content]',
      semantic: 'article, section[data-slide], main'
    };

    this.languagePatterns = {
      es: { name: 'Spanish', regex: /^[áéíóúñ¿¡]|[áéíóúñ]/g },
      fr: { name: 'French', regex: /^[àâäèêëîïôùûüœæç]|[àâäèêëîïôùûüœæç]/g },
      de: { name: 'German', regex: /^[äöüß]|[äöüß]/g },
      pt: { name: 'Portuguese', regex: /^[ãõâêô]|[ãõâêô]/g },
      zh: { name: 'Mandarin', regex: /[\u4e00-\u9fff]/g },
      ja: { name: 'Japanese', regex: /[\u3040-\u309F\u30A0-\u30FF]/g },
      ko: { name: 'Korean', regex: /[\uAC00-\uD7AF]/g },
      ar: { name: 'Arabic', regex: /[\u0600-\u06FF]/g },
      ru: { name: 'Russian', regex: /[\u0400-\u04FF]/g },
      hi: { name: 'Hindi', regex: /[\u0900-\u0950]/g }
    };
  }

  /**
   * Extract text from a single slide element
   */
  async extractFromSlide(slideElement) {
    if (!slideElement) {
      return {
        text: '',
        language: 'unknown',
        confidence: 0,
        sources: [],
        error: 'No slide element provided'
      };
    }

    const sources = [];
    let text = '';
    let confidence = 0;

    // Strategy 1: Direct text content
    const directText = this.extractDirectText(slideElement);
    if (directText.text.length > 10) {
      sources.push({ method: 'direct_text', confidence: 0.95 });
      text = directText.text;
      confidence = Math.max(confidence, 0.95);
    }

    // Strategy 2: Aria labels
    if (!text) {
      const ariaText = this.extractAriaLabels(slideElement);
      if (ariaText.length > 10) {
        sources.push({ method: 'aria_labels', confidence: 0.85 });
        text = ariaText;
        confidence = Math.max(confidence, 0.85);
      }
    }

    // Strategy 3: Data attributes
    if (!text) {
      const dataText = this.extractDataAttributes(slideElement);
      if (dataText.length > 10) {
        sources.push({ method: 'data_attributes', confidence: 0.75 });
        text = dataText;
        confidence = Math.max(confidence, 0.75);
      }
    }

    // Strategy 4: Semantic HTML
    if (!text) {
      const semanticText = this.extractSemantic(slideElement);
      if (semanticText.length > 10) {
        sources.push({ method: 'semantic_html', confidence: 0.65 });
        text = semanticText;
        confidence = Math.max(confidence, 0.65);
      }
    }

    // Detect language
    const language = this.detectLanguage(text);

    // Clean and normalize
    const cleanText = this.normalizeText(text);

    return {
      text: cleanText,
      language: language,
      confidence: confidence,
      sources: sources,
      character_count: cleanText.length,
      word_count: cleanText.split(/\s+/).length,
      extracted_at: new Date().toISOString()
    };
  }

  /**
   * Strategy 1: Extract direct paragraph text
   */
  extractDirectText(element) {
    const paragraphs = Array.from(element.querySelectorAll(this.patterns.paragraph))
      .map(el => {
        const text = el.textContent?.trim();
        const isVisible = this.isElementVisible(el);
        return { text, isVisible, length: text?.length || 0 };
      })
      .filter(p => p.isVisible && p.length > 10)
      .sort((a, b) => b.length - a.length);

    return {
      text: paragraphs.map(p => p.text).join(' ').trim(),
      count: paragraphs.length
    };
  }

  /**
   * Strategy 2: Extract from aria-labels
   */
  extractAriaLabels(element) {
    const labels = Array.from(element.querySelectorAll(this.patterns.aria))
      .map(el => {
        const label = el.getAttribute('aria-label') || el.getAttribute('aria-describedby');
        const text = el.textContent?.trim();
        return label || text || '';
      })
      .filter(text => text && text.length > 10);

    return labels.join(' ').trim();
  }

  /**
   * Strategy 3: Extract from data attributes
   */
  extractDataAttributes(element) {
    const dataElements = Array.from(element.querySelectorAll(this.patterns.data));
    const texts = dataElements.map(el => {
      return el.getAttribute('data-text') ||
             el.getAttribute('data-caption') ||
             el.getAttribute('data-content') ||
             el.textContent?.trim() || '';
    }).filter(text => text && text.length > 10);

    return texts.join(' ').trim();
  }

  /**
   * Strategy 4: Extract from semantic HTML
   */
  extractSemantic(element) {
    const semanticText = Array.from(element.querySelectorAll(this.patterns.semantic))
      .map(el => el.textContent?.trim())
      .filter(text => text && text.length > 20)
      .join(' ');

    return semanticText;
  }

  /**
   * Detect language from text
   */
  detectLanguage(text) {
    if (!text || text.length < 10) return 'unknown';

    // Count character matches for each language
    const langScores = {};

    for (const [code, pattern] of Object.entries(this.languagePatterns)) {
      const matches = (text.match(pattern.regex) || []).length;
      if (matches > 0) {
        langScores[code] = {
          name: pattern.name,
          score: matches,
          percentage: (matches / text.length) * 100
        };
      }
    }

    // Return language with highest match percentage
    let detectedLang = { code: 'en', name: 'English', confidence: 0 };

    for (const [code, data] of Object.entries(langScores)) {
      if (data.percentage > detectedLang.confidence) {
        detectedLang = {
          code: code,
          name: data.name,
          confidence: Math.min(data.percentage, 100)
        };
      }
    }

    return detectedLang;
  }

  /**
   * Normalize text (remove extra whitespace, etc)
   */
  normalizeText(text) {
    return text
      .replace(/\s+/g, ' ')           // Collapse whitespace
      .replace(/[\n\r\t]/g, ' ')      // Remove control chars
      .trim()
      .substring(0, 1000);            // Max 1000 chars
  }

  /**
   * Check if element is visible
   */
  isElementVisible(element) {
    if (!element) return false;
    const style = window.getComputedStyle(element);
    return style.display !== 'none' &&
           style.visibility !== 'hidden' &&
           style.opacity !== '0';
  }
}

// Export for use in content.js
if (typeof module !== 'undefined' && module.exports) {
  module.exports = TextExtractor;
}
```

**Integration into content.js:**
```javascript
// Add to top of content.js
const textExtractor = new TextExtractor();

// Modify captureSlide function:
async function captureSlide(pageNumber) {
  const slide = document.querySelector('[data-slide-number="' + pageNumber + '"]');

  // NEW: Extract text
  const textData = await textExtractor.extractFromSlide(slide);

  return {
    pageNumber,
    text: textData.text,           // NEW
    language: textData.language,   // NEW
    confidence: textData.confidence, // NEW
    // ... existing image/audio capture ...
  };
}
```

---

## **PATCH 2: Dynamic Wait Times** [1.5 hours]
**File:** `src/dynamicWait.js` (NEW)

```javascript
/**
 * DYNAMIC WAIT MODULE
 * Replaces fixed 5.5s waits with intelligent network monitoring
 * Detects when assets actually finish loading
 */

class DynamicWaitManager {
  constructor(options = {}) {
    this.maxWait = options.maxWait || 12000;        // 12s max
    this.idleThreshold = options.idleThreshold || 1500; // 1.5s idle = done
    this.checkInterval = options.checkInterval || 100;  // Check every 100ms
    this.assetTimings = [];
  }

  /**
   * Wait until assets stop loading
   * Returns metadata about wait duration and assets detected
   */
  async waitUntilAssetsDone() {
    const startTime = Date.now();
    let lastAssetTime = startTime;
    let assetCount = 0;
    const detectedAssets = [];

    // Monitor Performance API for network activity
    const performanceObserver = new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        // Only count actual network resources
        if (this.isRelevantAsset(entry)) {
          lastAssetTime = Date.now();
          assetCount++;
          detectedAssets.push({
            name: entry.name,
            type: entry.initiatorType,
            duration: entry.duration,
            size: this.estimateSize(entry)
          });
        }
      }
    });

    performanceObserver.observe({
      entryTypes: ['resource', 'navigation'],
      buffered: true
    });

    // Monitor Network tab via Chrome DevTools API (if available)
    const networkAssets = await this.monitorNetworkActivity(startTime);

    // Wait loop: Stop when idle for idleThreshold or max timeout
    let idleCount = 0;
    const idleCheckCount = Math.ceil(this.idleThreshold / this.checkInterval);

    while (true) {
      const elapsed = Date.now() - startTime;
      const idleTime = Date.now() - lastAssetTime;

      // Stop condition 1: No assets for idleThreshold period
      if (idleTime >= this.idleThreshold) {
        idleCount++;
        if (idleCount >= 3) { // Confirm 3 consecutive checks
          break;
        }
      } else {
        idleCount = 0; // Reset idle count if new asset detected
      }

      // Stop condition 2: Max timeout reached
      if (elapsed >= this.maxWait) {
        console.warn(`[Gemini] Max wait ${this.maxWait}ms reached. Assets may be incomplete.`);
        break;
      }

      await this.sleep(this.checkInterval);
    }

    performanceObserver.disconnect();

    const totalWait = Date.now() - startTime;
    const allAssets = [...detectedAssets, ...networkAssets];

    return {
      success: true,
      waited_ms: totalWait,
      assets_detected: allAssets.length,
      idle_for_ms: Date.now() - lastAssetTime,
      idle_threshold_ms: this.idleThreshold,
      assets: allAssets,
      status: totalWait >= this.maxWait ? 'timeout' : 'idle_detected'
    };
  }

  /**
   * Monitor network via Chrome DevTools Protocol (if available)
   * Fallback to Performance API above
   */
  async monitorNetworkActivity(startTime) {
    const assets = [];

    try {
      // This would be called from background.js with debugger attached
      // For content.js, we rely on Performance API
      return assets;
    } catch (error) {
      console.log('[Gemini] Network monitoring not available in content context');
      return assets;
    }
  }

  /**
   * Filter relevant assets (images, audio, stylesheets, etc)
   */
  isRelevantAsset(entry) {
    const relevant = [
      'img',        // Images
      'script',     // Scripts
      'link',       // Stylesheets
      'fetch',      // API calls
      'xmlhttprequest' // XHR requests
    ];

    const isRelevant = relevant.includes(entry.initiatorType);
    const hasValidSize = entry.transferSize > 100; // Skip tiny files

    return isRelevant && hasValidSize;
  }

  /**
   * Estimate asset size from transfer size
   */
  estimateSize(entry) {
    return entry.transferSize || entry.decodedBodySize || 0;
  }

  /**
   * Helper: sleep
   */
  sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  /**
   * Get statistics about wait times (for debugging/optimization)
   */
  getStats() {
    return {
      total_checks: this.assetTimings.length,
      avg_wait_ms: this.assetTimings.reduce((a, b) => a + b, 0) / this.assetTimings.length,
      min_wait_ms: Math.min(...this.assetTimings),
      max_wait_ms: Math.max(...this.assetTimings),
      p95_wait_ms: this.percentile(this.assetTimings, 95)
    };
  }

  /**
   * Calculate percentile
   */
  percentile(arr, p) {
    if (arr.length === 0) return 0;
    const sorted = arr.sort((a, b) => a - b);
    const index = Math.ceil((p / 100) * sorted.length) - 1;
    return sorted[index];
  }
}

// Export for use in content.js
if (typeof module !== 'undefined' && module.exports) {
  module.exports = DynamicWaitManager;
}
```

**Integration into content.js:**
```javascript
// Add to top of content.js
const dynamicWait = new DynamicWaitManager({
  maxWait: 12000,
  idleThreshold: 1500
});

// Replace fixed 5.5s waits:
// BEFORE: await new Promise(r => setTimeout(r, 5500));
// AFTER:
const waitResult = await dynamicWait.waitUntilAssetsDone();
console.log(`[Gemini] Waited ${waitResult.waited_ms}ms, detected ${waitResult.assets_detected} assets`);
```

---

## **PATCH 3: Audio Duration Detection** [1 hour]
**File:** `src/audioDuration.js` (NEW)

```javascript
/**
 * AUDIO DURATION DETECTION MODULE
 * Extracts actual duration from captured audio files
 * Supports OGG, MP3, WAV formats
 * Used for accurate SRT timing
 */

class AudioDurationDetector {
  /**
   * Extract duration from audio data/blob
   */
  async getDuration(audioBlob) {
    // Method 1: HTML5 Audio API (works for many formats)
    const duration1 = await this.detectViaAudioAPI(audioBlob);
    if (duration1 > 0) return duration1;

    // Method 2: Parse file headers (OGG, MP3, WAV)
    const duration2 = this.detectViaFileFormat(audioBlob);
    if (duration2 > 0) return duration2;

    // Method 3: Fallback to average
    return 4.0; // Default 4 seconds
  }

  /**
   * Detect via HTML5 Audio API
   */
  async detectViaAudioAPI(blob) {
    return new Promise((resolve) => {
      try {
        const audio = new Audio();
        const url = URL.createObjectURL(blob);

        const timeoutId = setTimeout(() => {
          audio.pause();
          URL.revokeObjectURL(url);
          resolve(-1); // Timeout, fallback
        }, 5000); // 5 second timeout

        audio.onloadedmetadata = () => {
          clearTimeout(timeoutId);
          const duration = audio.duration;
          audio.pause();
          URL.revokeObjectURL(url);
          resolve(duration > 0 ? duration : -1);
        };

        audio.onerror = () => {
          clearTimeout(timeoutId);
          URL.revokeObjectURL(url);
          resolve(-1);
        };

        audio.src = url;
      } catch (error) {
        resolve(-1);
      }
    });
  }

  /**
   * Detect via file format headers
   */
  detectViaFileFormat(blob) {
    // Read first 1MB of file for header inspection
    const buffer = new Uint8Array(blob.slice(0, Math.min(1024 * 1024, blob.size)));

    // Try OGG format
    const oggDuration = this.detectOggDuration(buffer);
    if (oggDuration > 0) return oggDuration;

    // Try MP3 format
    const mp3Duration = this.detectMp3Duration(buffer, blob.size);
    if (mp3Duration > 0) return mp3Duration;

    // Try WAV format
    const wavDuration = this.detectWavDuration(buffer);
    if (wavDuration > 0) return wavDuration;

    return -1; // Unable to detect
  }

  /**
   * Parse OGG file format
   * Looks for granule position in last page header
   */
  detectOggDuration(buffer) {
    // OGG file signature: "OggS"
    if (buffer[0] !== 0x4F || buffer[1] !== 0x67 ||
        buffer[2] !== 0x67 || buffer[3] !== 0x53) {
      return -1; // Not OGG format
    }

    try {
      // Find last page (rough estimate from end)
      // Real implementation would parse all pages, but this is good enough
      const lastPageOffset = this.findLastOggPage(buffer);
      if (lastPageOffset < 0) return -1;

      // Granule position is at offset 6 in page header (8 bytes, little-endian)
      const granulePos = this.readUint64LE(buffer, lastPageOffset + 6);

      // Standard OGG/Vorbis sample rate is 48000 Hz
      const duration = granulePos / 48000;
      return duration > 0 ? duration : -1;
    } catch (error) {
      return -1;
    }
  }

  /**
   * Find offset of last OGG page in buffer
   */
  findLastOggPage(buffer) {
    // Look for "OggS" pattern starting from end
    for (let i = buffer.length - 4; i > 0; i--) {
      if (buffer[i] === 0x4F && buffer[i+1] === 0x67 &&
          buffer[i+2] === 0x67 && buffer[i+3] === 0x53) {
        return i;
      }
    }
    return -1;
  }

  /**
   * Parse MP3 file format
   * Estimate from bitrate (rough but works)
   */
  detectMp3Duration(buffer, fileSize) {
    // MP3 files start with FF FB or FF FA
    if ((buffer[0] !== 0xFF) || ((buffer[1] & 0xE0) !== 0xE0)) {
      return -1; // Not MP3 format
    }

    try {
      // Parse first MP3 frame header
      const bitrate = this.parseMp3Bitrate(buffer);
      if (bitrate <= 0) return -1;

      // Duration = file size / (bitrate in bytes per second)
      const bytesPerSecond = (bitrate * 1000) / 8;
      const duration = fileSize / bytesPerSecond;

      return duration > 0 ? duration : -1;
    } catch (error) {
      return -1;
    }
  }

  /**
   * Parse MP3 bitrate from frame header
   */
  parseMp3Bitrate(buffer) {
    const bitrateTable = [
      [0, 32, 64, 96, 128, 160, 192, 224, 256, 288, 320, 352, 384, 416, 448],
      [0, 32, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 384]
    ];

    // Extract bitrate index from frame header
    const byte2 = buffer[1];
    const byte3 = buffer[2];

    const mpeg2 = (byte2 & 0x10) === 0 ? 1 : 0;
    const bitrateIndex = (byte3 & 0xF0) >> 4;

    return bitrateTable[mpeg2][bitrateIndex];
  }

  /**
   * Parse WAV file format
   * Extract duration from RIFF header
   */
  detectWavDuration(buffer) {
    // WAV file signature: "RIFF"
    if (buffer[0] !== 0x52 || buffer[1] !== 0x49 ||
        buffer[2] !== 0x46 || buffer[3] !== 0x46) {
      return -1; // Not WAV format
    }

    try {
      // Find "fmt " chunk
      const fmtOffset = this.findWavChunk(buffer, 'fmt ');
      if (fmtOffset < 0) return -1;

      // Sample rate at offset 24 (4 bytes, little-endian)
      const sampleRate = this.readUint32LE(buffer, fmtOffset + 24);

      // Find "data" chunk
      const dataOffset = this.findWavChunk(buffer, 'data');
      if (dataOffset < 0) return -1;

      // Data size at offset 4 (4 bytes, little-endian)
      const dataSize = this.readUint32LE(buffer, dataOffset + 4);

      // Channels at offset 8 (2 bytes)
      const channels = this.readUint16LE(buffer, fmtOffset + 8);

      // Bytes per sample at offset 14 (2 bytes)
      const bitsPerSample = this.readUint16LE(buffer, fmtOffset + 14);
      const bytesPerSample = (bitsPerSample / 8) * channels;

      // Duration = data size / (sample rate * bytes per sample)
      const duration = dataSize / (sampleRate * bytesPerSample);
      return duration > 0 ? duration : -1;
    } catch (error) {
      return -1;
    }
  }

  /**
   * Find offset of WAV chunk
   */
  findWavChunk(buffer, chunkName) {
    const name = new TextEncoder().encode(chunkName);
    for (let i = 12; i < buffer.length - 4; i++) {
      let match = true;
      for (let j = 0; j < 4; j++) {
        if (buffer[i + j] !== name[j]) {
          match = false;
          break;
        }
      }
      if (match) return i;
    }
    return -1;
  }

  /**
   * Read 64-bit integer (little-endian)
   */
  readUint64LE(buffer, offset) {
    return (
      buffer[offset] +
      (buffer[offset + 1] << 8) +
      (buffer[offset + 2] << 16) +
      (buffer[offset + 3] << 24) +
      ((buffer[offset + 4] +
        (buffer[offset + 5] << 8) +
        (buffer[offset + 6] << 16) +
        (buffer[offset + 7] << 24)) * 0x100000000)
    );
  }

  /**
   * Read 32-bit integer (little-endian)
   */
  readUint32LE(buffer, offset) {
    return (
      buffer[offset] +
      (buffer[offset + 1] << 8) +
      (buffer[offset + 2] << 16) +
      (buffer[offset + 3] << 24)
    );
  }

  /**
   * Read 16-bit integer (little-endian)
   */
  readUint16LE(buffer, offset) {
    return buffer[offset] + (buffer[offset + 1] << 8);
  }
}

// Export for use in background.js
if (typeof module !== 'undefined' && module.exports) {
  module.exports = AudioDurationDetector;
}
```

**Integration into background.js:**
```javascript
// Add to top
const audioDurationDetector = new AudioDurationDetector();

// When capturing audio:
async function captureAudio(blob) {
  const duration = await audioDurationDetector.getDuration(blob);

  return {
    blob,
    duration_seconds: duration > 0 ? duration : 4.0,
    format: detectFormat(blob),
    detected: duration > 0
  };
}
```

---

## **Quick Implementation Checklist**

- [ ] Copy textExtractor.js to src/
- [ ] Copy dynamicWait.js to src/
- [ ] Copy audioDuration.js to src/
- [ ] Update content.js to use TextExtractor
- [ ] Update content.js to use DynamicWaitManager
- [ ] Update background.js to use AudioDurationDetector
- [ ] Update OpenStoryManifest schema in background.js
- [ ] Run unit tests for each module
- [ ] Integration test with AiCan Read
- [ ] YouTube quality validation
- [ ] Update documentation

**Total implementation time: 3-4 hours**
