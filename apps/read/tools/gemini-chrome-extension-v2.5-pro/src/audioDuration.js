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
    const duration2 = await this.detectViaFileFormat(audioBlob);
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
  async detectViaFileFormat(blob) {
    // Read first 1MB of file for header inspection
    const arrayBuffer = await blob.slice(0, Math.min(1024 * 1024, blob.size)).arrayBuffer();
    const buffer = new Uint8Array(arrayBuffer);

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

// Export for use in background.js (browser global)
if (typeof window !== 'undefined') {
  window.AudioDurationDetector = AudioDurationDetector;
}
// Export for ES modules
if (typeof self !== 'undefined' && typeof self.AudioDurationDetector === 'undefined') {
  self.AudioDurationDetector = AudioDurationDetector;
}
// Export for Node.js (testing)
if (typeof module !== 'undefined' && module.exports) {
  module.exports = AudioDurationDetector;
}

