import { NextRequest, NextResponse } from 'next/server'
import { vietnameseLyricsAPI, type LyricsSearchOptions } from '@/lib/vietnamese-lyrics-api'

export const runtime = 'edge'

export async function POST(request: NextRequest) {
  try {
    const body = await request.json()
    const { videoId, title, artist, dialect, includeTones, includePhonemics, qualityThreshold } = body

    // Validate required fields
    if (!videoId) {
      return NextResponse.json(
        { success: false, error: 'Video ID is required' },
        { status: 400 }
      )
    }

    const options: LyricsSearchOptions = {
      videoId,
      title,
      artist,
      dialect: dialect || 'north',
      includeTones: includeTones !== false,
      includePhonemics: includePhonemics === true,
      qualityThreshold: qualityThreshold || 0.7
    }

    // Search for Vietnamese lyrics
    const result = await vietnameseLyricsAPI.searchLyrics(options)

    if (!result.success) {
      return NextResponse.json(
        { success: false, error: result.error },
        { status: 404 }
      )
    }

    // Validate lyrics quality
    const qualityCheck = vietnameseLyricsAPI.validateLyricsQuality(result.lyrics!)
    
    return NextResponse.json({
      success: true,
      lyrics: result.lyrics,
      processingStats: result.processingStats,
      qualityCheck,
      warnings: result.warnings
    })

  } catch (error) {
    console.error('[Vietnamese Lyrics API] Error:', error)
    
    return NextResponse.json(
      { 
        success: false, 
        error: error instanceof Error ? error.message : 'Internal server error' 
      },
      { status: 500 }
    )
  }
}

export async function GET(request: NextRequest) {
  const searchParams = request.nextUrl.searchParams
  const videoId = searchParams.get('videoId')

  if (!videoId) {
    return NextResponse.json(
      { success: false, error: 'Video ID is required' },
      { status: 400 }
    )
  }

  try {
    const result = await vietnameseLyricsAPI.searchLyrics({ videoId })
    
    return NextResponse.json({
      success: true,
      lyrics: result.lyrics,
      processingStats: result.processingStats
    })

  } catch (error) {
    console.error('[Vietnamese Lyrics API] Error:', error)
    
    return NextResponse.json(
      { 
        success: false, 
        error: error instanceof Error ? error.message : 'Internal server error' 
      },
      { status: 500 }
    )
  }
}