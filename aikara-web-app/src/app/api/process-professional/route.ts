import { NextRequest, NextResponse } from 'next/server'
import { promises as fs } from 'fs'
import path from 'path'
import crypto from 'crypto'
import { spawn } from 'child_process'
import { promisify } from 'util'

const execAsync = promisify(spawn)

interface ProcessingResult {
  success: boolean
  audioUrl?: string
  videoUrl?: string
  lyrics?: any[]
  timingMarkers?: any[]
  qualityMetrics?: any
  error?: string
}

export async function POST(request: NextRequest) {
  const tempDir = path.join(process.cwd(), 'temp')
  const sessionId = crypto.randomBytes(16).toString('hex')
  const sessionDir = path.join(tempDir, sessionId)

  try {
    // Create temp directory
    await fs.mkdir(sessionDir, { recursive: true })

    const formData = await request.formData()
    const url = formData.get('url') as string
    const file = formData.get('file') as File

    if (!url && !file) {
      return NextResponse.json(
        { success: false, error: 'No URL or file provided' },
        { status: 400 }
      )
    }

    let inputPath: string

    if (file) {
      // Save uploaded file
      const buffer = Buffer.from(await file.arrayBuffer())
      inputPath = path.join(sessionDir, 'input_' + file.name)
      await fs.writeFile(inputPath, buffer)
    } else {
      // Download from URL using yt-dlp
      inputPath = await downloadFromUrl(url, sessionDir)
    }

    // Process with professional processor
    const processingResult = await processAudioProfessional(inputPath, sessionDir)

    if (!processingResult.success) {
      throw new Error(processingResult.error || 'Processing failed')
    }

    // Extract or fetch lyrics
    const lyrics = await extractLyrics(url || inputPath)

    // Synchronize lyrics with timing markers
    const synchronizedLyrics = await synchronizeLyrics(
      lyrics,
      processingResult.timingMarkers || [],
      processingResult.duration || 240
    )

    // Create response with CDN URLs (in production)
    const response: ProcessingResult = {
      success: true,
      audioUrl: `/api/audio/${sessionId}/karaoke.flac`,
      videoUrl: url ? `/api/video/${sessionId}/karaoke.mp4` : undefined,
      lyrics: synchronizedLyrics,
      timingMarkers: processingResult.timingMarkers,
      qualityMetrics: processingResult.qualityMetrics,
    }

    return NextResponse.json(response)

  } catch (error) {
    console.error('Processing error:', error)
    
    // Cleanup on error
    try {
      await fs.rm(sessionDir, { recursive: true, force: true })
    } catch {}
    
    return NextResponse.json(
      { success: false, error: error instanceof Error ? error.message : 'Processing failed' },
      { status: 500 }
    )
  }
}

async function downloadFromUrl(url: string, outputDir: string): Promise<string> {
  return new Promise((resolve, reject) => {
    const outputPath = path.join(outputDir, 'input.mp4')
    
    const ytdlp = spawn('yt-dlp', [
      '--extract-audio',
      '--audio-format', 'wav',
      '--audio-quality', '0',  // Best quality
      '-o', outputPath,
      url
    ])

    let errorOutput = ''

    ytdlp.stderr.on('data', (data) => {
      errorOutput += data.toString()
    })

    ytdlp.on('close', (code) => {
      if (code === 0) {
        resolve(outputPath.replace('.mp4', '.wav'))
      } else {
        reject(new Error(`yt-dlp failed: ${errorOutput}`))
      }
    })
  })
}

async function processAudioProfessional(
  inputPath: string,
  outputDir: string
): Promise<any> {
  return new Promise((resolve, reject) => {
    // Call Python processor
    const processor = spawn('python3', [
      path.join(process.cwd(), '../../aikara-professional-processor.py'),
      '--input', inputPath,
      '--output', outputDir,
      '--method', 'hybrid',
      '--quality', 'highest'
    ])

    let output = ''
    let errorOutput = ''

    processor.stdout.on('data', (data) => {
      output += data.toString()
    })

    processor.stderr.on('data', (data) => {
      errorOutput += data.toString()
    })

    processor.on('close', (code) => {
      if (code === 0) {
        try {
          const result = JSON.parse(output)
          resolve(result)
        } catch (e) {
          reject(new Error('Failed to parse processor output'))
        }
      } else {
        reject(new Error(`Processor failed: ${errorOutput}`))
      }
    })
  })
}

