// End-to-end tests for complete download-to-karaoke pipeline

import { describe, it, expect, beforeEach, afterEach, jest } from '@jest/globals'
import { NextRequest } from 'next/server'
import { POST as downloadPOST } from '../../app/api/youtube-download/route'
import { POST as processEdgePOST } from '../../app/api/process-edge/route'

// Mock all external dependencies
jest.mock('../../lib/cache-manager', () => ({
  getCachedDownload: jest.fn(() => null),
  setCachedDownload: jest.fn(),
  hasCachedDownload: jest.fn(() => false)
}))

jest.mock('../../lib/download-progress', () => ({
  default: {
    createSession: jest.fn(() => ({
      id: 'e2e-session-123',
      url: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
      quality: 'good',
      startTime: Date.now(),
      lastActivity: Date.now(),
      progress: {
        id: 'e2e-session-123',
        status: 'pending',
        progress: 0,
        speed: 0,
        downloaded: 0,
        total: 0,
        eta: 0,
        stage: 'Initializing...',
        startTime: Date.now()
      }
    })),
    updateProgress: jest.fn(),
    getSession: jest.fn(() => ({
      id: 'e2e-session-123',
      progress: { status: 'completed', progress: 100 }
    })),
    removeSession: jest.fn()
  }
}))

jest.mock('../../lib/resource-manager', () => ({
  default: {
    canProcessRequest: jest.fn(() => ({ allowed: true })),
    registerRequest: jest.fn(() => true),
    unregisterRequest: jest.fn()
  },
  checkResourceAvailability: jest.fn(() => ({ allowed: true })),
  registerDownload: jest.fn(() => true),
  unregisterDownload: jest.fn()
}))

// Mock fetch for external API calls
const mockFetch = jest.fn()
global.fetch = mockFetch

