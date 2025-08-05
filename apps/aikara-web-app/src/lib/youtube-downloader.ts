import { urlValidator, validateYouTubeURL, type URLValidationResult } from './url-validator'

// Web Crypto API compatible hash function for Edge Runtime
async function createHashSHA256(data: string): Promise<string> {
  const encoder = new TextEncoder()
  const dataBuffer = encoder.encode(data)
  const hashBuffer = await crypto.subtle.digest('SHA-256', dataBuffer)
  const hashArray = Array.from(new Uint8Array(hashBuffer))
  return hashArray.map(b => b.toString(16).padStart(2, '0')).join('')
}

export interface YouTubeMetadata {
  videoId: string
  title: string
  duration: number
  thumbnail: string
  artist?: string
  album?: string
  uploadDate?: string
  viewCount?: number
  likeCount?: number
  description?: string
}

export interface DownloadOptions {
  quality: 'draft' | 'good' | 'excellent'
  format?: 'audio' | 'video'
  progressCallback?: (progress: DownloadProgress) => void
}

export interface DownloadProgress {
  percent: number
  downloaded: number
  total: number
  speed: number
  eta: number
}

export interface DownloadResult {
  success: boolean
  audioUrl?: string
  videoUrl?: string
  metadata?: YouTubeMetadata
  audioMetadata?: {
    sampleRate: number
    bitDepth: number
    bitrate: string
    format: string
    codec: string
  }
  urlValidation?: URLValidationResult
  cacheKey?: string
  fromCache?: boolean
  error?: string
}

// YouTube URL validation and ID extraction (enhanced)
export function extractVideoId(url: string): string | null {
  return urlValidator.extractVideoId(url)
}

// Validate YouTube URL (enhanced)
export function isValidYouTubeUrl(url: string): boolean {
  return urlValidator.isVideoURL(url)
}

// Comprehensive URL validation
export function validateURL(url: string): URLValidationResult {
  return validateYouTubeURL(url)
}

// Generate consistent cache key
export async function generateCacheKey(url: string, quality: string): Promise<string> {
  const videoId = extractVideoId(url)
  if (!videoId) return ''
  
  const hash = await createHashSHA256(`${videoId}_${quality}`)
  const shortHash = hash.substring(0, 16)
  
  return `yt_${shortHash}`
}

// Get quality-specific parameters
export function getQualityConfig(quality: 'draft' | 'good' | 'excellent') {
  const configs = {
    excellent: {
      audioFormat: 'bestaudio[ext=webm]/bestaudio[ext=m4a]/bestaudio',
      videoFormat: 'bestvideo[ext=webm]+bestaudio[ext=webm]/best[ext=webm]/best',
      audioCodec: 'opus',
      sampleRate: 48000,
      bitDepth: 24,
      bitrate: '320k',
      preferredCodecs: ['opus', 'aac', 'vorbis']
    },
    good: {
      audioFormat: 'bestaudio[abr<=192]/bestaudio',
      videoFormat: 'best[height<=1080]/best',
      audioCodec: 'aac',
      sampleRate: 44100,
      bitDepth: 16,
      bitrate: '192k',
      preferredCodecs: ['aac', 'opus', 'mp3']
    },
    draft: {
      audioFormat: 'worstaudio[abr>=128]/bestaudio[abr<=128]/worstaudio',
      videoFormat: 'worst[height>=480]/worst',
      audioCodec: 'mp3',
      sampleRate: 44100,
      bitDepth: 16,
      bitrate: '128k',
      preferredCodecs: ['mp3', 'aac', 'opus']
    }
  }
  
  return configs[quality]
}

// Parse duration string to seconds
export function parseDuration(duration: string): number {
  if (!duration || typeof duration !== 'string') return 0
  
  // Handle YouTube format (1h2m3s, 62m3s, 123s, etc.)
  if (duration.includes('h') || duration.includes('m') || duration.includes('s')) {
    let totalSeconds = 0
    
    // Extract hours
    const hoursMatch = duration.match(/(\d+)h/)
    if (hoursMatch) {
      totalSeconds += parseInt(hoursMatch[1], 10) * 3600
    }
    
    // Extract minutes
    const minutesMatch = duration.match(/(\d+)m/)
    if (minutesMatch) {
      totalSeconds += parseInt(minutesMatch[1], 10) * 60
    }
    
    // Extract seconds
    const secondsMatch = duration.match(/(\d+)s/)
    if (secondsMatch) {
      totalSeconds += parseInt(secondsMatch[1], 10)
    }
    
    return totalSeconds
  }
  
  // Handle pure number (assume seconds)
  const numOnly = parseInt(duration, 10)
  if (!isNaN(numOnly)) {
    return numOnly
  }
  
  // Handle time format (MM:SS or HH:MM:SS)
  const parts = duration.split(':').reverse()
  let seconds = 0
  
  for (let i = 0; i < parts.length; i++) {
    const part = parseInt(parts[i], 10)
    if (isNaN(part)) return 0
    seconds += part * Math.pow(60, i)
  }
  
  return seconds
}