async function extractLyrics(source: string): Promise<string[]> {
  // In production, this would:
  // 1. Use YouTube API to get captions
  // 2. Use speech recognition for audio files
  // 3. Query lyrics databases
  
  // For now, return sample lyrics
  return [
    "Người theo hương hoa mây mù giăng lối",
    "Làn sương khói phôi phai đưa bước ai xa rồi",
    "Đơn côi mình ta vấn vương",
    "Hồi ức trong men say chiều mưa buồn",
    "Ngăn giọt lệ ngày chia xa",
    "",
    "Em của ngày hôm qua",
    "Còn yêu anh không hả",
    "Hay lòng em đổi thay",
    "Như lá xanh đổi màu",
    "Em của ngày hôm qua",
    "Còn nhớ anh không hả",
    "Hay lòng em đã quên",
    "Một người từng yêu em"
  ]
}

async function synchronizeLyrics(
  lyrics: string[],
  timingMarkers: any[],
  duration: number
): Promise<any[]> {
  // Professional synchronization logic
  const synchronizedLyrics = []
  let currentTime = 0
  
  // Group markers by type
  const onsets = timingMarkers.filter(m => m.marker_type === 'onset')
  const phonemes = timingMarkers.filter(m => m.marker_type === 'phoneme')
  const phrases = timingMarkers.filter(m => m.marker_type === 'phrase_end')
  
  for (let i = 0; i < lyrics.length; i++) {
    const line = lyrics[i]
    
    if (!line.trim()) {
      currentTime += 0.5
      continue
    }
    
    // Find matching onset
    const onset = onsets.find(o => o.time >= currentTime)
    const lineStart = onset ? onset.time : currentTime
    
    // Find next phrase boundary
    const nextPhrase = phrases.find(p => p.time > lineStart)
    const lineDuration = nextPhrase 
      ? nextPhrase.time - lineStart 
      : Math.min(4, (duration - lineStart) / (lyrics.length - i))
    
    // Split into words and create detailed timing
    const words = line.split(' ')
    const wordTimings = []
    
    for (let w = 0; w < words.length; w++) {
      const word = words[w]
      const wordStart = lineStart + (w * lineDuration / words.length)
      const wordDuration = lineDuration / words.length
      
      // Create syllable timings
      const syllables = splitIntoSyllables(word)
      const syllableTimings = syllables.map((syl, s) => ({
        text: syl,
        start: s * (wordDuration / syllables.length),
        duration: wordDuration / syllables.length
      }))
      
      wordTimings.push({
        text: word,
        start: wordStart - lineStart,
        duration: wordDuration,
        syllables: syllableTimings
      })
    }
    
    synchronizedLyrics.push({
      text: line,
      start: lineStart,
      duration: lineDuration,
      words: wordTimings,
      confidence: onset ? 0.9 : 0.7,
      highlight_modes: {
        line: true,
        word: true,
        syllable: true,
        karaoke: true
      }
    })
    
    currentTime = lineStart + lineDuration
  }
  
  return synchronizedLyrics
}

function splitIntoSyllables(word: string): string[] {
  // Basic syllable splitting for Vietnamese
  // In production, use a proper NLP library
  const vowels = 'aeiouáàảãạăắằẳẵặâấầẩẫậéèẻẽẹêếềểễệíìỉĩịóòỏõọôốồổỗộơớờởỡợúùủũụưứừửữựýỳỷỹỵ'
  const syllables: string[] = []
  let current = ''
  
  for (let i = 0; i < word.length; i++) {
    current += word[i]
    
    if (vowels.includes(word[i].toLowerCase()) && 
        i < word.length - 1 && 
        !vowels.includes(word[i + 1].toLowerCase())) {
      syllables.push(current)
      current = ''
    }
  }
  
  if (current) {
    if (syllables.length > 0) {
      syllables[syllables.length - 1] += current
    } else {
      syllables.push(current)
    }
  }
  
  return syllables.length > 0 ? syllables : [word]
}