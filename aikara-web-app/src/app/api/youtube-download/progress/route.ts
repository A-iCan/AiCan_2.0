import { NextRequest, NextResponse } from 'next/server'
import progressManager, { createProgressSSE } from '@/lib/download-progress'

export const runtime = 'edge'

// GET /api/youtube-download/progress?session=<sessionId>
// Returns Server-Sent Events stream for real-time progress updates
export async function GET(request: NextRequest) {
  const { searchParams } = new URL(request.url)
  const sessionId = searchParams.get('session')

  if (!sessionId) {
    return NextResponse.json(
      { error: 'Session ID is required' },
      { status: 400 }
    )
  }

  const session = progressManager.getSession(sessionId)
  if (!session) {
    return NextResponse.json(
      { error: 'Session not found' },
      { status: 404 }
    )
  }

  // Return SSE stream for real-time updates
  const stream = createProgressSSE(sessionId)

  return new NextResponse(stream, {
    headers: {
      'Content-Type': 'text/event-stream',
      'Cache-Control': 'no-cache',
      'Connection': 'keep-alive',
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Headers': 'Cache-Control'
    }
  })
}

// POST /api/youtube-download/progress
// Get current progress for a session (alternative to SSE)
export async function POST(request: NextRequest) {
  try {
    const { sessionId } = await request.json()

    if (!sessionId) {
      return NextResponse.json(
        { error: 'Session ID is required' },
        { status: 400 }
      )
    }

    const session = progressManager.getSession(sessionId)
    if (!session) {
      return NextResponse.json(
        { error: 'Session not found' },
        { status: 404 }
      )
    }

    const stats = progressManager.getSessionStats(sessionId)

    return NextResponse.json({
      success: true,
      progress: session.progress,
      stats,
      session: {
        id: session.id,
        url: session.url,
        quality: session.quality,
        startTime: session.startTime,
        lastActivity: session.lastActivity
      }
    })

  } catch (error) {
    console.error('Progress API error:', error)
    return NextResponse.json(
      { error: 'Failed to get progress' },
      { status: 500 }
    )
  }
}

// DELETE /api/youtube-download/progress
// Cancel a download session
export async function DELETE(request: NextRequest) {
  try {
    const { sessionId } = await request.json()

    if (!sessionId) {
      return NextResponse.json(
        { error: 'Session ID is required' },
        { status: 400 }
      )
    }

    const cancelled = progressManager.cancelSession(sessionId)

    if (!cancelled) {
      return NextResponse.json(
        { error: 'Session not found or already completed' },
        { status: 404 }
      )
    }

    return NextResponse.json({
      success: true,
      message: 'Download cancelled successfully'
    })

  } catch (error) {
    console.error('Cancel download error:', error)
    return NextResponse.json(
      { error: 'Failed to cancel download' },
      { status: 500 }
    )
  }
}
