// Unit tests for YouTube URL validator

import { describe, it, expect } from '@jest/globals'
import {
  YouTubeURLValidator,
  urlValidator,
  validateYouTubeURL,
  extractVideoId,
  isValidYouTubeURL,
  normalizeYouTubeURL
} from '../lib/url-validator'

describe('YouTube URL Validator', () => {
  describe('YouTubeURLValidator class', () => {
    let validator: YouTubeURLValidator

    beforeEach(() => {
      validator = new YouTubeURLValidator()
    })

    describe('validate method', () => {
      it('should validate standard YouTube watch URLs', () => {
        const testCases = [
          'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
          'https://youtube.com/watch?v=dQw4w9WgXcQ',
          'http://www.youtube.com/watch?v=dQw4w9WgXcQ'
        ]

        testCases.forEach(url => {
          const result = validator.validate(url)
          expect(result.isValid).toBe(true)
          expect(result.videoId).toBe('dQw4w9WgXcQ')
          expect(result.urlType).toBe('watch')
          expect(result.platform).toBe('youtube')
        })
      })

      it('should validate YouTube short URLs', () => {
        const url = 'https://youtu.be/dQw4w9WgXcQ'
        const result = validator.validate(url)

        expect(result.isValid).toBe(true)
        expect(result.videoId).toBe('dQw4w9WgXcQ')
        expect(result.urlType).toBe('share')
        expect(result.platform).toBe('youtube')
      })

      it('should validate YouTube embed URLs', () => {
        const testCases = [
          'https://www.youtube.com/embed/dQw4w9WgXcQ',
          'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ'
        ]

        testCases.forEach(url => {
          const result = validator.validate(url)
          expect(result.isValid).toBe(true)
          expect(result.videoId).toBe('dQw4w9WgXcQ')
          expect(result.urlType).toBe('embed')
        })
      })

      it('should validate YouTube Shorts URLs', () => {
        const url = 'https://www.youtube.com/shorts/dQw4w9WgXcQ'
        const result = validator.validate(url)

        expect(result.isValid).toBe(true)
        expect(result.videoId).toBe('dQw4w9WgXcQ')
        expect(result.urlType).toBe('shorts')
        expect(result.warnings).toContain('YouTube Shorts may have limited audio quality')
      })

      it('should validate YouTube live URLs', () => {
        const url = 'https://www.youtube.com/live/dQw4w9WgXcQ'
        const result = validator.validate(url)

        expect(result.isValid).toBe(true)
        expect(result.videoId).toBe('dQw4w9WgXcQ')
        expect(result.urlType).toBe('live')
        expect(result.warnings).toContain('Live streams cannot be processed - wait for the stream to end')
      })

      it('should validate mobile YouTube URLs', () => {
        const url = 'https://m.youtube.com/watch?v=dQw4w9WgXcQ'
        const result = validator.validate(url)

        expect(result.isValid).toBe(true)
        expect(result.videoId).toBe('dQw4w9WgXcQ')
        expect(result.urlType).toBe('watch')
        expect(result.warnings).toContain('Mobile URL detected - using standard YouTube URL is recommended')
      })

      it('should handle URLs with parameters', () => {
        const url = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=30s&list=PLxyz'
        const result = validator.validate(url)

        expect(result.isValid).toBe(true)
        expect(result.videoId).toBe('dQw4w9WgXcQ')
        expect(result.metadata?.hasTimestamp).toBe(true)
        expect(result.metadata?.timestamp).toBe(30)
        expect(result.metadata?.hasPlaylist).toBe(true)
        expect(result.metadata?.playlistId).toBe('PLxyz')
        expect(result.warnings).toContain('URL contains playlist parameter - only the specific video will be processed')
        expect(result.warnings).toContain('URL contains timestamp - full video will be downloaded')
      })

      it('should reject invalid URLs', () => {
        const invalidUrls = [
          'not-a-url',
          'https://example.com/video',
          'https://vimeo.com/123456789',
          'https://youtube.com/playlist?list=PLxyz',
          'https://youtube.com/channel/UCxyz'
        ]

        invalidUrls.forEach(url => {
          const result = validator.validate(url)
          expect(result.isValid).toBe(false)
          expect(result.error).toBeDefined()
        })
      })

      it('should normalize URLs correctly', () => {
        const testCases = [
          ['https://youtu.be/dQw4w9WgXcQ', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'],
          ['https://www.youtube.com/embed/dQw4w9WgXcQ', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'],
          ['https://m.youtube.com/watch?v=dQw4w9WgXcQ', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ']
        ]

        testCases.forEach(([input, expected]) => {
          const result = validator.validate(input)
          expect(result.normalizedUrl).toBe(expected)
        })
      })
    })

    describe('extractVideoId method', () => {
      it('should extract video ID from various URL formats', () => {
        const testCases = [
          ['https://www.youtube.com/watch?v=dQw4w9WgXcQ', 'dQw4w9WgXcQ'],
          ['https://youtu.be/dQw4w9WgXcQ', 'dQw4w9WgXcQ'],
          ['https://www.youtube.com/embed/dQw4w9WgXcQ', 'dQw4w9WgXcQ'],
          ['https://www.youtube.com/shorts/dQw4w9WgXcQ', 'dQw4w9WgXcQ'],
          ['https://www.youtube.com/live/dQw4w9WgXcQ', 'dQw4w9WgXcQ']
        ]

        testCases.forEach(([url, expectedId]) => {
          expect(validator.extractVideoId(url)).toBe(expectedId)
        })
      })

      it('should return null for invalid URLs', () => {
        const invalidUrls = [
          'https://example.com/video',
          'not-a-url',
          'https://youtube.com/playlist?list=PLxyz'
        ]

        invalidUrls.forEach(url => {
          expect(validator.extractVideoId(url)).toBeNull()
        })
      })
    })

    describe('isValidVideoId method', () => {
      it('should validate correct video ID format', () => {
        const validIds = [
          'dQw4w9WgXcQ',
          'BaW_jenozKc',
          '9bZkp7q19f0',
          '_-agl0pOQfs'
        ]

        validIds.forEach(id => {
          expect(validator.isValidVideoId(id)).toBe(true)
        })
      })

      it('should reject invalid video ID formats', () => {
        const invalidIds = [
          'too-short',
          'way-too-long-for-a-video-id',
          'invalid@chars',
          'INVALIDCHARS',
          ''
        ]

        invalidIds.forEach(id => {
          expect(validator.isValidVideoId(id)).toBe(false)
        })
      })
    })

    describe('isVideoURL method', () => {
      it('should return true for video URLs', () => {
        const videoUrls = [
          'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
          'https://youtu.be/dQw4w9WgXcQ',
          'https://www.youtube.com/embed/dQw4w9WgXcQ',
          'https://www.youtube.com/shorts/dQw4w9WgXcQ'
        ]

        videoUrls.forEach(url => {
          expect(validator.isVideoURL(url)).toBe(true)
        })
      })

      it('should return false for non-video URLs', () => {
        const nonVideoUrls = [
          'https://www.youtube.com/playlist?list=PLxyz',
          'https://www.youtube.com/channel/UCxyz',
          'https://example.com/video',
          'invalid-url'
        ]

        nonVideoUrls.forEach(url => {
          expect(validator.isVideoURL(url)).toBe(false)
        })
      })
    })

    describe('getCleanVideoURL method', () => {
      it('should return clean URLs for valid video URLs', () => {
        const testCases = [
          ['https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=30s', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'],
          ['https://youtu.be/dQw4w9WgXcQ?t=30', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'],
          ['https://www.youtube.com/embed/dQw4w9WgXcQ', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ']
        ]

        testCases.forEach(([input, expected]) => {
          expect(validator.getCleanVideoURL(input)).toBe(expected)
        })
      })

      it('should return null for invalid URLs', () => {
        const invalidUrls = [
          'https://example.com/video',
          'https://youtube.com/playlist?list=PLxyz',
          'invalid-url'
        ]

        invalidUrls.forEach(url => {
          expect(validator.getCleanVideoURL(url)).toBeNull()
        })
      })
    })

    describe('validateBatch method', () => {
      it('should validate multiple URLs', () => {
        const urls = [
          'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
          'https://youtu.be/BaW_jenozKc',
          'invalid-url',
          'https://example.com/video'
        ]

        const results = validator.validateBatch(urls)

        expect(results).toHaveLength(4)
        expect(results[0].isValid).toBe(true)
        expect(results[1].isValid).toBe(true)
        expect(results[2].isValid).toBe(false)
        expect(results[3].isValid).toBe(false)
      })
    })

    describe('getSupportedURLExamples method', () => {
      it('should return examples of supported URL formats', () => {
        const examples = validator.getSupportedURLExamples()

        expect(examples).toHaveProperty('Standard Watch URLs')
        expect(examples).toHaveProperty('Short URLs')
        expect(examples).toHaveProperty('Embed URLs')
        expect(examples).toHaveProperty('Shorts URLs')
        expect(examples).toHaveProperty('Mobile URLs')

        Object.values(examples).forEach(exampleList => {
          expect(Array.isArray(exampleList)).toBe(true)
          expect(exampleList.length).toBeGreaterThan(0)
        })
      })
    })
  })

  describe('Utility functions', () => {
    describe('validateYouTubeURL', () => {
      it('should validate YouTube URLs', () => {
        const result = validateYouTubeURL('https://www.youtube.com/watch?v=dQw4w9WgXcQ')
        
        expect(result.isValid).toBe(true)
        expect(result.videoId).toBe('dQw4w9WgXcQ')
      })
    })

    describe('extractVideoId', () => {
      it('should extract video IDs', () => {
        expect(extractVideoId('https://www.youtube.com/watch?v=dQw4w9WgXcQ')).toBe('dQw4w9WgXcQ')
        expect(extractVideoId('invalid-url')).toBeNull()
      })
    })

    describe('isValidYouTubeURL', () => {
      it('should check URL validity', () => {
        expect(isValidYouTubeURL('https://www.youtube.com/watch?v=dQw4w9WgXcQ')).toBe(true)
        expect(isValidYouTubeURL('invalid-url')).toBe(false)
      })
    })

    describe('normalizeYouTubeURL', () => {
      it('should normalize URLs', () => {
        expect(normalizeYouTubeURL('https://youtu.be/dQw4w9WgXcQ')).toBe('https://www.youtube.com/watch?v=dQw4w9WgXcQ')
        expect(normalizeYouTubeURL('invalid-url')).toBeNull()
      })
    })
  })

  describe('Edge cases and special scenarios', () => {
    it('should handle international YouTube domains', () => {
      const internationalUrls = [
        'https://youtube.co.uk/watch?v=dQw4w9WgXcQ',
        'https://youtube.de/watch?v=dQw4w9WgXcQ',
        'https://youtube.fr/watch?v=dQw4w9WgXcQ'
      ]

      internationalUrls.forEach(url => {
        const result = validateYouTubeURL(url)
        expect(result.isValid).toBe(true)
        expect(result.videoId).toBe('dQw4w9WgXcQ')
      })
    })

    it('should handle gaming and music YouTube URLs', () => {
      const specialUrls = [
        'https://gaming.youtube.com/watch?v=dQw4w9WgXcQ',
        'https://music.youtube.com/watch?v=dQw4w9WgXcQ'
      ]

      specialUrls.forEach(url => {
        const result = validateYouTubeURL(url)
        expect(result.isValid).toBe(true)
        expect(result.videoId).toBe('dQw4w9WgXcQ')
      })
    })

    it('should parse various timestamp formats', () => {
      const timestampUrls = [
        ['https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=30s', 30],
        ['https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=1m30s', 90],
        ['https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=1h2m3s', 3723],
        ['https://youtu.be/dQw4w9WgXcQ?t=45', 45]
      ]

      timestampUrls.forEach(([url, expectedTime]) => {
        const result = validateYouTubeURL(url)
        expect(result.metadata?.timestamp).toBe(expectedTime)
      })
    })

    it('should handle complex URLs with multiple parameters', () => {
      const complexUrl = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PLxyz&index=1&t=30s&feature=youtu.be'
      const result = validateYouTubeURL(complexUrl)

      expect(result.isValid).toBe(true)
      expect(result.videoId).toBe('dQw4w9WgXcQ')
      expect(result.metadata?.hasPlaylist).toBe(true)
      expect(result.metadata?.hasTimestamp).toBe(true)
      expect(result.warnings?.length).toBeGreaterThan(0)
    })

    it('should handle URLs with unusual but valid video IDs', () => {
      const unusualVideoIds = [
        'a1b2c3d4e5f',  // All alphanumeric
        '___________',  // All underscores
        '-----------',  // All dashes
        'aA1-_bB2cC3'   // Mixed case and symbols
      ]

      unusualVideoIds.forEach(videoId => {
        const url = `https://www.youtube.com/watch?v=${videoId}`
        const result = validateYouTubeURL(url)
        expect(result.isValid).toBe(true)
        expect(result.videoId).toBe(videoId)
      })
    })
  })
})