// Format bytes to human readable
export function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 Bytes'
  
  const k = 1024
  const sizes = ['Bytes', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

// Calculate ETA from speed and remaining
export function calculateETA(downloaded: number, total: number, speed: number): number {
  if (speed <= 0 || total <= 0 || downloaded >= total) return 0
  const remaining = total - downloaded
  return Math.round(remaining / speed)
}

// Format time in seconds to readable format
export function formatTime(seconds: number): string {
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  const s = Math.floor(seconds % 60)
  
  if (h > 0) {
    return `${h}:${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`
  }
  return `${m}:${s.toString().padStart(2, '0')}`
}

// Create download progress handler
export function createProgressHandler(callback?: (progress: DownloadProgress) => void) {
  let startTime = Date.now()
  let lastBytes = 0
  
  return (downloaded: number, total: number) => {
    const now = Date.now()
    const elapsed = (now - startTime) / 1000
    const speed = downloaded / elapsed
    const percent = total > 0 ? (downloaded / total) * 100 : 0
    const eta = calculateETA(downloaded, total, speed)
    
    if (callback) {
      callback({
        percent: Math.round(percent),
        downloaded,
        total,
        speed,
        eta
      })
    }
    
    lastBytes = downloaded
  }
}

// YouTube Data API integration (if API key is available)
export async function fetchVideoMetadata(videoId: string): Promise<YouTubeMetadata | null> {
  try {
    // Try YouTube oEmbed API first (no key required)
    const oembedUrl = `https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=${videoId}&format=json`
    const response = await fetch(oembedUrl)
    
    if (response.ok) {
      const data = await response.json()
      
      return {
        videoId,
        title: data.title || 'Unknown Title',
        duration: 0, // oEmbed doesn't provide duration
        thumbnail: data.thumbnail_url || `https://img.youtube.com/vi/${videoId}/maxresdefault.jpg`,
        artist: data.author_name || 'Unknown Artist',
        uploadDate: data.upload_date
      }
    }
    
    // Fallback to basic metadata
    return {
      videoId,
      title: 'YouTube Video',
      duration: 0,
      thumbnail: `https://img.youtube.com/vi/${videoId}/maxresdefault.jpg`
    }
    
  } catch (error) {
    console.error('Failed to fetch video metadata:', error)
    return null
  }
}

// Real YouTube download using ytdl-core
export async function downloadYouTubeAudio(
  url: string, 
  options: DownloadOptions
): Promise<DownloadResult> {
  // Comprehensive URL validation
  const urlValidation = validateURL(url)
  
  if (!urlValidation.isValid) {
    return {
      success: false,
      error: urlValidation.error || 'Invalid YouTube URL',
      urlValidation
    }
  }
  
  const videoId = urlValidation.videoId!
  const normalizedUrl = urlValidation.normalizedUrl || url
  const cacheKey = await generateCacheKey(normalizedUrl, options.quality)
  const qualityConfig = getQualityConfig(options.quality)
  
  try {
    // Use the real YouTube download API
    const downloadResponse = await fetch('/api/youtube-download', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        url: normalizedUrl,
        quality: options.quality
      })
    })
    
    if (!downloadResponse.ok) {
      const errorData = await downloadResponse.json().catch(() => ({}))
      throw new Error(errorData.error || `HTTP ${downloadResponse.status}`)
    }
    
    const downloadData = await downloadResponse.json()
    
    if (!downloadData.success) {
      throw new Error(downloadData.error || 'Download failed')
    }
    
    const result: DownloadResult = {
      success: true,
      audioUrl: downloadData.audioUrl,
      videoUrl: normalizedUrl,
      metadata: downloadData.metadata ? {
        videoId: downloadData.videoId || videoId,
        title: downloadData.metadata.title,
        duration: downloadData.metadata.duration,
        thumbnail: downloadData.metadata.thumbnail,
        artist: downloadData.metadata.artist,
        album: downloadData.metadata.album,
        uploadDate: downloadData.metadata.uploadDate,
        viewCount: downloadData.metadata.viewCount
      } : undefined,
      audioMetadata: {
        sampleRate: downloadData.metadata?.sampleRate || qualityConfig.sampleRate,
        bitDepth: downloadData.metadata?.bitDepth || qualityConfig.bitDepth,
        bitrate: qualityConfig.bitrate,
        format: downloadData.metadata?.format || 'webm',
        codec: qualityConfig.audioCodec
      },
      urlValidation,
      cacheKey,
      fromCache: downloadData.cacheHit || false
    }
    
    return result
    
  } catch (error) {
    console.error('YouTube download error:', error)
    return {
      success: false,
      error: error instanceof Error ? error.message : 'Download failed',
      urlValidation
    }
  }
}

// Client-side progress tracking for streaming downloads
export class StreamingDownloadTracker {
  private startTime: number
  private downloadedBytes: number = 0
  private totalBytes: number = 0
  private progressCallback?: (progress: DownloadProgress) => void
  
  constructor(progressCallback?: (progress: DownloadProgress) => void) {
    this.startTime = Date.now()
    this.progressCallback = progressCallback
  }
  
  updateProgress(downloaded: number, total?: number) {
    this.downloadedBytes = downloaded
    if (total) this.totalBytes = total
    
    const elapsed = (Date.now() - this.startTime) / 1000
    const speed = elapsed > 0 ? downloaded / elapsed : 0
    const percent = this.totalBytes > 0 ? (downloaded / this.totalBytes) * 100 : 0
    const eta = calculateETA(downloaded, this.totalBytes, speed)
    
    if (this.progressCallback) {
      this.progressCallback({
        percent: Math.round(percent),
        downloaded,
        total: this.totalBytes,
        speed,
        eta
      })
    }
  }
  
  complete() {
    if (this.progressCallback && this.totalBytes > 0) {
      this.progressCallback({
        percent: 100,
        downloaded: this.totalBytes,
        total: this.totalBytes,
        speed: 0,
        eta: 0
      })
    }
  }
}