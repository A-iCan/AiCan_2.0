// Comprehensive URL validation and format detection for YouTube URLs

export interface URLValidationResult {
  isValid: boolean
  videoId?: string
  platform: 'youtube' | 'unknown'
  urlType: 'watch' | 'embed' | 'share' | 'shorts' | 'live' | 'playlist' | 'channel' | 'unknown'
  originalUrl: string
  normalizedUrl?: string
  error?: string
  warnings?: string[]
  metadata?: {
    hasTimestamp?: boolean
    timestamp?: number
    hasPlaylist?: boolean
    playlistId?: string
    channelId?: string
    quality?: string
  }
}

export interface YouTubeURLPatterns {
  watch: RegExp[]
  embed: RegExp[]
  share: RegExp[]
  shorts: RegExp[]
  live: RegExp[]
  playlist: RegExp[]
  channel: RegExp[]
}

// Comprehensive YouTube URL patterns
const YOUTUBE_PATTERNS: YouTubeURLPatterns = {
  watch: [
    /^https?:\/\/(www\.)?youtube\.com\/watch\?v=([a-zA-Z0-9_-]{11})/,
    /^https?:\/\/(www\.)?youtube\.com\/watch\?.*[&?]v=([a-zA-Z0-9_-]{11})/,
    /^https?:\/\/(www\.)?youtube\.com\/v\/([a-zA-Z0-9_-]{11})/
  ],
  embed: [
    /^https?:\/\/(www\.)?youtube\.com\/embed\/([a-zA-Z0-9_-]{11})/,
    /^https?:\/\/(www\.)?youtube-nocookie\.com\/embed\/([a-zA-Z0-9_-]{11})/
  ],
  share: [
    /^https?:\/\/youtu\.be\/([a-zA-Z0-9_-]{11})/,
    /^https?:\/\/(www\.)?youtube\.com\/attribution_link.*[&?]v=([a-zA-Z0-9_-]{11})/
  ],
  shorts: [
    /^https?:\/\/(www\.)?youtube\.com\/shorts\/([a-zA-Z0-9_-]{11})/
  ],
  live: [
    /^https?:\/\/(www\.)?youtube\.com\/live\/([a-zA-Z0-9_-]{11})/,
    /^https?:\/\/(www\.)?youtube\.com\/watch\?v=([a-zA-Z0-9_-]{11}).*[&?]live=1/
  ],
  playlist: [
    /^https?:\/\/(www\.)?youtube\.com\/playlist\?list=([a-zA-Z0-9_-]+)/,
    /^https?:\/\/(www\.)?youtube\.com\/watch\?.*[&?]list=([a-zA-Z0-9_-]+)/
  ],
  channel: [
    /^https?:\/\/(www\.)?youtube\.com\/channel\/([a-zA-Z0-9_-]+)/,
    /^https?:\/\/(www\.)?youtube\.com\/c\/([a-zA-Z0-9_-]+)/,
    /^https?:\/\/(www\.)?youtube\.com\/user\/([a-zA-Z0-9_-]+)/,
    /^https?:\/\/(www\.)?youtube\.com\/@([a-zA-Z0-9_.-]+)/
  ]
}

// Additional patterns for edge cases
const ADDITIONAL_PATTERNS = [
  // Mobile URLs
  /^https?:\/\/m\.youtube\.com\/watch\?v=([a-zA-Z0-9_-]{11})/,
  /^https?:\/\/m\.youtube\.com\/watch\?.*[&?]v=([a-zA-Z0-9_-]{11})/,
  
  // Gaming URLs
  /^https?:\/\/gaming\.youtube\.com\/watch\?v=([a-zA-Z0-9_-]{11})/,
  
  // Music URLs
  /^https?:\/\/music\.youtube\.com\/watch\?v=([a-zA-Z0-9_-]{11})/,
  
  // International domains (use non-capturing group for domain pattern)
  /^https?:\/\/youtube\.(?:[a-z]{2,3}|co\.[a-z]{2})\/watch\?v=([a-zA-Z0-9_-]{11})/,
  /^https?:\/\/youtube\.(?:[a-z]{2,3}|co\.[a-z]{2})\/watch\?.*[&?]v=([a-zA-Z0-9_-]{11})/
]

