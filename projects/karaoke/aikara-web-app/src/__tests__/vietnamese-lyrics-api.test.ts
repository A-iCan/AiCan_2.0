// Unit tests for Vietnamese lyrics API

import { describe, it, expect, beforeEach, jest } from '@jest/globals'
import {
  VietnameseLyricsAPI,
  vietnameseLyricsAPI,
  getVietnameseLyrics,
  processVietnameseLyrics,
  detectVietnameseContent,
  type LyricsSearchOptions
} from '../lib/vietnamese-lyrics-api'

describe('Vietnamese Lyrics API', () => {
  describe('VietnameseLyricsAPI class', () => {
    let api: VietnameseLyricsAPI

    beforeEach(() => {
      api = new VietnameseLyricsAPI()
    })

    describe('searchLyrics method', () => {
      it('should return fallback lyrics for demo video ID', async () => {
        const options: LyricsSearchOptions = {
          videoId: 'demo',
          title: 'Test Video',
          dialect: 'north'
        }

        const result = await api.searchLyrics(options)

        expect(result.success).toBe(true)
        expect(result.lyrics).toBeDefined()
        expect(result.lyrics?.videoId).toBe('demo')
        expect(result.lyrics?.title).toBe('Lý Cây Bông')
        expect(result.lyrics?.metadata.language).toBe('vi-VN')
        expect(result.lyrics?.metadata.dialect).toBe('north')
        expect(result.lyrics?.lyrics.length).toBeGreaterThan(0)
      })

      it('should return fallback lyrics for any video ID', async () => {
        const options: LyricsSearchOptions = {
          videoId: 'dQw4w9WgXcQ',
          title: 'Rick Roll',
          dialect: 'south'
        }

        const result = await api.searchLyrics(options)

        expect(result.success).toBe(true)
        expect(result.lyrics).toBeDefined()
        expect(result.processingStats).toBeDefined()
        expect(result.processingStats?.confidence).toBeGreaterThan(0.8)
      })

      it('should include processing statistics', async () => {
        const result = await api.searchLyrics({ videoId: 'test123' })

        expect(result.success).toBe(true)
        expect(result.processingStats).toBeDefined()
        expect(result.processingStats?.syllablesDetected).toBeGreaterThan(0)
        expect(result.processingStats?.tonesMarked).toBeGreaterThan(0)
        expect(result.processingStats?.processingTime).toBeGreaterThan(0)
      })
    })

    describe('processLyricsText method', () => {
      it('should process Vietnamese lyrics text correctly', async () => {
        const text = 'Lý cây bông lý cây bông\nBông bông bông lá bông bông'
        const result = await api.processLyricsText(text, 'test-video', {
          title: 'Test Song',
          dialect: 'north'
        })

        expect(result.success).toBe(true)
        expect(result.lyrics).toBeDefined()
        expect(result.lyrics?.lyrics.length).toBe(2) // Two lines
        expect(result.lyrics?.metadata.syllableCount).toBeGreaterThan(0)
        expect(result.lyrics?.metadata.language).toBe('vi-VN')
      })

      it('should handle empty or invalid text', async () => {
        const result = await api.processLyricsText('', 'test-video')

        expect(result.success).toBe(false)
        expect(result.error).toBeDefined()
      })

      it('should detect Vietnamese tones in syllables', async () => {
        const text = 'Xin chào các bạn'
        const result = await api.processLyricsText(text, 'test-video')

        expect(result.success).toBe(true)
        const syllables = result.lyrics?.lyrics[0]?.syllables || []
        
        // Check that tones are detected
        const tonesDetected = syllables.some(s => s.tone !== 6)
        expect(tonesDetected).toBe(true)
      })

      it('should generate phonetic representations', async () => {
        const text = 'Chào các bạn'
        const result = await api.processLyricsText(text, 'test-video')

        expect(result.success).toBe(true)
        const syllables = result.lyrics?.lyrics[0]?.syllables || []
        
        // Check phonetic mapping
        syllables.forEach(syllable => {
          expect(syllable.phonetic).toBeDefined()
          expect(syllable.phonetic.length).toBeGreaterThan(0)
        })
      })

      it('should include confidence scores', async () => {
        const text = 'Một hai ba bốn năm'
        const result = await api.processLyricsText(text, 'test-video')

        expect(result.success).toBe(true)
        expect(result.lyrics?.lyrics[0]?.confidence).toBeGreaterThan(0)
        
        const syllables = result.lyrics?.lyrics[0]?.syllables || []
        syllables.forEach(syllable => {
          expect(syllable.confidence).toBeGreaterThan(0)
          expect(syllable.confidence).toBeLessThanOrEqual(1)
        })
      })
    })

    describe('validateLyricsQuality method', () => {
      it('should validate good quality lyrics', async () => {
        const result = await api.processLyricsText(
          'Lý cây bông lý cây bông\nBông bông bông lá bông bông\nĐưa tay hái lá bông xanh',
          'test-video'
        )
        
        expect(result.success).toBe(true)
        const validation = api.validateLyricsQuality(result.lyrics!)
        
        expect(validation.isValid).toBe(true)
        expect(validation.issues.length).toBe(0)
      })

      it('should detect low syllable count issues', async () => {
        const result = await api.processLyricsText('Xin chào', 'test-video')
        
        expect(result.success).toBe(true)
        const validation = api.validateLyricsQuality(result.lyrics!)
        
        expect(validation.isValid).toBe(false)
        expect(validation.issues).toContain('Insufficient syllable count for quality karaoke')
      })

      it('should detect timing issues', async () => {
        const result = await api.processLyricsText('Test lyrics', 'test-video')
        
        if (result.success && result.lyrics) {
          // Manually create invalid timing
          result.lyrics.lyrics[0].endTime = result.lyrics.lyrics[0].startTime - 1000
          
          const validation = api.validateLyricsQuality(result.lyrics)
          expect(validation.isValid).toBe(false)
          expect(validation.issues).toContain('Timing inconsistencies detected')
        }
      })
    })

    describe('getAvailableDialects method', () => {
      it('should return available Vietnamese dialects', () => {
        const dialects = api.getAvailableDialects()

        expect(dialects).toHaveLength(3)
        expect(dialects.map(d => d.code)).toContain('north')
        expect(dialects.map(d => d.code)).toContain('central')
        expect(dialects.map(d => d.code)).toContain('south')
        
        dialects.forEach(dialect => {
          expect(dialect.name).toBeDefined()
          expect(dialect.description).toBeDefined()
        })
      })
    })
  })

  describe('Utility functions', () => {
    describe('getVietnameseLyrics', () => {
      it('should get Vietnamese lyrics for video ID', async () => {
        const result = await getVietnameseLyrics('test-video', {
          title: 'Test Song',
          dialect: 'north'
        })

        expect(result.success).toBe(true)
        expect(result.lyrics).toBeDefined()
        expect(result.lyrics?.videoId).toBe('test-video')
      })
    })

    describe('processVietnameseLyrics', () => {
      it('should process Vietnamese lyrics text', async () => {
        const text = 'Quê hương ơi, quê hương ơi'
        const result = await processVietnameseLyrics(text, 'test-video', {
          dialect: 'central'
        })

        expect(result.success).toBe(true)
        expect(result.lyrics?.metadata.dialect).toBe('central')
      })
    })

    describe('detectVietnameseContent', () => {
      it('should detect Vietnamese diacritics', () => {
        const vietnameseTexts = [
          'Xin chào các bạn',
          'Tôi yêu Việt Nam',
          'Hôm nay trời đẹp',
          'Cảm ơn bạn rất nhiều',
          'Đây là tiếng Việt'
        ]

        vietnameseTexts.forEach(text => {
          expect(detectVietnameseContent(text)).toBe(true)
        })
      })

      it('should not detect non-Vietnamese text', () => {
        const nonVietnameseTexts = [
          'Hello world',
          'This is English',
          'Hola como estas',
          'Bonjour mes amis',
          '12345 numbers only'
        ]

        nonVietnameseTexts.forEach(text => {
          expect(detectVietnameseContent(text)).toBe(false)
        })
      })

      it('should handle mixed content', () => {
        const mixedTexts = [
          'Hello xin chào', // Has Vietnamese
          'Test với tiếng Việt', // Has Vietnamese
          'English only text', // No Vietnamese
          'Số điện thoại: 123-456', // Has Vietnamese
        ]

        expect(detectVietnameseContent(mixedTexts[0])).toBe(true)
        expect(detectVietnameseContent(mixedTexts[1])).toBe(true)
        expect(detectVietnameseContent(mixedTexts[2])).toBe(false)
        expect(detectVietnameseContent(mixedTexts[3])).toBe(true)
      })

      it('should handle edge cases', () => {
        expect(detectVietnameseContent('')).toBe(false)
        expect(detectVietnameseContent('   ')).toBe(false)
        expect(detectVietnameseContent('123456')).toBe(false)
        expect(detectVietnameseContent('!@#$%^&*()')).toBe(false)
      })
    })
  })

  describe('Vietnamese text processing', () => {
    describe('Tone detection', () => {
      it('should detect different Vietnamese tones', async () => {
        const toneExamples = [
          'ma', // tone 6 (ngang)
          'má', // tone 2 (sắc)
          'mà', // tone 3 (huyền)
          'mả', // tone 4 (hỏi)
          'mã', // tone 5 (ngã)
          'mạ'  // tone 1 (nặng)
        ]

        for (const example of toneExamples) {
          const result = await processVietnameseLyrics(example, 'test')
          expect(result.success).toBe(true)
          
          const syllable = result.lyrics?.lyrics[0]?.syllables[0]
          expect(syllable?.tone).toBeGreaterThanOrEqual(1)
          expect(syllable?.tone).toBeLessThanOrEqual(6)
        }
      })
    })

    describe('Syllable splitting', () => {
      it('should split Vietnamese text into syllables correctly', async () => {
        const text = 'Tôi yêu Việt Nam'
        const result = await processVietnameseLyrics(text, 'test')

        expect(result.success).toBe(true)
        const syllables = result.lyrics?.lyrics[0]?.syllables || []
        
        expect(syllables.length).toBe(4) // "Tôi", "yêu", "Việt", "Nam"
        expect(syllables.map(s => s.text)).toEqual(['Tôi', 'yêu', 'Việt', 'Nam'])
      })
    })

    describe('Phonetic generation', () => {
      it('should generate phonetic representations for Vietnamese sounds', async () => {
        const commonSounds = [
          'ch', 'gh', 'kh', 'ng', 'nh', 'ph', 'th', 'tr'
        ]

        for (const sound of commonSounds) {
          const result = await processVietnameseLyrics(sound, 'test')
          
          if (result.success) {
            const phonetic = result.lyrics?.lyrics[0]?.syllables[0]?.phonetic
            expect(phonetic).toBeDefined()
            expect(phonetic?.length).toBeGreaterThan(0)
          }
        }
      })
    })
  })

  describe('Integration tests', () => {
    it('should handle complete Vietnamese karaoke workflow', async () => {
      const vietnameseLyrics = `
        Lý cây bông lý cây bông
        Bông bông bông lá bông bông
        Đưa tay hái lá bông xanh
        Về nhà mẹ nấu canh bống bông
      `.trim()

      // Process lyrics
      const result = await processVietnameseLyrics(vietnameseLyrics, 'test-karaoke', {
        title: 'Lý Cây Bông',
        artist: 'Ca dao dân gian',
        dialect: 'north',
        includeTones: true
      })

      expect(result.success).toBe(true)
      expect(result.lyrics?.lyrics.length).toBe(4) // Four lines

      // Validate quality
      const api = new VietnameseLyricsAPI()
      const validation = api.validateLyricsQuality(result.lyrics!)
      
      expect(validation.isValid).toBe(true)
      expect(result.lyrics?.metadata.syllableCount).toBeGreaterThan(15)

      // Check syllable-level data
      result.lyrics?.lyrics.forEach(line => {
        expect(line.syllables.length).toBeGreaterThan(0)
        line.syllables.forEach(syllable => {
          expect(syllable.text).toBeDefined()
          expect(syllable.tone).toBeGreaterThanOrEqual(1)
          expect(syllable.tone).toBeLessThanOrEqual(6)
          expect(syllable.phonetic).toBeDefined()
          expect(syllable.confidence).toBeGreaterThan(0)
        })
      })
    })

    it('should handle edge cases gracefully', async () => {
      const edgeCases = [
        '', // Empty string
        '   ', // Whitespace only
        '123', // Numbers only
        'Hello', // Non-Vietnamese
        'Tôi', // Single syllable
        'A very long line with mixed Vietnamese và English content that should be processed properly'
      ]

      for (const testCase of edgeCases) {
        const result = await processVietnameseLyrics(testCase, 'edge-test')
        
        if (testCase === '' || testCase === '   ') {
          expect(result.success).toBe(false)
        } else {
          // Should not crash, even if quality is low
          expect(result).toBeDefined()
        }
      }
    })
  })

  describe('Performance and reliability', () => {
    it('should process lyrics within reasonable time', async () => {
      const longText = 'Lý cây bông lý cây bông '.repeat(10)
      const startTime = Date.now()
      
      const result = await processVietnameseLyrics(longText, 'perf-test')
      const processingTime = Date.now() - startTime
      
      expect(result.success).toBe(true)
      expect(processingTime).toBeLessThan(5000) // Should complete within 5 seconds
    })

    it('should maintain consistent results', async () => {
      const text = 'Xin chào các bạn'
      
      const results = await Promise.all([
        processVietnameseLyrics(text, 'consistency-1'),
        processVietnameseLyrics(text, 'consistency-2'),
        processVietnameseLyrics(text, 'consistency-3')
      ])

      results.forEach(result => {
        expect(result.success).toBe(true)
      })

      // Results should have consistent structure
      const firstResult = results[0].lyrics
      results.slice(1).forEach(result => {
        expect(result.lyrics?.lyrics.length).toBe(firstResult?.lyrics.length)
        expect(result.lyrics?.metadata.syllableCount).toBe(firstResult?.metadata.syllableCount)
      })
    })
  })
})