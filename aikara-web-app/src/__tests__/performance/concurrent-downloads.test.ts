// Performance tests for concurrent downloads

import { describe, it, expect, beforeEach, afterEach, jest } from '@jest/globals'
import { NextRequest } from 'next/server'
import { POST as downloadPOST } from '../../app/api/youtube-download/route'
import { GET as statusGET } from '../../app/api/youtube-download/status/route'

// Mock dependencies for performance testing
jest.mock('../../lib/cache-manager', () => ({
  getCachedDownload: jest.fn(() => null),
  setCachedDownload: jest.fn(),
  hasCachedDownload: jest.fn(() => false)
}))

let sessionCounter = 0
jest.mock('../../lib/download-progress', () => ({
  default: {
    createSession: jest.fn(() => ({
      id: `perf-session-${++sessionCounter}`,
      url: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
      quality: 'good',
      startTime: Date.now(),
      lastActivity: Date.now(),
      progress: {
        id: `perf-session-${sessionCounter}`,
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
    getSession: jest.fn(() => null),
    removeSession: jest.fn()
  }
}))

// Realistic resource manager for performance testing
let activeDownloads = 0
let memoryUsed = 0
const maxConcurrent = 5
const maxMemory = 100 * 1024 * 1024 // 100MB

jest.mock('../../lib/resource-manager', () => ({
  default: {
    canProcessRequest: jest.fn((estimatedSize = 0) => {
      const allowed = activeDownloads < maxConcurrent && 
                     memoryUsed + estimatedSize < maxMemory
      return {
        allowed,
        reason: allowed ? undefined : 'Resource limit exceeded',
        availableMemory: maxMemory - memoryUsed,
        availableStorage: 45 * 1024 * 1024 - memoryUsed
      }
    }),
    registerRequest: jest.fn((id, size = 1024 * 1024) => {
      if (activeDownloads >= maxConcurrent || memoryUsed + size >= maxMemory) {
        return false
      }
      activeDownloads++
      memoryUsed += size
      return true
    }),
    unregisterRequest: jest.fn((id, size = 1024 * 1024) => {
      activeDownloads = Math.max(0, activeDownloads - 1)
      memoryUsed = Math.max(0, memoryUsed - size)
    }),
    getUsage: jest.fn(() => ({
      currentMemory: memoryUsed,
      peaktMemory: memoryUsed,
      activeDownloads,
      tmpStorageUsed: memoryUsed,
      processingTimeElapsed: Date.now() % 1000,
      totalBytesProcessed: 0
    })),
    getStatusReport: jest.fn(() => ({
      status: activeDownloads > 3 ? 'warning' : 'healthy',
      usage: { activeDownloads, currentMemory: memoryUsed },
      limits: { maxConcurrentDownloads: maxConcurrent, maxMemoryUsage: maxMemory },
      recommendations: []
    }))
  },
  checkResourceAvailability: jest.fn((estimatedSize = 0) => {
    const allowed = activeDownloads < maxConcurrent && 
                   memoryUsed + estimatedSize < maxMemory
    return {
      allowed,
      reason: allowed ? undefined : 'Resource limit exceeded'
    }
  }),
  registerDownload: jest.fn((id, size = 1024 * 1024) => {
    if (activeDownloads >= maxConcurrent || memoryUsed + size >= maxMemory) {
      return false
    }
    activeDownloads++
    memoryUsed += size
    return true
  }),
  unregisterDownload: jest.fn((id, size = 1024 * 1024) => {
    activeDownloads = Math.max(0, activeDownloads - 1)
    memoryUsed = Math.max(0, memoryUsed - size)
  }),
  getSystemStatus: jest.fn(() => ({
    status: activeDownloads > 3 ? 'warning' : 'healthy',
    usage: { activeDownloads },
    limits: { maxConcurrentDownloads: maxConcurrent },
    recommendations: []
  }))
}))

// Mock fetch with realistic delays
const mockFetch = jest.fn().mockImplementation(async () => {
  // Simulate network delay
  await new Promise(resolve => setTimeout(resolve, Math.random() * 100 + 50))
  
  return {
    ok: true,
    json: async () => ({
      title: `Test Video ${Date.now()}`,
      duration: 180 + Math.random() * 120, // 3-5 minutes
      thumbnail: 'https://example.com/thumb.jpg',
      uploader: 'Test Channel',
      formats: [{
        acodec: 'opus',
        url: 'https://example.com/audio.webm',
        ext: 'webm',
        filesize: (1 + Math.random() * 3) * 1024 * 1024 // 1-4MB
      }]
    })
  }
})

global.fetch = mockFetch

describe('Performance Tests: Concurrent Downloads', () => {
  beforeEach(() => {
    jest.clearAllMocks()
    sessionCounter = 0
    activeDownloads = 0
    memoryUsed = 0
  })

  afterEach(() => {
    jest.restoreAllMocks()
  })

  describe('Concurrent Request Handling', () => {
    it('should handle multiple concurrent downloads within limits', async () => {
      const concurrentRequests = 4 // Within limit of 5
      const testUrls = Array.from({ length: concurrentRequests }, (_, i) => 
        `https://www.youtube.com/watch?v=test${i}`
      )

      const startTime = Date.now()
      
      // Create concurrent requests
      const requests = testUrls.map(url => 
        new NextRequest('http://localhost:3000/api/youtube-download', {
          method: 'POST',
          body: JSON.stringify({
            url,
            quality: 'good'
          }),
          headers: {
            'Content-Type': 'application/json'
          }
        })
      )

      // Execute all requests concurrently
      const responses = await Promise.all(
        requests.map(request => downloadPOST(request))
      )

      const results = await Promise.all(
        responses.map(response => response.json())
      )

      const processingTime = Date.now() - startTime

      // All requests should succeed
      results.forEach((result, index) => {
        expect(result.success).toBe(true)
        expect(result.sessionId).toContain('perf-session-')
        expect(result.audioUrl).toBeDefined()
      })

      // Should complete within reasonable time
      expect(processingTime).toBeLessThan(5000) // 5 seconds

      // Verify unique sessions
      const sessionIds = results.map(r => r.sessionId)
      const uniqueSessions = new Set(sessionIds)
      expect(uniqueSessions.size).toBe(concurrentRequests)

      console.log(`Concurrent Downloads Performance:`)
      console.log(`- Requests: ${concurrentRequests}`)
      console.log(`- Total time: ${processingTime}ms`)
      console.log(`- Average time per request: ${processingTime / concurrentRequests}ms`)
    })

    it('should reject requests when concurrent limit exceeded', async () => {
      const excessiveRequests = 7 // Exceeds limit of 5
      const testUrls = Array.from({ length: excessiveRequests }, (_, i) => 
        `https://www.youtube.com/watch?v=excess${i}`
      )

      const requests = testUrls.map(url => 
        new NextRequest('http://localhost:3000/api/youtube-download', {
          method: 'POST',
          body: JSON.stringify({
            url,
            quality: 'good'
          }),
          headers: {
            'Content-Type': 'application/json'
          }
        })
      )

      // Execute all requests concurrently
      const responses = await Promise.all(
        requests.map(request => downloadPOST(request))
      )

      const results = await Promise.all(
        responses.map(response => response.json())
      )

      // Some should succeed, some should fail due to limits
      const successes = results.filter(r => r.success)
      const failures = results.filter(r => !r.success)

      expect(successes.length).toBeLessThanOrEqual(5) // Within limit
      expect(failures.length).toBeGreaterThan(0) // Some rejected

      // Failed requests should indicate resource limits
      failures.forEach(failure => {
        expect(failure.error.type).toBe('MEMORY_LIMIT')
      })

      console.log(`Concurrent Limit Test:`)
      console.log(`- Total requests: ${excessiveRequests}`)
      console.log(`- Successful: ${successes.length}`)
      console.log(`- Rejected: ${failures.length}`)
    })

    it('should handle rapid sequential requests efficiently', async () => {
      const sequentialRequests = 10
      const results = []
      const times = []

      for (let i = 0; i < sequentialRequests; i++) {
        const startTime = Date.now()
        
        const request = new NextRequest('http://localhost:3000/api/youtube-download', {
          method: 'POST',
          body: JSON.stringify({
            url: `https://www.youtube.com/watch?v=seq${i}`,
            quality: 'draft' // Use draft for faster processing
          }),
          headers: {
            'Content-Type': 'application/json'
          }
        })

        const response = await downloadPOST(request)
        const result = await response.json()
        
        const processingTime = Date.now() - startTime
        times.push(processingTime)
        results.push(result)

        // Clean up to allow next request
        if (result.success) {
          const { unregisterDownload } = require('../../lib/resource-manager')
          unregisterDownload(result.sessionId)
        }
      }

      // All should succeed since they're sequential
      const successes = results.filter(r => r.success).length
      expect(successes).toBeGreaterThan(sequentialRequests * 0.8) // At least 80% success

      // Performance metrics
      const avgTime = times.reduce((a, b) => a + b, 0) / times.length
      const maxTime = Math.max(...times)
      const minTime = Math.min(...times)

      expect(avgTime).toBeLessThan(1000) // Average under 1 second
      expect(maxTime).toBeLessThan(2000) // Max under 2 seconds

      console.log(`Sequential Requests Performance:`)
      console.log(`- Requests: ${sequentialRequests}`)
      console.log(`- Success rate: ${(successes / sequentialRequests * 100).toFixed(1)}%`)
      console.log(`- Average time: ${avgTime.toFixed(0)}ms`)
      console.log(`- Min time: ${minTime}ms`)
      console.log(`- Max time: ${maxTime}ms`)
    })
  })

  describe('Memory and Resource Management', () => {
    it('should properly manage memory under load', async () => {
      const largeRequests = 3
      const largeFileSize = 15 * 1024 * 1024 // 15MB each
      
      // Mock larger file sizes
      mockFetch.mockImplementation(async () => {
        await new Promise(resolve => setTimeout(resolve, 100))
        return {
          ok: true,
          json: async () => ({
            title: 'Large Test Video',
            duration: 600, // 10 minutes
            thumbnail: 'https://example.com/thumb.jpg',
            uploader: 'Test Channel',
            formats: [{
              acodec: 'opus',
              url: 'https://example.com/large-audio.webm',
              ext: 'webm',
              filesize: largeFileSize
            }]
          })
        }
      })

      const requests = Array.from({ length: largeRequests }, (_, i) => 
        new NextRequest('http://localhost:3000/api/youtube-download', {
          method: 'POST',
          body: JSON.stringify({
            url: `https://www.youtube.com/watch?v=large${i}`,
            quality: 'excellent' // Higher quality = more memory
          }),
          headers: {
            'Content-Type': 'application/json'
          }
        })
      )

      const responses = await Promise.all(
        requests.map(request => downloadPOST(request))
      )

      const results = await Promise.all(
        responses.map(response => response.json())
      )

      // Should handle memory constraints appropriately
      const successes = results.filter(r => r.success)
      const failures = results.filter(r => !r.success)

      // At least some should succeed, but may hit memory limits
      expect(successes.length).toBeGreaterThan(0)
      
      if (failures.length > 0) {
        failures.forEach(failure => {
          expect(['MEMORY_LIMIT', 'FILE_TOO_LARGE']).toContain(failure.error.type)
        })
      }

      console.log(`Memory Management Test:`)
      console.log(`- Large requests: ${largeRequests}`)
      console.log(`- File size each: ${(largeFileSize / 1024 / 1024).toFixed(1)}MB`)
      console.log(`- Successful: ${successes.length}`)
      console.log(`- Memory limited: ${failures.length}`)
    })

    it('should recover resources after request completion', async () => {
      // Get initial status
      const initialStatusRequest = new NextRequest('http://localhost:3000/api/youtube-download/status', {
        method: 'GET'
      })
      const initialStatus = await statusGET(initialStatusRequest)
      const initialData = await initialStatus.json()
      const initialActiveDownloads = initialData.resources.downloads.active

      // Make requests
      const testRequests = 3
      const requests = Array.from({ length: testRequests }, (_, i) => 
        new NextRequest('http://localhost:3000/api/youtube-download', {
          method: 'POST',
          body: JSON.stringify({
            url: `https://www.youtube.com/watch?v=recover${i}`,
            quality: 'good'
          }),
          headers: {
            'Content-Type': 'application/json'
          }
        })
      )

      const responses = await Promise.all(
        requests.map(request => downloadPOST(request))
      )

      const results = await Promise.all(
        responses.map(response => response.json())
      )

      // Check status during processing
      const duringStatusRequest = new NextRequest('http://localhost:3000/api/youtube-download/status', {
        method: 'GET'
      })
      const duringStatus = await statusGET(duringStatusRequest)
      const duringData = await duringStatus.json()

      // Should show increased active downloads
      expect(duringData.resources.downloads.active).toBeGreaterThan(initialActiveDownloads)

      // Simulate completion by unregistering
      const successes = results.filter(r => r.success)
      successes.forEach(result => {
        const { unregisterDownload } = require('../../lib/resource-manager')
        unregisterDownload(result.sessionId)
      })

      // Check final status
      const finalStatusRequest = new NextRequest('http://localhost:3000/api/youtube-download/status', {
        method: 'GET'
      })
      const finalStatus = await statusGET(finalStatusRequest)
      const finalData = await finalStatus.json()

      // Resources should be freed
      expect(finalData.resources.downloads.active).toBe(initialActiveDownloads)
      expect(finalData.resources.memory.current).toBeLessThanOrEqual(initialData.resources.memory.current)

      console.log(`Resource Recovery Test:`)
      console.log(`- Initial active downloads: ${initialActiveDownloads}`)
      console.log(`- Peak active downloads: ${duringData.resources.downloads.active}`)
      console.log(`- Final active downloads: ${finalData.resources.downloads.active}`)
    })
  })

  describe('Performance Benchmarks', () => {
    it('should meet performance benchmarks for typical usage', async () => {
      const benchmarkTests = [
        { name: 'Single Draft Request', concurrent: 1, quality: 'draft', expectedTime: 800 },
        { name: 'Single Good Request', concurrent: 1, quality: 'good', expectedTime: 1200 },
        { name: 'Single Excellent Request', concurrent: 1, quality: 'excellent', expectedTime: 1500 },
        { name: 'Triple Concurrent Good', concurrent: 3, quality: 'good', expectedTime: 2000 },
        { name: 'Max Concurrent Draft', concurrent: 5, quality: 'draft', expectedTime: 2500 }
      ]

      for (const test of benchmarkTests) {
        const startTime = Date.now()
        
        const requests = Array.from({ length: test.concurrent }, (_, i) => 
          new NextRequest('http://localhost:3000/api/youtube-download', {
            method: 'POST',
            body: JSON.stringify({
              url: `https://www.youtube.com/watch?v=bench${test.name}${i}`,
              quality: test.quality
            }),
            headers: {
              'Content-Type': 'application/json'
            }
          })
        )

        const responses = await Promise.all(
          requests.map(request => downloadPOST(request))
        )

        const results = await Promise.all(
          responses.map(response => response.json())
        )

        const processingTime = Date.now() - startTime
        const successRate = results.filter(r => r.success).length / results.length

        // Clean up resources
        results.filter(r => r.success).forEach(result => {
          const { unregisterDownload } = require('../../lib/resource-manager')
          unregisterDownload(result.sessionId)
        })

        console.log(`${test.name}:`)
        console.log(`  Time: ${processingTime}ms (target: ${test.expectedTime}ms)`)
        console.log(`  Success rate: ${(successRate * 100).toFixed(1)}%`)
        console.log(`  Per request: ${(processingTime / test.concurrent).toFixed(0)}ms`)

        // Performance assertions
        expect(processingTime).toBeLessThan(test.expectedTime * 1.5) // 50% tolerance
        expect(successRate).toBeGreaterThan(0.8) // 80% success rate minimum
      }
    })

    it('should handle burst traffic patterns', async () => {
      const burstSize = 8
      const burstDelay = 50 // ms between requests in burst
      
      const results = []
      
      // Simulate burst traffic
      for (let burst = 0; burst < 2; burst++) {
        const burstPromises = []
        
        for (let i = 0; i < burstSize; i++) {
          // Stagger requests slightly to simulate real traffic
          const delay = i * burstDelay
          
          const promise = new Promise(async (resolve) => {
            await new Promise(r => setTimeout(r, delay))
            
            const request = new NextRequest('http://localhost:3000/api/youtube-download', {
              method: 'POST',
              body: JSON.stringify({
                url: `https://www.youtube.com/watch?v=burst${burst}${i}`,
                quality: 'good'
              }),
              headers: {
                'Content-Type': 'application/json'
              }
            })

            const response = await downloadPOST(request)
            const result = await response.json()
            resolve(result)
          })
          
          burstPromises.push(promise)
        }
        
        const burstResults = await Promise.all(burstPromises)
        results.push(...burstResults)
        
        // Brief pause between bursts
        await new Promise(resolve => setTimeout(resolve, 200))
      }

      // Analyze results
      const totalRequests = results.length
      const successes = results.filter(r => r.success).length
      const failures = results.filter(r => !r.success).length
      const successRate = successes / totalRequests

      console.log(`Burst Traffic Test:`)
      console.log(`- Total requests: ${totalRequests}`)
      console.log(`- Successful: ${successes}`)
      console.log(`- Failed: ${failures}`)
      console.log(`- Success rate: ${(successRate * 100).toFixed(1)}%`)

      // Should handle burst gracefully
      expect(successRate).toBeGreaterThan(0.6) // 60% success rate under burst
      expect(successes).toBeGreaterThan(0) // At least some succeed
      
      // Failed requests should be due to resource limits, not errors
      const resourceFailures = results.filter(r => 
        !r.success && r.error && r.error.type === 'MEMORY_LIMIT'
      ).length
      
      expect(resourceFailures).toBe(failures) // All failures should be resource-related
    })
  })
})