export class YouTubeURLValidator {
  private patterns: YouTubeURLPatterns
  private additionalPatterns: RegExp[]

  constructor() {
    this.patterns = YOUTUBE_PATTERNS
    this.additionalPatterns = ADDITIONAL_PATTERNS
  }

  // Main validation method
  validate(url: string): URLValidationResult {
    const result: URLValidationResult = {
      isValid: false,
      platform: 'unknown',
      urlType: 'unknown',
      originalUrl: url
    }

    // Basic URL format check
    if (!this.isValidURL(url)) {
      result.error = 'Invalid URL format'
      return result
    }

    // Check if it's a YouTube URL
    if (!this.isYouTubeURL(url)) {
      result.error = 'Not a YouTube URL'
      return result
    }

    result.platform = 'youtube'

    // Determine URL type and extract video ID
    const urlTypeResult = this.determineURLType(url)
    result.urlType = urlTypeResult.type
    result.videoId = urlTypeResult.videoId

    // Reject URLs that are primarily playlists or channels
    if (result.urlType === 'playlist' || result.urlType === 'channel') {
      result.error = `${result.urlType} URLs are not supported. Please provide a direct video URL.`
      result.videoId = undefined  // Clear the extracted ID since this is not a video URL
      return result
    }

    if (result.videoId) {
      result.isValid = true
      result.normalizedUrl = this.normalizeURL(url, result.videoId)
      result.metadata = this.extractMetadata(url)
      result.warnings = this.generateWarnings(url, result)
    } else {
      result.error = `Cannot extract video ID from ${result.urlType} URL`
    }

    return result
  }

  // Check if string is a valid URL
  private isValidURL(str: string): boolean {
    try {
      new URL(str)
      return true
    } catch {
      return false
    }
  }

  // Check if URL is from YouTube domain
  private isYouTubeURL(url: string): boolean {
    try {
      const urlObj = new URL(url)
      const hostname = urlObj.hostname.toLowerCase()
      
      const youtubeDomains = [
        'youtube.com',
        'www.youtube.com',
        'm.youtube.com',
        'youtu.be',
        'gaming.youtube.com',
        'music.youtube.com',
        'youtube-nocookie.com',
        'www.youtube-nocookie.com'
      ]
      
      // Check for international YouTube domains (including co.uk, com.au, etc.)
      const internationalPattern = /^youtube\.([a-z]{2,3}|co\.[a-z]{2})$/
      
      return youtubeDomains.includes(hostname) || 
             internationalPattern.test(hostname)
    } catch {
      return false
    }
  }

  // Determine URL type and extract video ID
  private determineURLType(url: string): { type: keyof YouTubeURLPatterns | 'unknown', videoId?: string } {
    // Check standard patterns
    for (const [type, patterns] of Object.entries(this.patterns)) {
      for (const pattern of patterns) {
        const match = url.match(pattern)
        if (match) {
          return {
            type: type as keyof YouTubeURLPatterns,
            videoId: match[2] || match[1]
          }
        }
      }
    }

    // Check additional patterns
    for (const pattern of this.additionalPatterns) {
      const match = url.match(pattern)
      if (match) {
        return {
          type: 'watch',
          videoId: match[1]
        }
      }
    }

    return { type: 'unknown' }
  }

  // Extract additional metadata from URL
  private extractMetadata(url: string): URLValidationResult['metadata'] {
    const metadata: URLValidationResult['metadata'] = {}
    
    try {
      const urlObj = new URL(url)
      const params = urlObj.searchParams

      // Check for timestamp
      const t = params.get('t')
      const start = params.get('start')
      if (t || start) {
        metadata.hasTimestamp = true
        metadata.timestamp = this.parseTimestamp(t || start || '0')
      }

      // Check for playlist
      const list = params.get('list')
      if (list) {
        metadata.hasPlaylist = true
        metadata.playlistId = list
      }

      // Extract quality parameter if present
      const quality = params.get('quality')
      if (quality) {
        metadata.quality = quality
      }

      // Extract channel ID from certain URL types
      if (url.includes('/channel/')) {
        const channelMatch = url.match(/\/channel\/([a-zA-Z0-9_-]+)/)
        if (channelMatch) {
          metadata.channelId = channelMatch[1]
        }
      }

    } catch (error) {
      // Ignore URL parsing errors for metadata
    }

    return metadata
  }

