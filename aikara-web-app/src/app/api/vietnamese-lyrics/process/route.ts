import { NextRequest, NextResponse } from 'next/server'
import { vietnameseLyricsAPI, detectVietnameseContent } from '@/lib/vietnamese-lyrics-api'

export const runtime = 'edge'

export async function POST(request: NextRequest) {
  try {
    const body = await request.json()
    const { text, videoId, title, artist, dialect, options } = body

    // Validate required fields
    if (!text || !videoId) {
      return NextResponse.json(
        { success: false, error: 'Text and video ID are required' },
        { status: 400 }
      )
    }

    // Check if text contains Vietnamese content
    const isVietnamese = detectVietnameseContent(text)
    if (!isVietnamese) {
      return NextResponse.json({
        success: false,
        error: 'Text does not appear to contain Vietnamese content',
        suggestions: [
          'Ensure text contains Vietnamese diacritics (àáảãạ, etc.)',
          'Check text encoding (UTF-8 required)',
          'Vietnamese text should contain tone marks for best results'
        ]
      }, { status: 400 })
    }

    // Process the Vietnamese lyrics text
    const processingOptions = {
      title,
      artist,
      dialect: dialect || 'north',
      includeTones: options?.includeTones !== false,
      includePhonemics: options?.includePhonemics === true,
      qualityThreshold: options?.qualityThreshold || 0.7,
      ...options
    }

    const result = await vietnameseLyricsAPI.processLyricsText(
      text,
      videoId,
      processingOptions
    )

    if (!result.success) {
      return NextResponse.json(
        { success: false, error: result.error },
        { status: 422 }
      )
    }

    // Validate processed lyrics quality
    const qualityCheck = vietnameseLyricsAPI.validateLyricsQuality(result.lyrics!)
    
    // Add processing recommendations
    const recommendations = []
    if (result.processingStats && result.processingStats.confidence < 0.7) {
      recommendations.push('Consider providing cleaner text input for better accuracy')
    }
    if (qualityCheck.issues.length > 0) {
      recommendations.push(...qualityCheck.issues.map(issue => `Quality issue: ${issue}`))
    }
    if (result.lyrics!.metadata.syllableCount < 20) {
      recommendations.push('Short lyrics may not provide optimal karaoke experience')
    }

    return NextResponse.json({
      success: true,
      lyrics: result.lyrics,
      processingStats: result.processingStats,
      qualityCheck,
      recommendations,
      metadata: {
        originalText: text,
        detectedLanguage: 'vi-VN',
        processingTime: result.processingStats?.processingTime || 0,
        confidence: result.processingStats?.confidence || 0
      }
    })

  } catch (error) {
    console.error('[Vietnamese Lyrics Processing] Error:', error)
    
    return NextResponse.json(
      { 
        success: false, 
        error: error instanceof Error ? error.message : 'Processing failed',
        troubleshooting: [
          'Ensure text is valid UTF-8 encoded Vietnamese',
          'Check for proper Vietnamese diacritics',
          'Verify text length is sufficient (minimum 10 syllables recommended)',
          'Contact support if issue persists'
        ]
      },
      { status: 500 }
    )
  }
}

// Handle text validation endpoint
export async function GET(request: NextRequest) {
  const searchParams = request.nextUrl.searchParams
  const text = searchParams.get('text')

  if (!text) {
    return NextResponse.json(
      { success: false, error: 'Text parameter is required' },
      { status: 400 }
    )
  }

  try {
    const isVietnamese = detectVietnameseContent(text)
    const textLength = text.length
    const estimatedSyllables = text.split(/\s+/).length * 1.5 // Rough estimate
    
    const analysis = {
      isVietnamese,
      textLength,
      estimatedSyllables,
      hasVietnameseDiacritics: /[àáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵđĐ]/.test(text),
      suitableForKaraoke: isVietnamese && textLength > 50 && estimatedSyllables > 10
    }

    const recommendations = []
    if (!analysis.isVietnamese) {
      recommendations.push('Add Vietnamese diacritics for proper tone recognition')
    }
    if (!analysis.hasVietnameseDiacritics) {
      recommendations.push('Text lacks Vietnamese tone marks - processing will be limited')
    }
    if (analysis.textLength < 50) {
      recommendations.push('Text is very short - consider adding more content')
    }
    if (analysis.estimatedSyllables < 10) {
      recommendations.push('Insufficient syllables for quality karaoke experience')
    }

    return NextResponse.json({
      success: true,
      analysis,
      recommendations
    })

  } catch (error) {
    console.error('[Vietnamese Text Validation] Error:', error)
    
    return NextResponse.json(
      { 
        success: false, 
        error: error instanceof Error ? error.message : 'Validation failed' 
      },
      { status: 500 }
    )
  }
}