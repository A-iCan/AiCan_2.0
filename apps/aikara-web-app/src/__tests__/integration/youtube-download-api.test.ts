// Integration tests for YouTube download API endpoints

import { describe, it, expect, beforeEach, afterEach, jest } from '@jest/globals'
import { NextRequest } from 'next/server'
import { POST, GET } from '../../app/api/youtube-download/route'
import { POST as progressPOST, GET as progressGET, DELETE as progressDELETE } from '../../app/api/youtube-download/progress/route'
import { GET as statusGET, POST as statusPOST } from '../../app/api/youtube-download/status/route'

// Mock external dependencies
jest.mock('../../lib/cache-manager', () => ({
  getCachedDownload: jest.fn(),
  setCachedDownload: jest.fn(),
  hasCachedDownload: jest.fn(() => false)
}))

jest.mock('../../lib/download-progress', () => ({
  default: {
    createSession: jest.fn(() => ({
      id: 'test-session-123',
      url: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
      quality: 'good',
      startTime: Date.now(),
      lastActivity: Date.now(),
      progress: {
        id: 'test-session-123',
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
    getSession: jest.fn(),
    removeSession: jest.fn()
  },
  createProgressSSE: jest.fn(() => new ReadableStream())
}))

jest.mock('../../lib/resource-manager', () => ({
  default: {
    canProcessRequest: jest.fn(() => ({ allowed: true })),
    registerRequest: jest.fn(() => true),
    unregisterRequest: jest.fn(),
    getUsage: jest.fn(() => ({
      currentMemory: 0,
      peakMemory: 0,
      activeDownloads: 0,
      tmpStorageUsed: 0,
      processingTimeElapsed: 1000,
      totalBytesProcessed: 0
    })),
    getStatusReport: jest.fn(() => ({
      status: 'healthy',
      usage: {},
      limits: {},
      recommendations: []
    }))
  },
  checkResourceAvailability: jest.fn(() => ({ allowed: true })),
  registerDownload: jest.fn(() => true),
  unregisterDownload: jest.fn(),
  getSystemStatus: jest.fn(() => ({
    status: 'healthy',
    usage: {},
    limits: {
      maxMemoryUsage: 100 * 1024 * 1024,
      maxTmpStorage: 45 * 1024 * 1024,
      maxConcurrentDownloads: 5,
      maxProcessingTime: 25000
    },
    recommendations: []
  })),
  getResourceUsage: jest.fn(() => ({
    currentMemory: 0,
    peakMemory: 0,
    activeDownloads: 0,
    tmpStorageUsed: 0,
    processingTimeElapsed: 1000,
    totalBytesProcessed: 0
  })),
  getRecommendedQuality: jest.fn(() => 'good'),
  canProcessVideoDuration: jest.fn(() => ({ allowed: true }))
}))

// Mock fetch for external API calls
const mockFetch = jest.fn()
global.fetch = mockFetch

describe('YouTube Download API Integration Tests', () => {
  beforeEach(() => {
    jest.clearAllMocks()
    
    // Default mock for yt-dlp API
    mockFetch.mockResolvedValue({
      ok: true,
      json: async () => ({
        title: 'Test Video',
        duration: 180,
        thumbnail: 'https://example.com/thumb.jpg',
        uploader: 'Test Channel',
        formats: [{
          acodec: 'opus',
          url: 'https://example.com/audio.webm',
          ext: 'webm',
          filesize: 1024 * 1024 // 1MB
        }]
      })
    })
  })

  afterEach(() => {
    jest.restoreAllMocks()
  })

  describe('POST /api/youtube-download', () => {
    it('should successfully process valid YouTube URL', async () => {
      const request = new NextRequest('http://localhost:3000/api/youtube-download', {
        method: 'POST',
        body: JSON.stringify({
          url: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
          quality: 'good'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const response = await POST(request)
      const data = await response.json()

      expect(response.status).toBe(200)
      expect(data.success).toBe(true)
      expect(data.audioUrl).toContain('/api/youtube-download/stream')
      expect(data.sessionId).toBe('test-session-123')
      expect(data.progressUrl).toContain('/api/youtube-download/progress')
      expect(data.metadata.title).toBe('Test Video')
    })

    it('should reject invalid URLs', async () => {
      const request = new NextRequest('http://localhost:3000/api/youtube-download', {
        method: 'POST',
        body: JSON.stringify({
          url: 'https://example.com/not-youtube',
          quality: 'good'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const response = await POST(request)
      const data = await response.json()

      expect(response.status).toBe(400)
      expect(data.success).toBe(false)
      expect(data.error.type).toBe('INVALID_URL')
    })

    it('should reject requests when no URL provided', async () => {
      const request = new NextRequest('http://localhost:3000/api/youtube-download', {
        method: 'POST',
        body: JSON.stringify({
          quality: 'good'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const response = await POST(request)
      const data = await response.json()

      expect(response.status).toBe(400)
      expect(data.success).toBe(false)
      expect(data.error.type).toBe('INVALID_URL')
    })

    it('should handle live stream URLs appropriately', async () => {
      const request = new NextRequest('http://localhost:3000/api/youtube-download', {
        method: 'POST',
        body: JSON.stringify({
          url: 'https://www.youtube.com/live/dQw4w9WgXcQ',
          quality: 'good'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const response = await POST(request)
      const data = await response.json()

      expect(response.status).toBe(400)
      expect(data.success).toBe(false)
      expect(data.error.type).toBe('LIVE_STREAM')
    })

    it('should handle resource limit errors', async () => {
      const { checkResourceAvailability } = require('../../lib/resource-manager')
      checkResourceAvailability.mockReturnValueOnce({
        allowed: false,
        reason: 'Too many concurrent downloads',
        suggestedAction: 'Please wait and try again'
      })

      const request = new NextRequest('http://localhost:3000/api/youtube-download', {
        method: 'POST',
        body: JSON.stringify({
          url: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
          quality: 'good'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const response = await POST(request)
      const data = await response.json()

      expect(response.status).toBe(503)
      expect(data.success).toBe(false)
      expect(data.error.type).toBe('MEMORY_LIMIT')
    })

    it('should handle external API failures with fallback', async () => {
      // Mock yt-dlp API failure
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 500
      })

      const request = new NextRequest('http://localhost:3000/api/youtube-download', {
        method: 'POST',
        body: JSON.stringify({
          url: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
          quality: 'good'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const response = await POST(request)
      const data = await response.json()

      // Should use fallback strategy
      expect(response.status).toBe(200)
      expect(data.success).toBe(true)
      expect(data.audioUrl).toContain('/api/youtube-download/stream')
    })

    it('should handle different quality settings', async () => {
      const qualities = ['draft', 'good', 'excellent']

      for (const quality of qualities) {
        const request = new NextRequest('http://localhost:3000/api/youtube-download', {
          method: 'POST',
          body: JSON.stringify({
            url: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
            quality
          }),
          headers: {
            'Content-Type': 'application/json'
          }
        })

        const response = await POST(request)
        const data = await response.json()

        expect(data.success).toBe(true)
        expect(data.audioUrl).toContain(`q=${quality}`)
      }
    })
  })

  describe('GET /api/youtube-download (streaming)', () => {
    it('should stream audio with session tracking', async () => {
      const mockAudioResponse = {
        ok: true,
        body: new ReadableStream({
          start(controller) {
            controller.enqueue(new Uint8Array([1, 2, 3, 4]))
            controller.close()
          }
        }),
        headers: new Headers({
          'Content-Type': 'audio/webm'
        })
      }

      mockFetch.mockResolvedValueOnce(mockAudioResponse)

      const url = new URL('http://localhost:3000/api/youtube-download/stream')
      url.searchParams.set('url', encodeURIComponent('https://example.com/audio.webm'))
      url.searchParams.set('session', 'test-session-123')

      const request = new NextRequest(url.toString(), { method: 'GET' })
      const response = await GET(request)

      expect(response.status).toBe(200)
      expect(response.headers.get('Content-Type')).toBe('audio/webm')
    })

    it('should handle streaming without session (fallback)', async () => {
      const mockAudioResponse = {
        ok: true,
        body: new ReadableStream({
          start(controller) {
            controller.enqueue(new Uint8Array([1, 2, 3, 4]))
            controller.close()
          }
        }),
        headers: new Headers({
          'Content-Type': 'audio/webm'
        })
      }

      mockFetch.mockResolvedValueOnce(mockAudioResponse)

      const url = new URL('http://localhost:3000/api/youtube-download/stream')
      url.searchParams.set('url', encodeURIComponent('https://example.com/audio.webm'))

      const request = new NextRequest(url.toString(), { method: 'GET' })
      const response = await GET(request)

      expect(response.status).toBe(200)
      expect(response.headers.get('Content-Type')).toBe('audio/webm')
    })

    it('should return error for missing parameters', async () => {
      const request = new NextRequest('http://localhost:3000/api/youtube-download/stream', {
        method: 'GET'
      })

      const response = await GET(request)
      const data = await response.json()

      expect(response.status).toBe(400)
      expect(data.success).toBe(false)
    })
  })

  describe('Progress API endpoints', () => {
    describe('GET /api/youtube-download/progress (SSE)', () => {
      it('should return SSE stream for valid session', async () => {
        const progressManager = require('../../lib/download-progress').default
        progressManager.getSession.mockReturnValue({
          id: 'test-session-123',
          progress: { status: 'downloading', progress: 50 }
        })

        const url = new URL('http://localhost:3000/api/youtube-download/progress')
        url.searchParams.set('session', 'test-session-123')

        const request = new NextRequest(url.toString(), { method: 'GET' })
        const response = await progressGET(request)

        expect(response.status).toBe(200)
        expect(response.headers.get('Content-Type')).toBe('text/event-stream')
      })

      it('should return 404 for invalid session', async () => {
        const progressManager = require('../../lib/download-progress').default
        progressManager.getSession.mockReturnValue(null)

        const url = new URL('http://localhost:3000/api/youtube-download/progress')
        url.searchParams.set('session', 'invalid-session')

        const request = new NextRequest(url.toString(), { method: 'GET' })
        const response = await progressGET(request)

        expect(response.status).toBe(404)
      })
    })

    describe('POST /api/youtube-download/progress', () => {
      it('should return progress data for valid session', async () => {
        const progressManager = require('../../lib/download-progress').default
        progressManager.getSession.mockReturnValue({
          id: 'test-session-123',
          url: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
          quality: 'good',
          startTime: Date.now(),
          lastActivity: Date.now(),
          progress: {
            id: 'test-session-123',
            status: 'downloading',
            progress: 75,
            speed: 1024000,
            downloaded: 3145728,
            total: 4194304,
            eta: 30,
            stage: 'Downloading...',
            startTime: Date.now()
          }
        })

        progressManager.getSessionStats.mockReturnValue({
          duration: 30000,
          averageSpeed: 1048576,
          efficiency: 0.75
        })

        const request = new NextRequest('http://localhost:3000/api/youtube-download/progress', {
          method: 'POST',
          body: JSON.stringify({
            sessionId: 'test-session-123'
          }),
          headers: {
            'Content-Type': 'application/json'
          }
        })

        const response = await progressPOST(request)
        const data = await response.json()

        expect(response.status).toBe(200)
        expect(data.success).toBe(true)
        expect(data.progress.status).toBe('downloading')
        expect(data.progress.progress).toBe(75)
        expect(data.stats.efficiency).toBe(0.75)
      })
    })

    describe('DELETE /api/youtube-download/progress', () => {
      it('should cancel download session', async () => {
        const progressManager = require('../../lib/download-progress').default
        progressManager.cancelSession.mockReturnValue(true)

        const request = new NextRequest('http://localhost:3000/api/youtube-download/progress', {
          method: 'DELETE',
          body: JSON.stringify({
            sessionId: 'test-session-123'
          }),
          headers: {
            'Content-Type': 'application/json'
          }
        })

        const response = await progressDELETE(request)
        const data = await response.json()

        expect(response.status).toBe(200)
        expect(data.success).toBe(true)
        expect(progressManager.cancelSession).toHaveBeenCalledWith('test-session-123')
      })
    })
  })

  describe('Status API endpoints', () => {
    describe('GET /api/youtube-download/status', () => {
      it('should return system status', async () => {
        const request = new NextRequest('http://localhost:3000/api/youtube-download/status', {
          method: 'GET'
        })

        const response = await statusGET(request)
        const data = await response.json()

        expect(response.status).toBe(200)
        expect(data.success).toBe(true)
        expect(data.system.status).toBe('healthy')
        expect(data.resources).toBeDefined()
        expect(data.limits).toBeDefined()
      })
    })

    describe('POST /api/youtube-download/status/check', () => {
      it('should check if video duration can be processed', async () => {
        const request = new NextRequest('http://localhost:3000/api/youtube-download/status/check', {
          method: 'POST',
          body: JSON.stringify({
            duration: 300, // 5 minutes
            quality: 'good'
          }),
          headers: {
            'Content-Type': 'application/json'
          }
        })

        const response = await statusPOST(request)
        const data = await response.json()

        expect(response.status).toBe(200)
        expect(data.success).toBe(true)
        expect(data.canProcess).toBe(true)
      })

      it('should reject invalid duration', async () => {
        const request = new NextRequest('http://localhost:3000/api/youtube-download/status/check', {
          method: 'POST',
          body: JSON.stringify({
            duration: -1,
            quality: 'good'
          }),
          headers: {
            'Content-Type': 'application/json'
          }
        })

        const response = await statusPOST(request)

        expect(response.status).toBe(400)
      })
    })
  })

  describe('End-to-end workflow', () => {
    it('should complete full download workflow', async () => {
      // Step 1: Check if video can be processed
      const statusRequest = new NextRequest('http://localhost:3000/api/youtube-download/status/check', {
        method: 'POST',
        body: JSON.stringify({
          duration: 180,
          quality: 'good'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const statusResponse = await statusPOST(statusRequest)
      const statusData = await statusResponse.json()
      expect(statusData.canProcess).toBe(true)

      // Step 2: Start download
      const downloadRequest = new NextRequest('http://localhost:3000/api/youtube-download', {
        method: 'POST',
        body: JSON.stringify({
          url: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
          quality: 'good'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const downloadResponse = await POST(downloadRequest)
      const downloadData = await downloadResponse.json()
      expect(downloadData.success).toBe(true)
      expect(downloadData.sessionId).toBeDefined()

      // Step 3: Check progress
      const progressRequest = new NextRequest('http://localhost:3000/api/youtube-download/progress', {
        method: 'POST',
        body: JSON.stringify({
          sessionId: downloadData.sessionId
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const progressManager = require('../../lib/download-progress').default
      progressManager.getSession.mockReturnValue({
        id: downloadData.sessionId,
        progress: { status: 'completed', progress: 100 }
      })

      const progressResponse = await progressPOST(progressRequest)
      const progressData = await progressResponse.json()
      expect(progressData.success).toBe(true)

      // Step 4: Stream audio (would normally be done by client)
      const streamUrl = new URL(downloadData.audioUrl, 'http://localhost:3000')
      const streamRequest = new NextRequest(streamUrl.toString(), { method: 'GET' })

      // Mock successful streaming response
      mockFetch.mockResolvedValueOnce({
        ok: true,
        body: new ReadableStream({
          start(controller) {
            controller.enqueue(new Uint8Array([1, 2, 3, 4]))
            controller.close()
          }
        }),
        headers: new Headers({ 'Content-Type': 'audio/webm' })
      })

      const streamResponse = await GET(streamRequest)
      expect(streamResponse.status).toBe(200)
    })
  })

  describe('Error handling and edge cases', () => {
    it('should handle malformed JSON requests', async () => {
      const request = new NextRequest('http://localhost:3000/api/youtube-download', {
        method: 'POST',
        body: 'invalid json',
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const response = await POST(request)
      expect(response.status).toBe(500)
    })

    it('should handle network timeouts', async () => {
      // Mock fetch to simulate timeout
      mockFetch.mockRejectedValueOnce(new Error('Network timeout'))

      const request = new NextRequest('http://localhost:3000/api/youtube-download', {
        method: 'POST',
        body: JSON.stringify({
          url: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
          quality: 'good'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const response = await POST(request)
      const data = await response.json()

      expect(data.success).toBe(false)
      expect(data.error.type).toBe('NETWORK_ERROR')
    })

    it('should handle rate limiting from external API', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 429
      })

      const request = new NextRequest('http://localhost:3000/api/youtube-download', {
        method: 'POST',
        body: JSON.stringify({
          url: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
          quality: 'good'
        }),
        headers: {
          'Content-Type': 'application/json'
        }
      })

      const response = await POST(request)
      const data = await response.json()

      // Should attempt fallback
      expect(response.status).toBe(200) // Fallback should succeed
      expect(data.success).toBe(true)
    })
  })
})