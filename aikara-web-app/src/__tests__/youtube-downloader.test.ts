// Unit tests for YouTube downloader utility functions

import { describe, it, expect, beforeEach, afterEach, jest } from '@jest/globals'
import {
  extractVideoId,
  isValidYouTubeUrl,
  validateURL,
  generateCacheKey,
  getQualityConfig,
  parseDuration,
  formatBytes,
  calculateETA,
  formatTime,
  fetchVideoMetadata,
  downloadYouTubeAudio,
  StreamingDownloadTracker
} from '../lib/youtube-downloader'

describe('YouTube Downloader Utilities', () => {
  describe('extractVideoId', () => {
    it('should extract video ID from standard YouTube URLs', () => {
      const testCases = [
        ['https://www.youtube.com/watch?v=dQw4w9WgXcQ', 'dQw4w9WgXcQ'],
        ['https://youtube.com/watch?v=dQw4w9WgXcQ', 'dQw4w9WgXcQ'],
        ['https://youtu.be/dQw4w9WgXcQ', 'dQw4w9WgXcQ'],
        ['https://www.youtube.com/embed/dQw4w9WgXcQ', 'dQw4w9WgXcQ'],
        ['https://www.youtube.com/v/dQw4w9WgXcQ', 'dQw4w9WgXcQ']
      ]

      testCases.forEach(([url, expectedId]) => {
        expect(extractVideoId(url)).toBe(expectedId)
      })
    })

    it('should extract video ID from URLs with additional parameters', () => {
      const url = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=30s&list=PLxyz'
      expect(extractVideoId(url)).toBe('dQw4w9WgXcQ')
    })

    it('should extract video ID from shorts URLs', () => {
      const url = 'https://www.youtube.com/shorts/dQw4w9WgXcQ'
      expect(extractVideoId(url)).toBe('dQw4w9WgXcQ')
    })

    it('should extract video ID from mobile URLs', () => {
      const url = 'https://m.youtube.com/watch?v=dQw4w9WgXcQ'
      expect(extractVideoId(url)).toBe('dQw4w9WgXcQ')
    })

    it('should return null for invalid URLs', () => {
      const invalidUrls = [
        'https://example.com/video',
        'not-a-url',
        'https://youtube.com/playlist?list=PLxyz',
        'https://vimeo.com/123456789'
      ]

      invalidUrls.forEach(url => {
        expect(extractVideoId(url)).toBeNull()
      })
    })
  })

  describe('isValidYouTubeUrl', () => {
    it('should return true for valid YouTube video URLs', () => {
      const validUrls = [
        'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
        'https://youtu.be/dQw4w9WgXcQ',
        'https://www.youtube.com/embed/dQw4w9WgXcQ',
        'https://www.youtube.com/shorts/dQw4w9WgXcQ'
      ]

      validUrls.forEach(url => {
        expect(isValidYouTubeUrl(url)).toBe(true)
      })
    })

    it('should return false for invalid URLs', () => {
      const invalidUrls = [
        'https://example.com/video',
        'invalid-url',
        'https://youtube.com/playlist?list=PLxyz',
        'https://youtube.com/channel/UCxyz'
      ]

      invalidUrls.forEach(url => {
        expect(isValidYouTubeUrl(url)).toBe(false)
      })
    })
  })

  describe('validateURL', () => {
    it('should return detailed validation results for valid URLs', () => {
      const url = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
      const result = validateURL(url)

      expect(result.isValid).toBe(true)
      expect(result.videoId).toBe('dQw4w9WgXcQ')
      expect(result.platform).toBe('youtube')
      expect(result.urlType).toBe('watch')
      expect(result.normalizedUrl).toBe(url)
    })

    it('should detect URL warnings', () => {
      const urlWithPlaylist = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PLxyz'
      const result = validateURL(urlWithPlaylist)

      expect(result.isValid).toBe(true)
      expect(result.warnings).toContain('URL contains playlist parameter - only the specific video will be processed')
    })

    it('should return error details for invalid URLs', () => {
      const invalidUrl = 'https://example.com/video'
      const result = validateURL(invalidUrl)

      expect(result.isValid).toBe(false)
      expect(result.error).toBe('Not a YouTube URL')
    })

    it('should detect live stream URLs', () => {
      const liveUrl = 'https://www.youtube.com/live/dQw4w9WgXcQ'
      const result = validateURL(liveUrl)

      expect(result.urlType).toBe('live')
      expect(result.warnings).toContain('Live streams cannot be processed - wait for the stream to end')
    })
  })

  describe('generateCacheKey', () => {
    it('should generate consistent cache keys for same URL and quality', async () => {
      const url = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
      const quality = 'good'

      const key1 = await generateCacheKey(url, quality)
      const key2 = await generateCacheKey(url, quality)

      expect(key1).toBe(key2)
      expect(key1).toMatch(/^yt_[a-f0-9]{16}$/)
    })

    it('should generate different keys for different qualities', async () => {
      const url = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'

      const draftKey = await generateCacheKey(url, 'draft')
      const goodKey = await generateCacheKey(url, 'good')
      const excellentKey = await generateCacheKey(url, 'excellent')

      expect(draftKey).not.toBe(goodKey)
      expect(goodKey).not.toBe(excellentKey)
      expect(draftKey).not.toBe(excellentKey)
    })
  })

  describe('getQualityConfig', () => {
    it('should return correct config for draft quality', () => {
      const config = getQualityConfig('draft')

      expect(config.sampleRate).toBe(44100)
      expect(config.bitDepth).toBe(16)
      expect(config.bitrate).toBe('128k')
      expect(config.audioCodec).toBe('mp3')
    })

    it('should return correct config for good quality', () => {
      const config = getQualityConfig('good')

      expect(config.sampleRate).toBe(44100)
      expect(config.bitDepth).toBe(16)
      expect(config.bitrate).toBe('192k')
      expect(config.audioCodec).toBe('aac')
    })

    it('should return correct config for excellent quality', () => {
      const config = getQualityConfig('excellent')

      expect(config.sampleRate).toBe(48000)
      expect(config.bitDepth).toBe(24)
      expect(config.bitrate).toBe('320k')
      expect(config.audioCodec).toBe('opus')
    })
  })

  describe('parseDuration', () => {
    it('should parse duration strings correctly', () => {
      const testCases = [
        ['1h2m3s', 3723], // 1*3600 + 2*60 + 3
        ['62m3s', 3723],  // 62*60 + 3
        ['123s', 123],
        ['123', 123],
        ['5m', 300],
        ['2h', 7200]
      ]

      testCases.forEach(([duration, expectedSeconds]) => {
        expect(parseDuration(duration)).toBe(expectedSeconds)
      })
    })

    it('should handle malformed duration strings', () => {
      const invalidDurations = ['invalid', '', 'abc']
      
      invalidDurations.forEach(duration => {
        expect(parseDuration(duration)).toBe(0)
      })
    })
  })

  describe('formatBytes', () => {
    it('should format bytes correctly', () => {
      const testCases = [
        [0, '0 Bytes'],
        [1024, '1 KB'],
        [1048576, '1 MB'],
        [1073741824, '1 GB'],
        [1536, '1.5 KB'],
        [2097152, '2 MB']
      ]

      testCases.forEach(([bytes, expected]) => {
        expect(formatBytes(bytes)).toBe(expected)
      })
    })
  })

  describe('calculateETA', () => {
    it('should calculate ETA correctly', () => {
      expect(calculateETA(500, 1000, 100)).toBe(5) // (1000-500)/100 = 5 seconds
      expect(calculateETA(750, 1000, 50)).toBe(5)  // (1000-750)/50 = 5 seconds
      expect(calculateETA(1000, 1000, 100)).toBe(0) // Already complete
    })

    it('should return 0 for invalid inputs', () => {
      expect(calculateETA(500, 1000, 0)).toBe(0) // No speed
      expect(calculateETA(500, 0, 100)).toBe(0)  // No total
    })
  })

  describe('formatTime', () => {
    it('should format time correctly', () => {
      const testCases = [
        [0, '0:00'],
        [30, '0:30'],
        [60, '1:00'],
        [90, '1:30'],
        [3600, '1:00:00'],
        [3661, '1:01:01']
      ]

      testCases.forEach(([seconds, expected]) => {
        expect(formatTime(seconds)).toBe(expected)
      })
    })
  })

  describe('fetchVideoMetadata', () => {
    beforeEach(() => {
      global.fetch = jest.fn()
    })

    afterEach(() => {
      jest.restoreAllMocks()
    })

    it('should fetch metadata successfully', async () => {
      const mockResponse = {
        title: 'Test Video',
        thumbnail_url: 'https://example.com/thumb.jpg',
        author_name: 'Test Author'
      }

      ;(global.fetch as jest.MockedFunction<typeof fetch>).mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse
      } as Response)

      const metadata = await fetchVideoMetadata('dQw4w9WgXcQ')

      expect(metadata).toEqual({
        videoId: 'dQw4w9WgXcQ',
        title: 'Test Video',
        duration: 0,
        thumbnail: 'https://example.com/thumb.jpg',
        artist: 'Test Author',
        uploadDate: undefined
      })
    })

    it('should return fallback metadata on API failure', async () => {
      ;(global.fetch as jest.MockedFunction<typeof fetch>).mockResolvedValueOnce({
        ok: false
      } as Response)

      const metadata = await fetchVideoMetadata('dQw4w9WgXcQ')

      expect(metadata).toEqual({
        videoId: 'dQw4w9WgXcQ',
        title: 'YouTube Video',
        duration: 0,
        thumbnail: 'https://img.youtube.com/vi/dQw4w9WgXcQ/maxresdefault.jpg'
      })
    })

    it('should return null on network error', async () => {
      ;(global.fetch as jest.MockedFunction<typeof fetch>).mockRejectedValueOnce(new Error('Network error'))

      const metadata = await fetchVideoMetadata('dQw4w9WgXcQ')

      expect(metadata).toBeNull()
    })
  })

  describe('downloadYouTubeAudio', () => {
    it('should return error for invalid URL', async () => {
      const result = await downloadYouTubeAudio('invalid-url', { quality: 'good' })

      expect(result.success).toBe(false)
      expect(result.error).toContain('Invalid')
      expect(result.urlValidation?.isValid).toBe(false)
    })

    it('should return success result for valid URL', async () => {
      const result = await downloadYouTubeAudio('https://www.youtube.com/watch?v=dQw4w9WgXcQ', { 
        quality: 'good' 
      })

      expect(result.success).toBe(true)
      expect(result.audioUrl).toContain('/api/youtube-download/stream')
      expect(result.urlValidation?.isValid).toBe(true)
      expect(result.audioMetadata?.sampleRate).toBe(44100)
      expect(result.audioMetadata?.bitrate).toBe('192k')
    })

    it('should include URL validation warnings', async () => {
      const urlWithPlaylist = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PLxyz'
      const result = await downloadYouTubeAudio(urlWithPlaylist, { quality: 'excellent' })

      expect(result.success).toBe(true)
      expect(result.urlValidation?.warnings).toContain('URL contains playlist parameter - only the specific video will be processed')
    })
  })

  describe('StreamingDownloadTracker', () => {
    let tracker: StreamingDownloadTracker
    let mockCallback: jest.MockedFunction<any>

    beforeEach(() => {
      mockCallback = jest.fn()
      tracker = new StreamingDownloadTracker(mockCallback)
    })

    it('should track progress updates', () => {
      tracker.updateProgress(500, 1000)

      expect(mockCallback).toHaveBeenCalledWith({
        percent: 50,
        downloaded: 500,
        total: 1000,
        speed: expect.any(Number),
        eta: expect.any(Number)
      })
    })

    it('should calculate speed correctly', () => {
      // Simulate some time passing
      jest.spyOn(Date, 'now')
        .mockReturnValueOnce(0)  // Constructor
        .mockReturnValueOnce(1000) // updateProgress call (1 second later)

      // Create new tracker with mocked Date.now
      const timedTracker = new StreamingDownloadTracker(mockCallback)
      timedTracker.updateProgress(1000) // 1000 bytes in 1 second = 1000 bytes/sec

      expect(mockCallback).toHaveBeenCalledWith(
        expect.objectContaining({
          speed: 1000
        })
      )
    })

    it('should handle completion', () => {
      tracker.updateProgress(1000, 1000)
      tracker.complete()

      expect(mockCallback).toHaveBeenLastCalledWith({
        percent: 100,
        downloaded: 1000,
        total: 1000,
        speed: 0,
        eta: 0
      })
    })

    it('should work without callback', () => {
      const trackerWithoutCallback = new StreamingDownloadTracker()
      
      expect(() => {
        trackerWithoutCallback.updateProgress(500, 1000)
        trackerWithoutCallback.complete()
      }).not.toThrow()
    })
  })
})