describe('End-to-End: Download to Karaoke Pipeline', () => {
  beforeEach(() => {
    jest.clearAllMocks()
    
    // Default successful response for YouTube metadata API
    mockFetch.mockResolvedValue({
      ok: true,
      json: async () => ({
        title: 'Never Gonna Give You Up',
        duration: 213, // 3:33
        thumbnail: 'https://img.youtube.com/vi/dQw4w9WgXcQ/maxresdefault.jpg',
        uploader: 'Rick Astley',
        artist: 'Rick Astley',
        formats: [{
          acodec: 'opus',
          url: 'https://example.com/audio.webm',
          ext: 'webm',
          filesize: 3 * 1024 * 1024 // 3MB
        }]
      })
    })
  })

  afterEach(() => {
    jest.restoreAllMocks()
  })

  describe('Complete Pipeline Tests', () => {
    it('should process YouTube URL through complete karaoke pipeline', async () => {
      const testUrl = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
      
      // Step 1: Process through edge API (which includes YouTube download)
      const processRequest = new NextRequest('http://localhost:3000/api/process-edge', {
        method: 'POST',
        body: JSON.stringify({
          url: testUrl,
          quality: 'good',
          language: 'en'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const processResponse = await processEdgePOST(processRequest)
      const processData = await processResponse.json()

      // Verify successful processing
      expect(processResponse.status).toBe(200)
      expect(processData.success).toBe(true)
      
      // Verify YouTube metadata integration
      expect(processData.sourceMetadata).toBeDefined()
      expect(processData.sourceMetadata.title).toBe('Never Gonna Give You Up')
      expect(processData.sourceMetadata.artist).toBe('Rick Astley')
      expect(processData.sourceMetadata.audioMetadata).toBeDefined()
      
      // Verify karaoke processing results
      expect(processData.audioUrl).toBeDefined()
      expect(processData.lyrics).toBeDefined()
      expect(processData.timingMarkers).toBeDefined()
      expect(processData.qualityMetrics).toBeDefined()
      
      // Verify quality metrics are realistic
      expect(processData.qualityMetrics.sdr_db).toBeGreaterThan(0)
      expect(processData.qualityMetrics.snr_db).toBeGreaterThan(0)
      expect(processData.qualityMetrics.confidence_score).toBeGreaterThan(0)
      
      // Verify processing details include source info
      expect(processData.processingDetails).toBeDefined()
      expect(processData.processingDetails.original_sample_rate).toBe(44100)
      expect(processData.processingDetails.output_sample_rate).toBe(48000)
    })

    it('should handle Vietnamese language processing', async () => {
      const testUrl = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
      
      const processRequest = new NextRequest('http://localhost:3000/api/process-edge', {
        method: 'POST',
        body: JSON.stringify({
          url: testUrl,
          quality: 'good',
          language: 'vi'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const processResponse = await processEdgePOST(processRequest)
      const processData = await processResponse.json()

      expect(processResponse.status).toBe(200)
      expect(processData.success).toBe(true)
      
      // Verify Vietnamese lyrics are generated
      expect(processData.lyrics).toBeDefined()
      expect(processData.lyrics.length).toBeGreaterThan(0)
      expect(processData.lyrics[0].text).toContain('Người theo hương hoa')
      
      // Verify Vietnamese-specific features
      expect(processData.lyrics[0].highlight_modes.tone_aware).toBe(true)
      expect(processData.lyrics[0].words[0].syllables).toBeDefined()
    })

    it('should handle different quality settings end-to-end', async () => {
      const testUrl = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
      const qualities = ['draft', 'good', 'excellent'] as const
      
      for (const quality of qualities) {
        const processRequest = new NextRequest('http://localhost:3000/api/process-edge', {
          method: 'POST',
          body: JSON.stringify({
            url: testUrl,
            quality,
            language: 'en'
          }),
          headers: {
            'Content-Type': 'application/json'
          }
        })

        const processResponse = await processEdgePOST(processRequest)
        const processData = await processResponse.json()

        expect(processResponse.status).toBe(200)
        expect(processData.success).toBe(true)
        
        // Verify quality-specific metadata
        const audioMetadata = processData.sourceMetadata.audioMetadata
        expect(audioMetadata).toBeDefined()
        
        switch (quality) {
          case 'draft':
            expect(audioMetadata.bitrate).toBe('128k')
            expect(audioMetadata.sampleRate).toBe(44100)
            break
          case 'good':
            expect(audioMetadata.bitrate).toBe('192k')
            expect(audioMetadata.sampleRate).toBe(44100)
            break
          case 'excellent':
            expect(audioMetadata.bitrate).toBe('320k')
            expect(audioMetadata.sampleRate).toBe(48000)
            break
        }
        
        // Verify processing details reflect quality
        expect(processData.processingDetails.method).toBe('demucs_v4')
        expect(processData.processingDetails.bit_depth).toBeGreaterThan(0)
      }
    })

    it('should handle URL validation errors in pipeline', async () => {
      const invalidUrl = 'https://example.com/not-youtube'
      
      const processRequest = new NextRequest('http://localhost:3000/api/process-edge', {
        method: 'POST',
        body: JSON.stringify({
          url: invalidUrl,
          quality: 'good',
          language: 'en'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const processResponse = await processEdgePOST(processRequest)
      const processData = await processResponse.json()

      expect(processResponse.status).toBe(500)
      expect(processData.success).toBe(false)
      expect(processData.error).toContain('YouTube download failed')
    })

    it('should handle live stream URLs in pipeline', async () => {
      const liveUrl = 'https://www.youtube.com/live/dQw4w9WgXcQ'
      
      const processRequest = new NextRequest('http://localhost:3000/api/process-edge', {
        method: 'POST',
        body: JSON.stringify({
          url: liveUrl,
          quality: 'good',
          language: 'en'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const processResponse = await processEdgePOST(processRequest)
      const processData = await processResponse.json()

      expect(processResponse.status).toBe(500)
      expect(processData.success).toBe(false)
      expect(processData.error).toContain('YouTube download failed')
    })

    it('should maintain audio quality through processing pipeline', async () => {
      const testUrl = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
      
      const processRequest = new NextRequest('http://localhost:3000/api/process-edge', {
        method: 'POST',
        body: JSON.stringify({
          url: testUrl,
          quality: 'excellent',
          language: 'en'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const processResponse = await processEdgePOST(processRequest)
      const processData = await processResponse.json()

      expect(processResponse.status).toBe(200)
      expect(processData.success).toBe(true)
      
      // Verify high-quality processing
      const qualityMetrics = processData.qualityMetrics
      expect(qualityMetrics.sdr_db).toBeGreaterThan(8) // Good separation
      expect(qualityMetrics.snr_db).toBeGreaterThan(20) // Low noise
      expect(qualityMetrics.vocal_suppression_db).toBeLessThan(-20) // Good vocal removal
      expect(qualityMetrics.confidence_score).toBeGreaterThan(0.8) // High confidence
      
      // Verify processing maintains quality
      const processingDetails = processData.processingDetails
      expect(processingDetails.output_sample_rate).toBe(48000) // High sample rate
      expect(processingDetails.bit_depth).toBe(24) // High bit depth
      expect(processingDetails.method).toBe('demucs_v4') // Advanced method
    })

    it('should handle edge cases in complete pipeline', async () => {
      // Test with URL that has playlist and timestamp
      const complexUrl = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PLrAXtmRdnEQy8tNLMUthUnHhEg23u-1qn&t=30s'
      
      const processRequest = new NextRequest('http://localhost:3000/api/process-edge', {
        method: 'POST',
        body: JSON.stringify({
          url: complexUrl,
          quality: 'good',
          language: 'en'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const processResponse = await processEdgePOST(processRequest)
      const processData = await processResponse.json()

      expect(processResponse.status).toBe(200)
      expect(processData.success).toBe(true)
      
      // Should process successfully despite complex URL
      expect(processData.sourceMetadata).toBeDefined()
      expect(processData.audioUrl).toBeDefined()
      expect(processData.lyrics).toBeDefined()
    })
  })

  describe('Error Recovery and Fallbacks', () => {
    it('should recover from external API failures', async () => {
      const testUrl = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
      
      // Mock yt-dlp API failure
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 503
      })

      const processRequest = new NextRequest('http://localhost:3000/api/process-edge', {
        method: 'POST',
        body: JSON.stringify({
          url: testUrl,
          quality: 'good',
          language: 'en'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const processResponse = await processEdgePOST(processRequest)
      const processData = await processResponse.json()

      // Should succeed with fallback
      expect(processResponse.status).toBe(200)
      expect(processData.success).toBe(true)
      expect(processData.audioUrl).toBeDefined()
    })

    it('should handle resource constraints gracefully', async () => {
      const testUrl = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
      
      // Mock resource manager to reject requests
      const { checkResourceAvailability } = require('../../lib/resource-manager')
      checkResourceAvailability.mockReturnValueOnce({
        allowed: false,
        reason: 'System overloaded',
        suggestedAction: 'Please try again later'
      })

      const processRequest = new NextRequest('http://localhost:3000/api/process-edge', {
        method: 'POST',
        body: JSON.stringify({
          url: testUrl,
          quality: 'good',
          language: 'en'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const processResponse = await processEdgePOST(processRequest)
      const processData = await processResponse.json()

      expect(processResponse.status).toBe(500)
      expect(processData.success).toBe(false)
      expect(processData.error).toContain('YouTube download failed')
    })

    it('should handle network timeouts in pipeline', async () => {
      const testUrl = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
      
      // Mock fetch to timeout
      mockFetch.mockRejectedValueOnce(new Error('Request timeout'))

      const processRequest = new NextRequest('http://localhost:3000/api/process-edge', {
        method: 'POST',
        body: JSON.stringify({
          url: testUrl,
          quality: 'good',
          language: 'en'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const processResponse = await processEdgePOST(processRequest)
      const processData = await processResponse.json()

      expect(processResponse.status).toBe(500)
      expect(processData.success).toBe(false)
    })
  })

  describe('Performance and Scalability', () => {
    it('should complete processing within reasonable time', async () => {
      const testUrl = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
      const startTime = Date.now()
      
      const processRequest = new NextRequest('http://localhost:3000/api/process-edge', {
        method: 'POST',
        body: JSON.stringify({
          url: testUrl,
          quality: 'good',
          language: 'en'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const processResponse = await processEdgePOST(processRequest)
      const processData = await processResponse.json()
      
      const processingTime = Date.now() - startTime

      expect(processResponse.status).toBe(200)
      expect(processData.success).toBe(true)
      
      // Should complete within reasonable time (allowing for mocks and test overhead)
      expect(processingTime).toBeLessThan(10000) // 10 seconds max
      
      // Verify realistic processing metrics
      expect(processData.processingDetails.processing_time).toBeGreaterThan(0)
      expect(processData.processingDetails.processing_time).toBeLessThan(60) // 1 minute max
    })

    it('should handle concurrent requests appropriately', async () => {
      const testUrl = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
      const concurrentRequests = 3
      
      const requests = Array.from({ length: concurrentRequests }, (_, i) => 
        new NextRequest('http://localhost:3000/api/process-edge', {
          method: 'POST',
          body: JSON.stringify({
            url: `${testUrl}&t=${i}s`, // Slightly different URLs
            quality: 'good',
            language: 'en'
          }),
          headers: {
            'Content-Type': 'application/json'
          }
        })
      )

      // Process all requests concurrently
      const responses = await Promise.all(
        requests.map(request => processEdgePOST(request))
      )

      const results = await Promise.all(
        responses.map(response => response.json())
      )

      // All should succeed (within resource limits)
      results.forEach(result => {
        expect(result.success).toBe(true)
      })
      
      // Verify each has unique session data
      const sessionIds = results.map(r => r.sourceMetadata?.cacheKey).filter(Boolean)
      const uniqueSessions = new Set(sessionIds)
      expect(uniqueSessions.size).toBe(sessionIds.length)
    })
  })

  describe('Data Integrity and Consistency', () => {
    it('should maintain data consistency across pipeline stages', async () => {
      const testUrl = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
      
      const processRequest = new NextRequest('http://localhost:3000/api/process-edge', {
        method: 'POST',
        body: JSON.stringify({
          url: testUrl,
          quality: 'excellent',
          language: 'vi'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const processResponse = await processEdgePOST(processRequest)
      const processData = await processResponse.json()

      expect(processData.success).toBe(true)
      
      // Verify data consistency between stages
      const sourceMetadata = processData.sourceMetadata
      const processingDetails = processData.processingDetails
      
      // Audio format consistency
      expect(sourceMetadata.audioMetadata.sampleRate).toBeLessThanOrEqual(
        processingDetails.output_sample_rate
      )
      
      // Quality consistency
      expect(sourceMetadata.audioMetadata.bitrate).toBe('320k') // Excellent quality
      expect(processingDetails.bit_depth).toBe(24) // High bit depth
      
      // Language consistency
      expect(processData.lyrics[0].highlight_modes.tone_aware).toBe(true) // Vietnamese
      expect(processData.lyrics[0].words[0].syllables).toBeDefined() // Vietnamese syllables
      
      // Timing consistency
      expect(processData.timingMarkers.length).toBeGreaterThan(0)
      expect(processData.timingMarkers[0].time).toBeGreaterThanOrEqual(0)
      
      // Quality metrics consistency
      expect(processData.qualityMetrics.confidence_score).toBeGreaterThan(0)
      expect(processData.qualityMetrics.confidence_score).toBeLessThanOrEqual(1)
    })

    it('should preserve original metadata through processing', async () => {
      const testUrl = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
      
      const processRequest = new NextRequest('http://localhost:3000/api/process-edge', {
        method: 'POST',
        body: JSON.stringify({
          url: testUrl,
          quality: 'good',
          language: 'en'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const processResponse = await processEdgePOST(processRequest)
      const processData = await processResponse.json()

      expect(processData.success).toBe(true)
      
      // Original YouTube metadata should be preserved
      const sourceMetadata = processData.sourceMetadata
      expect(sourceMetadata.title).toBe('Never Gonna Give You Up')
      expect(sourceMetadata.artist).toBe('Rick Astley')
      expect(sourceMetadata.duration).toBe(213)
      expect(sourceMetadata.thumbnail).toContain('maxresdefault.jpg')
      
      // Processing metadata should be added
      expect(sourceMetadata.audioMetadata).toBeDefined()
      expect(sourceMetadata.cacheKey).toBeDefined()
      expect(sourceMetadata.fromCache).toBeDefined()
      
      // Should not lose any original data
      expect(Object.keys(sourceMetadata).length).toBeGreaterThan(5)
    })
  })
})