  // Parse timestamp from various formats
  private parseTimestamp(timestamp: string): number {
    // Handle formats like: 1h2m3s, 62m3s, 123s, 123
    const timePattern = /(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s?)?/
    const match = timestamp.match(timePattern)
    
    if (match) {
      const hours = parseInt(match[1] || '0', 10)
      const minutes = parseInt(match[2] || '0', 10)
      const seconds = parseInt(match[3] || '0', 10)
      
      return hours * 3600 + minutes * 60 + seconds
    }
    
    // Fallback to plain number
    return parseInt(timestamp, 10) || 0
  }

  // Generate warnings for potential issues
  private generateWarnings(url: string, result: URLValidationResult): string[] {
    const warnings: string[] = []

    // Warn about playlist URLs
    if (result.metadata?.hasPlaylist) {
      warnings.push('URL contains playlist parameter - only the specific video will be processed')
    }

    // Warn about timestamps
    if (result.metadata?.hasTimestamp) {
      warnings.push('URL contains timestamp - full video will be downloaded')
    }

    // Warn about shorts
    if (result.urlType === 'shorts') {
      warnings.push('YouTube Shorts may have limited audio quality')
    }

    // Warn about live streams
    if (result.urlType === 'live') {
      warnings.push('Live streams cannot be processed - wait for the stream to end')
    }

    // Warn about mobile URLs
    if (url.includes('m.youtube.com')) {
      warnings.push('Mobile URL detected - using standard YouTube URL is recommended')
    }

    return warnings
  }

  // Normalize URL to standard format
  private normalizeURL(url: string, videoId: string): string {
    return `https://www.youtube.com/watch?v=${videoId}`
  }

  // Validate video ID format
  isValidVideoId(videoId: string): boolean {
    return /^[a-zA-Z0-9_-]{11}$/.test(videoId)
  }

  // Extract video ID from any YouTube URL
  extractVideoId(url: string): string | null {
    const result = this.validate(url)
    return result.videoId || null
  }

  // Check if URL is a valid YouTube video URL (not playlist, channel, etc.)
  isVideoURL(url: string): boolean {
    const result = this.validate(url)
    return result.isValid && ['watch', 'embed', 'share', 'shorts'].includes(result.urlType)
  }

  // Get clean video URL without extra parameters
  getCleanVideoURL(url: string): string | null {
    const videoId = this.extractVideoId(url)
    return videoId ? `https://www.youtube.com/watch?v=${videoId}` : null
  }

  // Batch validate multiple URLs
  validateBatch(urls: string[]): URLValidationResult[] {
    return urls.map(url => this.validate(url))
  }

  // Get supported URL examples for documentation
  getSupportedURLExamples(): { [key: string]: string[] } {
    return {
      'Standard Watch URLs': [
        'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
        'https://youtube.com/watch?v=dQw4w9WgXcQ&t=30s',
        'https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PLxyz'
      ],
      'Short URLs': [
        'https://youtu.be/dQw4w9WgXcQ',
        'https://youtu.be/dQw4w9WgXcQ?t=30'
      ],
      'Embed URLs': [
        'https://www.youtube.com/embed/dQw4w9WgXcQ',
        'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ'
      ],
      'Shorts URLs': [
        'https://www.youtube.com/shorts/dQw4w9WgXcQ'
      ],
      'Mobile URLs': [
        'https://m.youtube.com/watch?v=dQw4w9WgXcQ'
      ]
    }
  }
}

// Singleton instance
export const urlValidator = new YouTubeURLValidator()

// Convenience functions
export function validateYouTubeURL(url: string): URLValidationResult {
  return urlValidator.validate(url)
}

export function extractVideoId(url: string): string | null {
  return urlValidator.extractVideoId(url)
}

export function isValidYouTubeURL(url: string): boolean {
  return urlValidator.isVideoURL(url)
}

export function normalizeYouTubeURL(url: string): string | null {
  return urlValidator.getCleanVideoURL(url)
}

// Export types and validator
export default urlValidator