// Progress tracking and streaming management for YouTube downloads

export interface DownloadProgress {
  id: string
  status: 'pending' | 'downloading' | 'processing' | 'completed' | 'error' | 'cancelled'
  progress: number // 0-100
  speed: number // bytes per second
  downloaded: number // bytes downloaded
  total: number // total bytes
  eta: number // estimated time remaining in seconds
  stage: string // current processing stage
  error?: string
  startTime: number
  endTime?: number
}

export interface StreamingSession {
  id: string
  url: string
  quality: 'draft' | 'good' | 'excellent'
  startTime: number
  lastActivity: number
  progress: DownloadProgress
  stream?: ReadableStream
  controller?: ReadableStreamDefaultController
}

export class DownloadProgressManager {
  private sessions = new Map<string, StreamingSession>()
  private progressCallbacks = new Map<string, ((progress: DownloadProgress) => void)[]>()
  private maxSessions = 10
  private cleanupInterval: NodeJS.Timeout | null = null

  constructor() {
    this.startCleanupTimer()
  }

  // Create a new download session
  createSession(url: string, quality: 'draft' | 'good' | 'excellent'): StreamingSession {
    const id = this.generateSessionId()
    const now = Date.now()

    // Clean old sessions if we're at the limit
    if (this.sessions.size >= this.maxSessions) {
      this.cleanupOldSessions()
    }

    const session: StreamingSession = {
      id,
      url,
      quality,
      startTime: now,
      lastActivity: now,
      progress: {
        id,
        status: 'pending',
        progress: 0,
        speed: 0,
        downloaded: 0,
        total: 0,
        eta: 0,
        stage: 'Initializing download...',
        startTime: now
      }
    }

    this.sessions.set(id, session)
    return session
  }

  // Get session by ID
  getSession(id: string): StreamingSession | null {
    return this.sessions.get(id) || null
  }

  // Update session progress
  updateProgress(id: string, update: Partial<DownloadProgress>): void {
    const session = this.sessions.get(id)
    if (!session) return

    session.progress = { ...session.progress, ...update }
    session.lastActivity = Date.now()

    // Notify all callbacks for this session
    const callbacks = this.progressCallbacks.get(id) || []
    callbacks.forEach(callback => {
      try {
        callback(session.progress)
      } catch (error) {
        console.error('Progress callback error:', error)
      }
    })
  }

  // Subscribe to progress updates
  subscribe(sessionId: string, callback: (progress: DownloadProgress) => void): () => void {
    if (!this.progressCallbacks.has(sessionId)) {
      this.progressCallbacks.set(sessionId, [])
    }

    const callbacks = this.progressCallbacks.get(sessionId)!
    callbacks.push(callback)

    // Return unsubscribe function
    return () => {
      const index = callbacks.indexOf(callback)
      if (index > -1) {
        callbacks.splice(index, 1)
      }
    }
  }

