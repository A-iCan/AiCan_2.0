import { NextRequest, NextResponse } from 'next/server'
import { errorHandler, YouTubeDownloadError, ErrorType, createTimeoutPromise, isRetryableError } from '@/lib/error-handler'
import { getCachedDownload, setCachedDownload, hasCachedDownload } from '@/lib/cache-manager'
import progressManager from '@/lib/download-progress'
import { validateYouTubeURL } from '@/lib/url-validator'
import resourceManager, { checkResourceAvailability, registerDownload, unregisterDownload, estimateVideoFileSize } from '@/lib/resource-manager'

export const runtime = 'edge' // Use Edge Runtime for better performance
export const maxDuration = 30 // Maximum execution time in seconds

interface DownloadRequest {
  url: string
  quality?: 'draft' | 'good' | 'excellent'
}

interface DownloadResponse {
  success: boolean
  audioUrl?: string
  videoUrl?: string
  sessionId?: string
  progressUrl?: string
  metadata?: {
    title: string
    duration: number
    thumbnail: string
    artist?: string
    album?: string
    sampleRate: number
    bitDepth: number
    format: string
  }
  cacheHit?: boolean
  error?: string
}

// Generate cache key from URL
async function getCacheKey(url: string): Promise<string> {
  const encoder = new TextEncoder()
  const data = encoder.encode(url)
  const hashBuffer = await crypto.subtle.digest('SHA-256', data)
  const hashArray = Array.from(new Uint8Array(hashBuffer))
  const hex = hashArray.map(b => b.toString(16).padStart(2, '0')).join('')
  return hex.substring(0, 16)
}

