// Resource management for Vercel Edge Runtime constraints
// Handles file size limits, memory usage, and concurrent request management

export interface ResourceLimits {
  maxFileSize: number      // Maximum file size in bytes
  maxMemoryUsage: number   // Maximum memory usage in bytes  
  maxConcurrentDownloads: number  // Maximum concurrent downloads
  maxProcessingTime: number // Maximum processing time in ms
  maxTmpStorage: number    // Maximum /tmp storage in bytes
  maxResponseSize: number  // Maximum response size in bytes
}

export interface ResourceUsage {
  currentMemory: number
  peakMemory: number
  activeDownloads: number
  tmpStorageUsed: number
  processingTimeElapsed: number
  totalBytesProcessed: number
}

export interface ResourceCheck {
  allowed: boolean
  reason?: string
  suggestedAction?: string
  availableMemory?: number
  availableStorage?: number
}

// Vercel Edge Runtime limits
const VERCEL_LIMITS: ResourceLimits = {
  maxFileSize: 45 * 1024 * 1024,      // 45MB (leaving 5MB buffer from 50MB limit)
  maxMemoryUsage: 100 * 1024 * 1024,  // 100MB memory limit (conservative estimate)
  maxConcurrentDownloads: 5,          // Conservative concurrent limit
  maxProcessingTime: 25 * 1000,       // 25 seconds (5s buffer from 30s limit)
  maxTmpStorage: 45 * 1024 * 1024,    // 45MB /tmp storage
  maxResponseSize: 4.5 * 1024 * 1024  // 4.5MB response size
}

export class ResourceManager {
  private limits: ResourceLimits
  private currentUsage: ResourceUsage
  private activeRequests = new Set<string>()
  private startTime: number

  constructor(customLimits?: Partial<ResourceLimits>) {
    this.limits = { ...VERCEL_LIMITS, ...customLimits }
    this.startTime = Date.now()
    this.currentUsage = {
      currentMemory: 0,
      peakMemory: 0,
      activeDownloads: 0,
      tmpStorageUsed: 0,
      processingTimeElapsed: 0,
      totalBytesProcessed: 0
    }
  }

  // Check if a new download request can be processed
  canProcessRequest(estimatedSize?: number, requestId?: string): ResourceCheck {
    this.updateUsage()

    // Check processing time limit
    if (this.currentUsage.processingTimeElapsed > this.limits.maxProcessingTime) {
      return {
        allowed: false,
        reason: 'Processing time limit exceeded',
        suggestedAction: 'Request timed out. Please try again with a shorter video.'
      }
    }

    // Check concurrent downloads
    if (this.currentUsage.activeDownloads >= this.limits.maxConcurrentDownloads) {
      return {
        allowed: false,
        reason: 'Too many concurrent downloads',
        suggestedAction: 'Please wait for other downloads to complete before starting a new one.'
      }
    }

    // Check file size if provided
    if (estimatedSize) {
      if (estimatedSize > this.limits.maxFileSize) {
        return {
          allowed: false,
          reason: 'File size exceeds limit',
          suggestedAction: `File size (${this.formatBytes(estimatedSize)}) exceeds the maximum allowed size of ${this.formatBytes(this.limits.maxFileSize)}. Try using draft quality or a shorter video.`
        }
      }

      // Check available storage
      const availableStorage = this.limits.maxTmpStorage - this.currentUsage.tmpStorageUsed
      if (estimatedSize > availableStorage) {
        return {
          allowed: false,
          reason: 'Insufficient storage space',
          suggestedAction: `Not enough storage space available. Need ${this.formatBytes(estimatedSize)}, but only ${this.formatBytes(availableStorage)} available.`,
          availableStorage
        }
      }
    }

    // Check memory usage
    const availableMemory = this.limits.maxMemoryUsage - this.currentUsage.currentMemory
    const estimatedMemoryUsage = (estimatedSize || 0) * 1.5 // Assume 1.5x overhead
    
    if (estimatedMemoryUsage > availableMemory) {
      return {
        allowed: false,
        reason: 'Insufficient memory',
        suggestedAction: `Not enough memory available. Try using draft quality or wait for other operations to complete.`,
        availableMemory
      }
    }

    return {
      allowed: true,
      availableMemory,
      availableStorage: this.limits.maxTmpStorage - this.currentUsage.tmpStorageUsed
    }
  }