  // Create streaming download with progress tracking
  async createStreamingDownload(
    sessionId: string,
    sourceUrl: string,
    onProgress?: (progress: DownloadProgress) => void
  ): Promise<ReadableStream> {
    const session = this.getSession(sessionId)
    if (!session) {
      throw new Error('Session not found')
    }

    if (onProgress) {
      this.subscribe(sessionId, onProgress)
    }

    this.updateProgress(sessionId, {
      status: 'downloading',
      stage: 'Connecting to source...'
    })

    return new ReadableStream({
      start: async (controller) => {
        session.controller = controller
        
        try {
          const response = await fetch(sourceUrl, {
            headers: {
              'User-Agent': 'AiKara/2.0 (https://aikara.app)',
              'Range': 'bytes=0-' // Support partial content
            }
          })

          if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`)
          }

          const contentLength = response.headers.get('content-length')
          const total = contentLength ? parseInt(contentLength, 10) : 0

          this.updateProgress(sessionId, {
            total,
            stage: 'Downloading audio...'
          })

          if (!response.body) {
            throw new Error('No response body')
          }

          const reader = response.body.getReader()
          let downloaded = 0
          const startTime = Date.now()

          const pump = async (): Promise<void> => {
            try {
              const { done, value } = await reader.read()

              if (done) {
                this.updateProgress(sessionId, {
                  status: 'completed',
                  progress: 100,
                  stage: 'Download completed',
                  endTime: Date.now()
                })
                controller.close()
                return
              }

              downloaded += value.length
              const elapsed = (Date.now() - startTime) / 1000
              const speed = downloaded / elapsed
              const progress = total > 0 ? (downloaded / total) * 100 : 0
              const eta = total > 0 && speed > 0 ? (total - downloaded) / speed : 0

              this.updateProgress(sessionId, {
                downloaded,
                speed,
                progress: Math.round(progress),
                eta: Math.round(eta)
              })

              controller.enqueue(value)
              return pump()
            } catch (error) {
              this.updateProgress(sessionId, {
                status: 'error',
                error: error instanceof Error ? error.message : 'Download failed',
                stage: 'Error occurred'
              })
              controller.error(error)
              throw error
            }
          }

          await pump()

        } catch (error) {
          this.updateProgress(sessionId, {
            status: 'error',
            error: error instanceof Error ? error.message : 'Stream error',
            stage: 'Error occurred'
          })
          controller.error(error)
        }
      },

      cancel: () => {
        this.updateProgress(sessionId, {
          status: 'cancelled',
          stage: 'Download cancelled'
        })
        this.removeSession(sessionId)
      }
    })
  }

  // Cancel a download session
  cancelSession(id: string): boolean {
    const session = this.sessions.get(id)
    if (!session) return false

    if (session.controller) {
      try {
        session.controller.error(new Error('Download cancelled'))
      } catch (error) {
        // Controller might already be closed
      }
    }

    this.updateProgress(id, {
      status: 'cancelled',
      stage: 'Cancelled by user'
    })

    this.removeSession(id)
    return true
  }

  // Remove session and cleanup
  removeSession(id: string): void {
    this.sessions.delete(id)
    this.progressCallbacks.delete(id)
  }

  // Get all active sessions
  getActiveSessions(): StreamingSession[] {
    return Array.from(this.sessions.values())
  }

  // Get session statistics
  getSessionStats(id: string): {
    duration: number
    averageSpeed: number
    efficiency: number
  } | null {
    const session = this.sessions.get(id)
    if (!session) return null

    const duration = (session.progress.endTime || Date.now()) - session.progress.startTime
    const averageSpeed = session.progress.downloaded / (duration / 1000)
    const efficiency = session.progress.total > 0 ? 
      session.progress.downloaded / session.progress.total : 0

    return {
      duration,
      averageSpeed,
      efficiency
    }
  }

  // Generate unique session ID
  private generateSessionId(): string {
    return `dl_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
  }

  // Cleanup old sessions
  private cleanupOldSessions(): void {
    const now = Date.now()
    const maxAge = 30 * 60 * 1000 // 30 minutes

    Array.from(this.sessions.entries()).forEach(([id, session]) => {
      if (now - session.lastActivity > maxAge || 
          ['completed', 'error', 'cancelled'].includes(session.progress.status)) {
        this.removeSession(id)
      }
    })
  }

  // Start automatic cleanup
  private startCleanupTimer(): void {
    this.cleanupInterval = setInterval(() => {
      this.cleanupOldSessions()
    }, 5 * 60 * 1000) // Clean every 5 minutes
  }

  // Stop cleanup timer
  destroy(): void {
    if (this.cleanupInterval) {
      clearInterval(this.cleanupInterval)
      this.cleanupInterval = null
    }
    this.sessions.clear()
    this.progressCallbacks.clear()
  }
}

// Singleton instance for edge runtime
const progressManager = new DownloadProgressManager()

// Server-Sent Events (SSE) handler for real-time progress updates
export function createProgressSSE(sessionId: string): ReadableStream {
  return new ReadableStream({
    start(controller) {
      const encoder = new TextEncoder()
      
      // Send initial connection message
      const sendMessage = (data: any) => {
        const message = `data: ${JSON.stringify(data)}\n\n`
        controller.enqueue(encoder.encode(message))
      }

      sendMessage({ type: 'connected', sessionId })

      // Subscribe to progress updates
      const unsubscribe = progressManager.subscribe(sessionId, (progress) => {
        sendMessage({ type: 'progress', data: progress })
      })

      // Send current progress if session exists
      const session = progressManager.getSession(sessionId)
      if (session) {
        sendMessage({ type: 'progress', data: session.progress })
      }

      // Cleanup on close
      return () => {
        unsubscribe()
      }
    }
  })
}

// Utility functions for progress calculations
export function calculateProgress(downloaded: number, total: number): number {
  return total > 0 ? Math.round((downloaded / total) * 100) : 0
}

export function calculateSpeed(downloaded: number, elapsedMs: number): number {
  return elapsedMs > 0 ? (downloaded / elapsedMs) * 1000 : 0
}

export function calculateETA(downloaded: number, total: number, speed: number): number {
  if (speed <= 0 || total <= 0) return 0
  const remaining = total - downloaded
  return Math.round(remaining / speed)
}

export function formatSpeed(bytesPerSecond: number): string {
  if (bytesPerSecond === 0) return '0 B/s'
  
  const units = ['B/s', 'KB/s', 'MB/s', 'GB/s']
  const i = Math.floor(Math.log(bytesPerSecond) / Math.log(1024))
  
  return `${(bytesPerSecond / Math.pow(1024, i)).toFixed(1)} ${units[i]}`
}

export function formatETA(seconds: number): string {
  if (seconds === 0) return '0s'
  
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const remainingSeconds = Math.floor(seconds % 60)
  
  if (hours > 0) {
    return `${hours}h ${minutes}m ${remainingSeconds}s`
  } else if (minutes > 0) {
    return `${minutes}m ${remainingSeconds}s`
  } else {
    return `${remainingSeconds}s`
  }
}

export default progressManager