// Extract video ID from various YouTube URL formats
function extractVideoId(url: string): string | null {
  const patterns = [
    /(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/v\/)([^&\n?#]+)/,
    /youtube\.com\/shorts\/([^&\n?#]+)/,
    /youtube\.com\/live\/([^&\n?#]+)/
  ]
  
  for (const pattern of patterns) {
    const match = url.match(pattern)
    if (match) return match[1]
  }
  
  return null
}

// Get quality parameters based on requested quality
function getQualityParams(quality: 'draft' | 'good' | 'excellent') {
  switch (quality) {
    case 'excellent':
      return {
        audioFormat: 'bestaudio[acodec=opus]/bestaudio[acodec=aac]/bestaudio',
        sampleRate: 48000,
        bitDepth: 24,
        bitrate: '320k'
      }
    case 'good':
      return {
        audioFormat: 'bestaudio[abr<=192]/bestaudio',
        sampleRate: 44100,
        bitDepth: 16,
        bitrate: '192k'
      }
    case 'draft':
      return {
        audioFormat: 'worstaudio[abr>=128]/bestaudio[abr<=128]',
        sampleRate: 44100,
        bitDepth: 16,
        bitrate: '128k'
      }
  }
}

export async function POST(request: NextRequest) {
  try {
    const data = await request.json() as DownloadRequest
    
    if (!data.url) {
      throw new YouTubeDownloadError({
        type: ErrorType.INVALID_URL,
        message: 'No URL provided',
        statusCode: 400,
        retryable: false,
        fallbackAvailable: false
      })
    }
    
    // Comprehensive URL validation
    const urlValidation = validateYouTubeURL(data.url)
    if (!urlValidation.isValid) {
      const errorType = urlValidation.urlType === 'live' ? ErrorType.LIVE_STREAM :
                       urlValidation.urlType === 'playlist' ? ErrorType.UNSUPPORTED_FORMAT :
                       ErrorType.INVALID_URL
      
      throw new YouTubeDownloadError({
        type: errorType,
        message: urlValidation.error || 'Invalid YouTube URL format',
        statusCode: 400,
        retryable: false,
        fallbackAvailable: false,
        technicalDetails: `URL type: ${urlValidation.urlType}, Platform: ${urlValidation.platform}`
      })
    }
    
    const videoId = urlValidation.videoId!
    
    // Log warnings if any
    if (urlValidation.warnings && urlValidation.warnings.length > 0) {
      console.warn('URL validation warnings:', urlValidation.warnings)
    }
    
    const quality = data.quality || 'good'
    const cacheKey = `${await getCacheKey(data.url)}_${quality}`
    
    // Check resource availability
    const resourceCheck = checkResourceAvailability(undefined, cacheKey)
    if (!resourceCheck.allowed) {
      throw new YouTubeDownloadError({
        type: ErrorType.MEMORY_LIMIT,
        message: resourceCheck.reason || 'Resource limit exceeded',
        statusCode: 503,
        retryable: true,
        fallbackAvailable: true,
        userMessage: resourceCheck.suggestedAction || 'Server is busy, please try again later'
      })
    }
    
    // Create progress tracking session
    const session = progressManager.createSession(data.url, quality)
    
    // Register download with resource manager
    if (!registerDownload(session.id)) {
      throw new YouTubeDownloadError({
        type: ErrorType.MEMORY_LIMIT,
        message: 'Unable to register download - resource limit exceeded',
        statusCode: 503,
        retryable: true,
        fallbackAvailable: true
      })
    }
    
    // Check cache first
    if (hasCachedDownload(cacheKey)) {
      const cachedResult = getCachedDownload(cacheKey)
      if (cachedResult) {
        progressManager.updateProgress(session.id, {
          status: 'completed',
          progress: 100,
          stage: 'Retrieved from cache'
        })
        
        return NextResponse.json({
          ...cachedResult,
          cacheHit: true,
          sessionId: session.id,
          progressUrl: `/api/youtube-download/progress?session=${session.id}`
        })
      }
    }
    
    // Check circuit breaker before attempting
    if (!errorHandler.canAttemptOperation(ErrorType.RATE_LIMIT, videoId)) {
      throw new YouTubeDownloadError({
        type: ErrorType.RATE_LIMIT,
        message: 'Circuit breaker active - too many recent failures',
        statusCode: 503,
        retryable: true,
        fallbackAvailable: true,
        userMessage: 'Service temporarily unavailable due to high error rate'
      })
    }

    // Attempt download with enhanced timeout and error handling
    const result = await errorHandler.retry(async () => {
      return await createTimeoutPromise(
        attemptDownload(data.url, videoId, quality, cacheKey, session.id),
        25000, // 25 second timeout (5 seconds before Vercel limit)
        'Download operation timed out'
      )
    }, 3, 1000, { // Max 3 retries with 1s base delay
      backoffMultiplier: 2,
      maxDelay: 30000, // 30 seconds max
      jitterRange: 0.2, // 20% jitter
      retryCondition: (error, attempt) => {
        // Custom retry logic for YouTube-specific errors
        if (error instanceof YouTubeDownloadError) {
          const errorType = error.details.type
          
          // Don't retry permanent failures
          if ([ErrorType.CONTENT_UNAVAILABLE, ErrorType.COPYRIGHT_RESTRICTED, 
               ErrorType.PRIVATE_VIDEO, ErrorType.AGE_RESTRICTED, 
               ErrorType.LIVE_STREAM].includes(errorType)) {
            return false
          }
          
          // Limit retries for rate limits
          if (errorType === ErrorType.RATE_LIMIT && attempt >= 2) {
            return false
          }
          
          return error.details.retryable
        }
        
        return attempt < 3 && isRetryableError(error)
      }
    })

    // Record success for circuit breaker
    errorHandler.recordSuccess(ErrorType.RATE_LIMIT, videoId)
    
    // Cache successful result
    setCachedDownload(cacheKey, result, 3600000) // Cache for 1 hour
    
    return NextResponse.json(result)
    
  } catch (error) {
    console.error('YouTube download error:', error)
    
    // Handle error with fallback strategies
    const handlingResult = await errorHandler.handleError(error as Error, {
      url: (request as any).url,
      quality: (request as any).quality
    })
    
    if (handlingResult.handled && handlingResult.fallbackResult) {
      // Try with fallback strategy
      try {
        const fallbackResult = await applyFallbackStrategy(
          handlingResult.fallbackResult,
          request
        )
        return NextResponse.json(fallbackResult)
      } catch (fallbackError) {
        console.error('Fallback strategy failed:', fallbackError)
      }
    }
    
    // Return structured error response
    if (error instanceof YouTubeDownloadError) {
      const errorResponse = errorHandler.createErrorResponse(error)
      return NextResponse.json(errorResponse, { status: error.details.statusCode })
    }
    
    // Handle unknown errors
    const unknownError = new YouTubeDownloadError({
      type: ErrorType.UNKNOWN_ERROR,
      message: error instanceof Error ? error.message : 'Unknown error occurred',
      statusCode: 500,
      retryable: true,
      fallbackAvailable: false
    })
    
    const errorResponse = errorHandler.createErrorResponse(unknownError)
    return NextResponse.json(errorResponse, { status: 500 })
  }
}

async function attemptDownload(
  url: string,
  videoId: string,
  quality: 'draft' | 'good' | 'excellent',
  cacheKey: string,
  sessionId: string
): Promise<DownloadResponse> {
  try {
    // Update progress: Starting extraction
    progressManager.updateProgress(sessionId, {
      status: 'downloading',
      progress: 10,
      stage: 'Extracting video information...'
    })
    
    // Primary: Use yt-dlp web API service
    const ytdlpResponse = await fetch('https://api.ytdlp.org/extract', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'User-Agent': 'AiKara/2.0 (https://aikara.app)'
      },
      body: JSON.stringify({
        url: url,
        format: getQualityParams(quality).audioFormat,
        extractAudio: true,
        noPlaylist: true,
        quiet: true
      })
    })
    
    if (!ytdlpResponse.ok) {
      if (ytdlpResponse.status === 429) {
        throw new YouTubeDownloadError({
          type: ErrorType.RATE_LIMIT,
          message: 'Rate limit exceeded',
          statusCode: 429,
          retryable: true,
          fallbackAvailable: true
        })
      }
      
      if (ytdlpResponse.status >= 400 && ytdlpResponse.status < 500) {
        throw new YouTubeDownloadError({
          type: ErrorType.CONTENT_UNAVAILABLE,
          message: 'Video not available or accessible',
          statusCode: ytdlpResponse.status,
          retryable: false,
          fallbackAvailable: true
        })
      }
      
      throw new Error(`API request failed with status ${ytdlpResponse.status}`)
    }
    
    const videoInfo = await ytdlpResponse.json()
    
    // Update progress: Video info extracted
    progressManager.updateProgress(sessionId, {
      progress: 30,
      stage: 'Processing video metadata...'
    })
    
    // Validate video info
    if (!videoInfo || videoInfo.error) {
      throw new YouTubeDownloadError({
        type: ErrorType.EXTRACTION_FAILED,
        message: videoInfo?.error || 'Failed to extract video information',
        retryable: false,
        fallbackAvailable: true
      })
    }
    
    // Check for restricted content
    if (videoInfo.age_limit && videoInfo.age_limit > 0) {
      throw new YouTubeDownloadError({
        type: ErrorType.AGE_RESTRICTED,
        message: 'Video is age-restricted',
        retryable: false,
        fallbackAvailable: false
      })
    }
    
    if (videoInfo.is_live) {
      throw new YouTubeDownloadError({
        type: ErrorType.LIVE_STREAM,
        message: 'Cannot process live streams',
        retryable: false,
        fallbackAvailable: false
      })
    }
    
    // Update progress: Finding audio format
    progressManager.updateProgress(sessionId, {
      progress: 60,
      stage: 'Finding best audio format...'
    })
    
    // Find suitable audio format
    const audioFormat = videoInfo.formats?.find((f: any) => 
      f.acodec && f.acodec !== 'none' && f.url
    )
    
    if (!audioFormat) {
      throw new YouTubeDownloadError({
        type: ErrorType.UNSUPPORTED_FORMAT,
        message: 'No suitable audio format found',
        retryable: false,
        fallbackAvailable: true
      })
    }
    
    // Check file size limits using resource manager
    const estimatedSize = audioFormat.filesize || audioFormat.filesize_approx
    let finalEstimatedSize = estimatedSize
    
    // If no size info from API, estimate based on duration and quality
    if (!estimatedSize && videoInfo.duration) {
      finalEstimatedSize = estimateVideoFileSize(videoInfo.duration, quality)
    }
    
    if (finalEstimatedSize) {
      const sizeCheck = checkResourceAvailability(finalEstimatedSize, sessionId)
      if (!sizeCheck.allowed) {
        throw new YouTubeDownloadError({
          type: ErrorType.FILE_TOO_LARGE,
          message: sizeCheck.reason || 'File size exceeds limits',
          retryable: false,
          fallbackAvailable: true,
          userMessage: sizeCheck.suggestedAction || 'File is too large for processing'
        })
      }
      
      // Update resource manager with actual size estimate
      unregisterDownload(sessionId) // Remove initial registration
      if (!registerDownload(sessionId, finalEstimatedSize)) {
        throw new YouTubeDownloadError({
          type: ErrorType.MEMORY_LIMIT,
          message: 'Cannot allocate resources for download',
          retryable: true,
          fallbackAvailable: true
        })
      }
    }
    
    // Update progress: Preparing download
    progressManager.updateProgress(sessionId, {
      progress: 80,
      stage: 'Preparing download stream...'
    })
    
    // Return successful result
    const response: DownloadResponse = {
      success: true,
      audioUrl: `/api/youtube-download/stream?url=${encodeURIComponent(audioFormat.url)}&key=${cacheKey}&session=${sessionId}`,
      sessionId,
      progressUrl: `/api/youtube-download/progress?session=${sessionId}`,
      metadata: {
        title: videoInfo.title || 'Unknown Title',
        duration: videoInfo.duration || 0,
        thumbnail: videoInfo.thumbnail || `https://img.youtube.com/vi/${videoId}/maxresdefault.jpg`,
        artist: videoInfo.artist || videoInfo.uploader || 'Unknown Artist',
        album: videoInfo.album || '',
        sampleRate: getQualityParams(quality).sampleRate,
        bitDepth: getQualityParams(quality).bitDepth,
        format: audioFormat.ext || 'webm'
      },
      cacheHit: false
    }
    
    // Update progress: Download ready
    progressManager.updateProgress(sessionId, {
      progress: 100,
      stage: 'Download ready',
      status: 'completed'
    })
    
    return response
    
  } catch (error) {
    // Clean up resources on error
    unregisterDownload(sessionId)
    
    if (error instanceof YouTubeDownloadError) {
      throw error
    }
    
    // Classify and re-throw as YouTube download error
    throw errorHandler.classifyError(error as Error, { videoId, quality })
  }
}

async function applyFallbackStrategy(
  fallbackResult: any,
  request: NextRequest
): Promise<DownloadResponse> {
  const data = await request.json() as DownloadRequest
  const videoId = extractVideoId(data.url)!
  
  switch (fallbackResult.strategy) {
    case 'reduce_quality':
      // Retry with draft quality
      return attemptDownload(data.url, videoId, 'draft', await getCacheKey(data.url) + '_draft', 'fallback-' + videoId)
      
    case 'alternative_extractor':
      // Use YouTube embed API fallback
      return {
        success: true,
        audioUrl: `/api/youtube-download/stream?v=${videoId}&q=${data.quality || 'good'}`,
        videoUrl: `https://www.youtube.com/watch?v=${videoId}`,
        metadata: {
          title: 'YouTube Video',
          duration: 0,
          thumbnail: `https://img.youtube.com/vi/${videoId}/maxresdefault.jpg`,
          sampleRate: getQualityParams(data.quality || 'good').sampleRate,
          bitDepth: getQualityParams(data.quality || 'good').bitDepth,
          format: 'webm'
        },
        cacheHit: false
      }
      
    case 'bypass_cache':
      // Force fresh download without cache
      const freshCacheKey = `${await getCacheKey(data.url)}_${Date.now()}`
      return attemptDownload(data.url, videoId, data.quality || 'good', freshCacheKey, 'fresh-' + videoId)
      
    default:
      throw new Error('Unknown fallback strategy')
  }
}

// Handle streaming endpoint
export async function GET(request: NextRequest) {
  const { searchParams } = new URL(request.url)
  const audioUrl = searchParams.get('url')
  const videoId = searchParams.get('v')
  const sessionId = searchParams.get('session')
  const quality = searchParams.get('q') as 'draft' | 'good' | 'excellent' || 'good'
  
  try {
    if (audioUrl && sessionId) {
      // Stream from direct URL with progress tracking
      const stream = await progressManager.createStreamingDownload(
        sessionId,
        decodeURIComponent(audioUrl)
      )
      
      return new NextResponse(stream, {
        headers: {
          'Content-Type': 'audio/webm',
          'Cache-Control': 'public, max-age=3600',
          'Content-Disposition': 'inline; filename="audio.webm"',
          'Access-Control-Allow-Origin': '*'
        }
      })
    } else if (audioUrl) {
      // Stream without progress tracking (fallback)
      const response = await fetch(decodeURIComponent(audioUrl), {
        headers: {
          'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
      })
      
      if (!response.ok) {
        throw new Error('Failed to fetch audio stream')
      }
      
      return new NextResponse(response.body, {
        headers: {
          'Content-Type': response.headers.get('Content-Type') || 'audio/webm',
          'Cache-Control': 'public, max-age=3600',
          'Content-Disposition': 'inline; filename="audio.webm"'
        }
      })
    } else if (videoId) {
      // Use YouTube embed audio extraction (limited quality)
      const embedUrl = `https://www.youtube.com/embed/${videoId}`
      
      return NextResponse.json({
        success: true,
        audioUrl: embedUrl,
        message: 'Please use the enhanced processing endpoint for full quality'
      })
    }
    
    return NextResponse.json(
      { success: false, error: 'No valid stream parameters' },
      { status: 400 }
    )
    
  } catch (error) {
    console.error('Streaming error:', error)
    
    // Update progress if session exists
    if (sessionId) {
      progressManager.updateProgress(sessionId, {
        status: 'error',
        error: error instanceof Error ? error.message : 'Streaming failed',
        stage: 'Stream error occurred'
      })
    }
    
    return NextResponse.json(
      { success: false, error: 'Streaming failed' },
      { status: 500 }
    )
  }
}