  // Register a new request
  registerRequest(requestId: string, estimatedSize?: number): boolean {
    const check = this.canProcessRequest(estimatedSize, requestId)
    
    if (!check.allowed) {
      return false
    }

    this.activeRequests.add(requestId)
    this.currentUsage.activeDownloads = this.activeRequests.size
    
    if (estimatedSize) {
      this.currentUsage.tmpStorageUsed += estimatedSize
      this.currentUsage.currentMemory += estimatedSize * 1.5 // Memory overhead
    }

    return true
  }

  // Unregister a completed request
  unregisterRequest(requestId: string, actualSize?: number): void {
    if (this.activeRequests.has(requestId)) {
      this.activeRequests.delete(requestId)
      this.currentUsage.activeDownloads = this.activeRequests.size

      if (actualSize) {
        this.currentUsage.tmpStorageUsed = Math.max(0, this.currentUsage.tmpStorageUsed - actualSize)
        this.currentUsage.currentMemory = Math.max(0, this.currentUsage.currentMemory - actualSize * 1.5)
        this.currentUsage.totalBytesProcessed += actualSize
      }
    }
  }

  // Update current resource usage
  private updateUsage(): void {
    this.currentUsage.processingTimeElapsed = Date.now() - this.startTime

    // Update peak memory
    if (this.currentUsage.currentMemory > this.currentUsage.peakMemory) {
      this.currentUsage.peakMemory = this.currentUsage.currentMemory
    }
  }

  // Get current resource usage
  getUsage(): ResourceUsage {
    this.updateUsage()
    return { ...this.currentUsage }
  }

  // Get resource limits
  getLimits(): ResourceLimits {
    return { ...this.limits }
  }

  // Check if system is under high load
  isHighLoad(): boolean {
    this.updateUsage()
    
    const memoryUsagePercent = (this.currentUsage.currentMemory / this.limits.maxMemoryUsage) * 100
    const storageUsagePercent = (this.currentUsage.tmpStorageUsed / this.limits.maxTmpStorage) * 100
    const timeUsagePercent = (this.currentUsage.processingTimeElapsed / this.limits.maxProcessingTime) * 100
    const concurrencyUsagePercent = (this.currentUsage.activeDownloads / this.limits.maxConcurrentDownloads) * 100

    return memoryUsagePercent > 80 || 
           storageUsagePercent > 80 || 
           timeUsagePercent > 80 || 
           concurrencyUsagePercent > 80
  }

  // Get recommended quality based on current load
  getRecommendedQuality(): 'draft' | 'good' | 'excellent' {
    if (this.isHighLoad()) {
      return 'draft'
    }

    const memoryUsagePercent = (this.currentUsage.currentMemory / this.limits.maxMemoryUsage) * 100
    const storageUsagePercent = (this.currentUsage.tmpStorageUsed / this.limits.maxTmpStorage) * 100

    if (memoryUsagePercent > 60 || storageUsagePercent > 60) {
      return 'good'
    }

    return 'excellent'
  }

  // Estimate file size based on duration and quality
  estimateFileSize(durationSeconds: number, quality: 'draft' | 'good' | 'excellent'): number {
    const bitrateMap = {
      draft: 128,   // kbps
      good: 192,    // kbps
      excellent: 320 // kbps
    }

    const bitrate = bitrateMap[quality]
    return Math.ceil((durationSeconds * bitrate * 1000) / 8) // Convert to bytes
  }

