// Cache manager for Vercel Edge Runtime
// Uses in-memory cache for the duration of the function execution
// For persistent caching, integrate with Vercel KV or similar service

interface CacheEntry<T> {
  data: T
  timestamp: number
  expiresAt: number
}

class EdgeCacheManager {
  private cache = new Map<string, CacheEntry<any>>()
  private maxSize: number
  private defaultTTL: number

  constructor(maxSize: number = 100, defaultTTL: number = 3600000) { // 1 hour default
    this.maxSize = maxSize
    this.defaultTTL = defaultTTL
  }

  // Set cache entry
  set<T>(key: string, data: T, ttl?: number): void {
    const now = Date.now()
    const expiresAt = now + (ttl || this.defaultTTL)

    // Clean up expired entries first
    this.cleanup()

    // If cache is full, remove oldest entry
    if (this.cache.size >= this.maxSize) {
      const oldestKey = this.cache.keys().next().value
      if (oldestKey) {
        this.cache.delete(oldestKey)
      }
    }

    this.cache.set(key, {
      data,
      timestamp: now,
      expiresAt
    })
  }

  // Get cache entry
  get<T>(key: string): T | null {
    const entry = this.cache.get(key)
    
    if (!entry) {
      return null
    }

    // Check if expired
    if (Date.now() > entry.expiresAt) {
      this.cache.delete(key)
      return null
    }

    return entry.data as T
  }

  // Check if key exists and is not expired
  has(key: string): boolean {
    const entry = this.cache.get(key)
    
    if (!entry) {
      return false
    }

    if (Date.now() > entry.expiresAt) {
      this.cache.delete(key)
      return false
    }

    return true
  }

  // Delete specific key
  delete(key: string): boolean {
    return this.cache.delete(key)
  }

  // Clear all cache
  clear(): void {
    this.cache.clear()
  }

  // Clean up expired entries
  cleanup(): void {
    const now = Date.now()
    
    Array.from(this.cache.entries()).forEach(([key, entry]) => {
      if (now > entry.expiresAt) {
        this.cache.delete(key)
      }
    })
  }

  // Get cache stats
  getStats() {
    const now = Date.now()
    let validEntries = 0
    let expiredEntries = 0

    Array.from(this.cache.values()).forEach(entry => {
      if (now > entry.expiresAt) {
        expiredEntries++
      } else {
        validEntries++
      }
    })

    return {
      totalEntries: this.cache.size,
      validEntries,
      expiredEntries,
      maxSize: this.maxSize,
      hitRate: this.calculateHitRate()
    }
  }

  private calculateHitRate(): number {
    // This would need hit/miss tracking in a real implementation
    return 0
  }
}

// Singleton instance for edge runtime
const edgeCache = new EdgeCacheManager()

// Helper functions for YouTube download caching
export function getCachedDownload(cacheKey: string) {
  return edgeCache.get(cacheKey)
}

export function setCachedDownload(cacheKey: string, data: any, ttl?: number) {
  // Cache for 1 hour by default
  edgeCache.set(cacheKey, data, ttl || 3600000)
}

export function hasCachedDownload(cacheKey: string): boolean {
  return edgeCache.has(cacheKey)
}

export function deleteCachedDownload(cacheKey: string): boolean {
  return edgeCache.delete(cacheKey)
}

export function clearDownloadCache(): void {
  edgeCache.clear()
}

export function getCacheStats() {
  return edgeCache.getStats()
}

// Cache key generation utilities
export function generateDownloadCacheKey(url: string, quality: string): string {
  const urlHash = btoa(url).replace(/[^a-zA-Z0-9]/g, '').substring(0, 16)
  return `dl_${urlHash}_${quality}`
}

export function generateMetadataCacheKey(videoId: string): string {
  return `meta_${videoId}`
}

export function generateAudioCacheKey(videoId: string, quality: string): string {
  return `audio_${videoId}_${quality}`
}

// Persistent cache integration (for future use with Vercel KV)
export class PersistentCacheManager {
  private kvStore: any // Would be Vercel KV instance
  
  constructor(kvStore?: any) {
    this.kvStore = kvStore
  }

  async get<T>(key: string): Promise<T | null> {
    if (!this.kvStore) return null
    
    try {
      const data = await this.kvStore.get(key)
      return data ? JSON.parse(data) : null
    } catch (error) {
      console.error('Cache get error:', error)
      return null
    }
  }

  async set<T>(key: string, data: T, ttl?: number): Promise<void> {
    if (!this.kvStore) return
    
    try {
      const serialized = JSON.stringify(data)
      if (ttl) {
        await this.kvStore.setex(key, ttl, serialized)
      } else {
        await this.kvStore.set(key, serialized)
      }
    } catch (error) {
      console.error('Cache set error:', error)
    }
  }

  async has(key: string): Promise<boolean> {
    if (!this.kvStore) return false
    
    try {
      const exists = await this.kvStore.exists(key)
      return exists === 1
    } catch (error) {
      console.error('Cache exists error:', error)
      return false
    }
  }

  async delete(key: string): Promise<boolean> {
    if (!this.kvStore) return false
    
    try {
      const result = await this.kvStore.del(key)
      return result === 1
    } catch (error) {
      console.error('Cache delete error:', error)
      return false
    }
  }
}

// Export singleton instance
export default edgeCache