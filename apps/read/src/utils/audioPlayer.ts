/**
 * AudioPlayer Utility
 * Handles base64 audio data → Blob → HTML Audio Element
 *
 * Features:
 * - Play/stop audio with auto-cleanup
 * - End-of-audio callback (for auto-advance on page turn)
 * - Base64 to Blob conversion
 * - Memory-safe blob URL handling
 *
 * Usage:
 * ```typescript
 * const player = new AudioPlayer();
 * await player.play(base64AudioData);
 * player.onEnded(() => console.log('Audio finished'));
 * player.stop();
 * ```
 */

export class AudioPlayer {
  private audio: HTMLAudioElement | null = null;
  private blobUrl: string | null = null;
  private isPlaying: boolean = false;

  /**
   * Play audio from base64-encoded data
   * Automatically cleans up previous playback
   */
  async play(base64Data: string): Promise<void> {
    // Cleanup previous audio
    this.stop();

    try {
      // Convert base64 to Blob
      const blob = this.base64ToBlob(base64Data);
      this.blobUrl = URL.createObjectURL(blob);

      // Create and play audio element
      this.audio = new Audio(this.blobUrl);
      this.isPlaying = true;

      // Log for debugging
      console.log(`🔊 AudioPlayer: Starting playback (${(blob.size / 1024).toFixed(1)}KB)`);

      await this.audio.play();
    } catch (error) {
      console.error('❌ AudioPlayer: Failed to play audio', error);
      this.isPlaying = false;
      throw error;
    }
  }

  /**
   * Stop current playback and cleanup resources
   */
  stop(): void {
    if (this.audio) {
      this.audio.pause();
      this.audio.currentTime = 0;
      this.audio = null;
      console.log('⏹️  AudioPlayer: Stopped');
    }

    if (this.blobUrl) {
      URL.revokeObjectURL(this.blobUrl);
      this.blobUrl = null;
    }

    this.isPlaying = false;
  }

  /**
   * Get current playback status
   */
  getIsPlaying(): boolean {
    return this.isPlaying;
  }

  /**
   * Register callback for when audio finishes playing
   * Used for auto-advance to next page
   */
  onEnded(callback: () => void): void {
    if (this.audio) {
      // Remove previous listeners to prevent duplicates
      this.audio.removeEventListener('ended', callback);
      // Add new listener
      this.audio.addEventListener('ended', () => {
        console.log('🔊 AudioPlayer: Playback ended');
        this.isPlaying = false;
        callback();
      });
    }
  }

  /**
   * Get current playback time (seconds)
   */
  getCurrentTime(): number {
    return this.audio?.currentTime || 0;
  }

  /**
   * Get total duration (seconds)
   */
  getDuration(): number {
    return this.audio?.duration || 0;
  }

  /**
   * Set playback volume (0-1)
   */
  setVolume(volume: number): void {
    if (this.audio) {
      this.audio.volume = Math.max(0, Math.min(1, volume));
    }
  }

  /**
   * Pause current playback (can be resumed)
   */
  pause(): void {
    if (this.audio) {
      this.audio.pause();
      this.isPlaying = false;
      console.log('⏸️  AudioPlayer: Paused');
    }
  }

  /**
   * Resume paused playback
   */
  resume(): void {
    if (this.audio) {
      this.audio.play();
      this.isPlaying = true;
      console.log('▶️  AudioPlayer: Resumed');
    }
  }

  /**
   * Convert base64 string to Blob
   * Handles both data:audio/* URLs and raw base64
   */
  private base64ToBlob(base64Data: string): Blob {
    try {
      // Handle data URL format: "data:audio/mp3;base64,..."
      const parts = base64Data.split(',');
      const mimeMatch = parts[0].match(/:(.*?);/);
      const mimeType = mimeMatch ? mimeMatch[1] : 'audio/mp3';

      // Get the actual base64 string (last part after comma)
      const base64String = parts.length > 1 ? parts[1] : base64Data;

      // Decode base64 to binary string
      const binaryString = atob(base64String);

      // Convert binary string to Uint8Array
      const bytes = new Uint8Array(binaryString.length);
      for (let i = 0; i < binaryString.length; i++) {
        bytes[i] = binaryString.charCodeAt(i);
      }

      // Create and return Blob
      return new Blob([bytes], { type: mimeType });
    } catch (error) {
      console.error('❌ AudioPlayer: Failed to convert base64 to Blob', error);
      // Return empty blob as fallback
      return new Blob([], { type: 'audio/mp3' });
    }
  }
}

// Export singleton instance for convenience
export const audioPlayer = new AudioPlayer();