  // Check if a video duration is acceptable
  checkDuration(durationSeconds: number, quality: 'draft' | 'good' | 'excellent'): ResourceCheck {
    const estimatedSize = this.estimateFileSize(durationSeconds, quality)
    return this.canProcessRequest(estimatedSize)
  }

  // Format bytes to human readable string
  private formatBytes(bytes: number): string {
    if (bytes === 0) return '0 Bytes'
    
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  // Get system status report
  getStatusReport(): {
    status: 'healthy' | 'warning' | 'critical'
    usage: ResourceUsage
    limits: ResourceLimits
    recommendations: string[]
  } {
    this.updateUsage()
    
    const memoryPercent = (this.currentUsage.currentMemory / this.limits.maxMemoryUsage) * 100
    const storagePercent = (this.currentUsage.tmpStorageUsed / this.limits.maxTmpStorage) * 100
    const timePercent = (this.currentUsage.processingTimeElapsed / this.limits.maxProcessingTime) * 100
    const concurrencyPercent = (this.currentUsage.activeDownloads / this.limits.maxConcurrentDownloads) * 100

    let status: 'healthy' | 'warning' | 'critical' = 'healthy'
    const recommendations: string[] = []

    if (memoryPercent > 90 || storagePercent > 90 || timePercent > 90 || concurrencyPercent > 90) {
      status = 'critical'
      recommendations.push('System is at critical load - reject new requests')
    } else if (memoryPercent > 70 || storagePercent > 70 || timePercent > 70 || concurrencyPercent > 70) {
      status = 'warning'
      recommendations.push('System is under high load - use draft quality only')
    }

    if (memoryPercent > 60) {
      recommendations.push('High memory usage detected')
    }

    if (storagePercent > 60) {
      recommendations.push('High storage usage detected')
    }

    if (timePercent > 60) {
      recommendations.push('Processing time approaching limit')
    }

    if (concurrencyPercent > 60) {
      recommendations.push('High number of concurrent downloads')
    }

    return {
      status,
      usage: this.currentUsage,
      limits: this.limits,
      recommendations
    }
  }

  // Clean up resources (call on shutdown)
  cleanup(): void {
    this.activeRequests.clear()
    this.currentUsage = {
      currentMemory: 0,
      peakMemory: this.currentUsage.peakMemory,
      activeDownloads: 0,
      tmpStorageUsed: 0,
      processingTimeElapsed: this.currentUsage.processingTimeElapsed,
      totalBytesProcessed: this.currentUsage.totalBytesProcessed
    }
  }
}

// Singleton instance for edge runtime
const resourceManager = new ResourceManager()

// Utility functions
export function checkResourceAvailability(
  estimatedSize?: number, 
  requestId?: string
): ResourceCheck {
  return resourceManager.canProcessRequest(estimatedSize, requestId)
}

export function registerDownload(requestId: string, estimatedSize?: number): boolean {
  return resourceManager.registerRequest(requestId, estimatedSize)
}

export function unregisterDownload(requestId: string, actualSize?: number): void {
  resourceManager.unregisterRequest(requestId, actualSize)
}

export function getResourceUsage(): ResourceUsage {
  return resourceManager.getUsage()
}

export function getSystemStatus() {
  return resourceManager.getStatusReport()
}

export function getRecommendedQuality(): 'draft' | 'good' | 'excellent' {
  return resourceManager.getRecommendedQuality()
}

export function estimateVideoFileSize(
  durationSeconds: number, 
  quality: 'draft' | 'good' | 'excellent'
): number {
  return resourceManager.estimateFileSize(durationSeconds, quality)
}

export function canProcessVideoDuration(
  durationSeconds: number, 
  quality: 'draft' | 'good' | 'excellent'
): ResourceCheck {
  return resourceManager.checkDuration(durationSeconds, quality)
}

// Export singleton
export default resourceManager