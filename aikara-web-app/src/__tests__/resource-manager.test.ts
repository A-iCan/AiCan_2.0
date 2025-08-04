// Unit tests for resource manager

import { describe, it, expect, beforeEach, afterEach, jest } from '@jest/globals'
import {
  ResourceManager,
  checkResourceAvailability,
  registerDownload,
  unregisterDownload,
  getResourceUsage,
  getSystemStatus,
  getRecommendedQuality,
  estimateVideoFileSize,
  canProcessVideoDuration
} from '../lib/resource-manager'

describe('Resource Manager', () => {
  let resourceManager: ResourceManager

  beforeEach(() => {
    // Create fresh instance for each test
    resourceManager = new ResourceManager()
  })

  afterEach(() => {
    resourceManager.cleanup()
  })

  describe('ResourceManager class', () => {
    describe('canProcessRequest method', () => {
      it('should allow request when resources are available', () => {
        const result = resourceManager.canProcessRequest(1024 * 1024) // 1MB

        expect(result.allowed).toBe(true)
        expect(result.reason).toBeUndefined()
        expect(result.availableMemory).toBeGreaterThan(0)
        expect(result.availableStorage).toBeGreaterThan(0)
      })

      it('should reject request when file size exceeds limit', () => {
        const hugeFileSize = 100 * 1024 * 1024 // 100MB
        const result = resourceManager.canProcessRequest(hugeFileSize)

        expect(result.allowed).toBe(false)
        expect(result.reason).toBe('File size exceeds limit')
        expect(result.suggestedAction).toContain('exceeds the maximum allowed size')
      })

      it('should reject request when too many concurrent downloads', () => {
        // Register maximum number of downloads
        for (let i = 0; i < 5; i++) {
          resourceManager.registerRequest(`request-${i}`)
        }

        const result = resourceManager.canProcessRequest()

        expect(result.allowed).toBe(false)
        expect(result.reason).toBe('Too many concurrent downloads')
      })

      it('should reject request when processing time limit exceeded', () => {
        // Mock Date.now to simulate time passage - need to create a new instance with mocked time
        const originalNow = Date.now
        const startTime = originalNow()
        
        Date.now = jest.fn()
          .mockReturnValueOnce(startTime) // Constructor call
          .mockReturnValue(startTime + 30000) // 30 seconds later (exceeds 25s limit)

        // Create new resource manager with mocked Date.now
        const testResourceManager = new ResourceManager()
        const result = testResourceManager.canProcessRequest()

        expect(result.allowed).toBe(false)
        expect(result.reason).toBe('Processing time limit exceeded')

        Date.now = originalNow
      })

      it('should check storage availability', () => {
        const fileSize = 20 * 1024 * 1024 // 20MB
        
        // First request should succeed
        const result1 = resourceManager.canProcessRequest(fileSize)
        expect(result1.allowed).toBe(true)

        // Register the first request
        resourceManager.registerRequest('request1', fileSize)

        // Second request with another 30MB should fail (total would be 50MB > 45MB limit)
        const largeFileSize = 30 * 1024 * 1024
        const result2 = resourceManager.canProcessRequest(largeFileSize)
        expect(result2.allowed).toBe(false)
        expect(result2.reason).toBe('Insufficient storage space')
      })
    })

    describe('registerRequest and unregisterRequest methods', () => {
      it('should register request successfully', () => {
        const result = resourceManager.registerRequest('test-request', 1024 * 1024)

        expect(result).toBe(true)

        const usage = resourceManager.getUsage()
        expect(usage.activeDownloads).toBe(1)
        expect(usage.tmpStorageUsed).toBe(1024 * 1024)
      })

      it('should fail to register when resources unavailable', () => {
        const hugeFileSize = 100 * 1024 * 1024 // 100MB
        const result = resourceManager.registerRequest('test-request', hugeFileSize)

        expect(result).toBe(false)
      })

      it('should unregister request and free resources', () => {
        const fileSize = 1024 * 1024
        resourceManager.registerRequest('test-request', fileSize)

        let usage = resourceManager.getUsage()
        expect(usage.activeDownloads).toBe(1)
        expect(usage.tmpStorageUsed).toBe(fileSize)

        resourceManager.unregisterRequest('test-request', fileSize)

        usage = resourceManager.getUsage()
        expect(usage.activeDownloads).toBe(0)
        expect(usage.tmpStorageUsed).toBe(0)
        expect(usage.totalBytesProcessed).toBe(fileSize)
      })
    })

    describe('getUsage method', () => {
      it('should return current resource usage', () => {
        const usage = resourceManager.getUsage()

        expect(usage).toHaveProperty('currentMemory')
        expect(usage).toHaveProperty('peakMemory')
        expect(usage).toHaveProperty('activeDownloads')
        expect(usage).toHaveProperty('tmpStorageUsed')
        expect(usage).toHaveProperty('processingTimeElapsed')
        expect(usage).toHaveProperty('totalBytesProcessed')

        expect(usage.activeDownloads).toBe(0)
        expect(usage.currentMemory).toBe(0)
        expect(usage.tmpStorageUsed).toBe(0)
      })

      it('should update peak memory correctly', () => {
        const fileSize = 2 * 1024 * 1024 // 2MB
        resourceManager.registerRequest('request1', fileSize)
        
        let usage = resourceManager.getUsage()
        const expectedMemory = fileSize * 1.5 // 1.5x overhead
        expect(usage.currentMemory).toBe(expectedMemory)
        expect(usage.peakMemory).toBe(expectedMemory)

        // Add another request
        resourceManager.registerRequest('request2', fileSize)
        usage = resourceManager.getUsage()
        expect(usage.peakMemory).toBe(expectedMemory * 2)

        // Remove first request
        resourceManager.unregisterRequest('request1', fileSize)
        usage = resourceManager.getUsage()
        expect(usage.currentMemory).toBe(expectedMemory) // Back to single request
        expect(usage.peakMemory).toBe(expectedMemory * 2) // Peak should remain
      })
    })

    describe('isHighLoad method', () => {
      it('should return false under normal load', () => {
        expect(resourceManager.isHighLoad()).toBe(false)
      })

      it('should return true under high memory load', () => {
        // Register requests to use 85% of memory (which will actually use 85% * 1.5 = 127.5% memory but should be allowed)
        // We need to stay under 100% to be allowed but trigger the 80% threshold in isHighLoad
        const memoryLimit = resourceManager.getLimits().maxMemoryUsage
        const fileSize = Math.floor((memoryLimit * 0.6) / 1.5) // This will use 90% of memory after 1.5x overhead
        
        const registered = resourceManager.registerRequest('heavy-request', fileSize)
        expect(registered).toBe(true) // Ensure registration succeeded
        
        expect(resourceManager.isHighLoad()).toBe(true)
      })

      it('should return true when approaching concurrent download limit', () => {
        // Register all 5 out of 5 possible downloads (100%, exceeds 80% threshold)
        for (let i = 0; i < 5; i++) {
          resourceManager.registerRequest(`request-${i}`)
        }

        expect(resourceManager.isHighLoad()).toBe(true)
      })
    })

    describe('getRecommendedQuality method', () => {
      it('should recommend excellent quality under low load', () => {
        expect(resourceManager.getRecommendedQuality()).toBe('excellent')
      })

      it('should recommend draft quality under high load', () => {
        // Create high load condition - use 60% to get 90% memory usage after 1.5x overhead
        const memoryLimit = resourceManager.getLimits().maxMemoryUsage
        const fileSize = Math.floor((memoryLimit * 0.6) / 1.5)
        
        const registered = resourceManager.registerRequest('heavy-request', fileSize)
        expect(registered).toBe(true) // Ensure registration succeeded
        
        expect(resourceManager.getRecommendedQuality()).toBe('draft')
      })

      it('should recommend good quality under moderate load', () => {
        // Create moderate load condition (70% memory usage after 1.5x overhead)
        const memoryLimit = resourceManager.getLimits().maxMemoryUsage
        const fileSize = Math.floor((memoryLimit * 0.46) / 1.5) // This will use ~69% memory after overhead
        
        const registered = resourceManager.registerRequest('moderate-request', fileSize)
        expect(registered).toBe(true) // Ensure registration succeeded
        
        expect(resourceManager.getRecommendedQuality()).toBe('good')
      })
    })

    describe('estimateFileSize method', () => {
      it('should estimate file size correctly for different qualities', () => {
        const duration = 180 // 3 minutes

        const draftSize = resourceManager.estimateFileSize(duration, 'draft')
        const goodSize = resourceManager.estimateFileSize(duration, 'good')
        const excellentSize = resourceManager.estimateFileSize(duration, 'excellent')

        expect(draftSize).toBeLessThan(goodSize)
        expect(goodSize).toBeLessThan(excellentSize)

        // Check approximate calculations
        // Draft: 180 * 128 * 1000 / 8 = 2,880,000 bytes
        expect(draftSize).toBeCloseTo(2880000, -3) // Within 1000 bytes
        
        // Good: 180 * 192 * 1000 / 8 = 4,320,000 bytes
        expect(goodSize).toBeCloseTo(4320000, -3)
        
        // Excellent: 180 * 320 * 1000 / 8 = 7,200,000 bytes
        expect(excellentSize).toBeCloseTo(7200000, -3)
      })
    })

    describe('checkDuration method', () => {
      it('should allow reasonable duration videos', () => {
        const result = resourceManager.checkDuration(300, 'good') // 5 minutes

        expect(result.allowed).toBe(true)
      })

      it('should reject very long videos', () => {
        const result = resourceManager.checkDuration(3600, 'excellent') // 1 hour in excellent quality

        expect(result.allowed).toBe(false)
        expect(result.reason).toBe('File size exceeds limit')
      })

      it('should allow longer videos in draft quality', () => {
        const longDuration = 1800 // 30 minutes
        
        const excellentResult = resourceManager.checkDuration(longDuration, 'excellent')
        const draftResult = resourceManager.checkDuration(longDuration, 'draft')

        expect(excellentResult.allowed).toBe(false)
        expect(draftResult.allowed).toBe(true)
      })
    })

    describe('getStatusReport method', () => {
      it('should return healthy status under normal conditions', () => {
        const report = resourceManager.getStatusReport()

        expect(report.status).toBe('healthy')
        expect(report.usage).toBeDefined()
        expect(report.limits).toBeDefined()
        expect(Array.isArray(report.recommendations)).toBe(true)
      })

      it('should return warning status under moderate load', () => {
        // Create moderate load (75% memory usage after 1.5x overhead)
        const memoryLimit = resourceManager.getLimits().maxMemoryUsage
        const fileSize = Math.floor((memoryLimit * 0.5) / 1.5) // This will use 75% memory after overhead
        
        const registered = resourceManager.registerRequest('moderate-request', fileSize)
        expect(registered).toBe(true) // Ensure registration succeeded
        
        const report = resourceManager.getStatusReport()

        expect(report.status).toBe('warning')
        expect(report.recommendations.length).toBeGreaterThan(0)
      })

      it('should return critical status under high load', () => {
        // Create critical load (95% memory usage after 1.5x overhead)
        const memoryLimit = resourceManager.getLimits().maxMemoryUsage
        const fileSize = Math.floor((memoryLimit * 0.63) / 1.5) // This will use ~95% memory after overhead
        
        const registered = resourceManager.registerRequest('critical-request', fileSize)
        expect(registered).toBe(true) // Ensure registration succeeded
        
        const report = resourceManager.getStatusReport()

        expect(report.status).toBe('critical')
        expect(report.recommendations).toContain('System is at critical load - reject new requests')
      })
    })

    describe('cleanup method', () => {
      it('should clean up all resources', () => {
        // Register some requests
        resourceManager.registerRequest('request1', 1024 * 1024)
        resourceManager.registerRequest('request2', 2 * 1024 * 1024)

        let usage = resourceManager.getUsage()
        expect(usage.activeDownloads).toBe(2)
        expect(usage.tmpStorageUsed).toBeGreaterThan(0)

        resourceManager.cleanup()

        usage = resourceManager.getUsage()
        expect(usage.activeDownloads).toBe(0)
        expect(usage.tmpStorageUsed).toBe(0)
        expect(usage.currentMemory).toBe(0)
      })
    })
  })

  describe('Utility functions', () => {
    describe('checkResourceAvailability', () => {
      it('should check resource availability', () => {
        const result = checkResourceAvailability(1024 * 1024, 'test-request')
        expect(result.allowed).toBe(true)
      })
    })

    describe('registerDownload and unregisterDownload', () => {
      it('should register and unregister downloads', () => {
        const success = registerDownload('test-download', 1024 * 1024)
        expect(success).toBe(true)

        const usage = getResourceUsage()
        expect(usage.activeDownloads).toBe(1)

        unregisterDownload('test-download', 1024 * 1024)
        
        const updatedUsage = getResourceUsage()
        expect(updatedUsage.activeDownloads).toBe(0)
      })
    })

    describe('getSystemStatus', () => {
      it('should get system status', () => {
        const status = getSystemStatus()
        
        expect(status).toHaveProperty('status')
        expect(status).toHaveProperty('usage')
        expect(status).toHaveProperty('limits')
        expect(status).toHaveProperty('recommendations')
      })
    })

    describe('getRecommendedQuality', () => {
      it('should get recommended quality', () => {
        const quality = getRecommendedQuality()
        expect(['draft', 'good', 'excellent']).toContain(quality)
      })
    })

    describe('estimateVideoFileSize', () => {
      it('should estimate video file size', () => {
        const size = estimateVideoFileSize(300, 'good') // 5 minutes, good quality
        expect(size).toBeGreaterThan(0)
        expect(size).toBeCloseTo(300 * 192 * 1000 / 8, -3) // 300s * 192kbps / 8
      })
    })

    describe('canProcessVideoDuration', () => {
      it('should check if video duration can be processed', () => {
        const shortVideo = canProcessVideoDuration(180, 'excellent') // 3 minutes
        expect(shortVideo.allowed).toBe(true)

        const longVideo = canProcessVideoDuration(3600, 'excellent') // 1 hour
        expect(longVideo.allowed).toBe(false)
      })
    })
  })

  describe('Edge cases and stress testing', () => {
    it('should handle zero file sizes', () => {
      const result = resourceManager.canProcessRequest(0)
      expect(result.allowed).toBe(true)
    })

    it('should handle negative file sizes gracefully', () => {
      const result = resourceManager.canProcessRequest(-1000)
      expect(result.allowed).toBe(true) // Negative size should be treated as 0 or no size info
    })

    it('should handle rapid register/unregister cycles', () => {
      for (let i = 0; i < 10; i++) {
        const success = resourceManager.registerRequest(`rapid-${i}`, 1024)
        expect(success).toBe(true)
        
        resourceManager.unregisterRequest(`rapid-${i}`, 1024)
      }

      const usage = resourceManager.getUsage()
      expect(usage.activeDownloads).toBe(0)
      expect(usage.tmpStorageUsed).toBe(0)
    })

    it('should handle unregistering non-existent requests', () => {
      expect(() => {
        resourceManager.unregisterRequest('non-existent')
      }).not.toThrow()

      const usage = resourceManager.getUsage()
      expect(usage.activeDownloads).toBe(0)
    })

    it('should maintain consistency under concurrent operations', () => {
      // Simulate some concurrent-like operations
      const requests = ['req1', 'req2', 'req3', 'req4']
      const fileSize = 1024 * 1024

      // Register all
      requests.forEach(req => {
        resourceManager.registerRequest(req, fileSize)
      })

      let usage = resourceManager.getUsage()
      expect(usage.activeDownloads).toBe(4)
      expect(usage.tmpStorageUsed).toBe(fileSize * 4)

      // Unregister in different order
      const shuffledRequests = ['req3', 'req1', 'req4', 'req2']
      shuffledRequests.forEach(req => {
        resourceManager.unregisterRequest(req, fileSize)
      })

      usage = resourceManager.getUsage()
      expect(usage.activeDownloads).toBe(0)
      expect(usage.tmpStorageUsed).toBe(0)
    })
  })
})