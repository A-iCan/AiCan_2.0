// Vietnamese lyrics API integration for AiKara karaoke system
// Provides tone-aware lyrics processing and synchronization

export interface VietnameseLyrics {
  id: string
  videoId: string
  title: string
  artist: string
  lyrics: LyricLine[]
  metadata: {
    language: 'vi' | 'vi-VN'
    dialect: 'north' | 'south' | 'central'
    toneMarking: 'full' | 'simplified' | 'none'
    syllableCount: number
    wordCount: number
    processingTime: number
  }
}

export interface LyricLine {
  startTime: number // milliseconds
  endTime: number
  text: string
  syllables: Syllable[]
  confidence: number // 0-1
}

export interface Syllable {
  text: string
  startTime: number
  endTime: number
  tone: 1 | 2 | 3 | 4 | 5 | 6 // Vietnamese tones
  phonetic: string
  confidence: number
}

export interface LyricsSearchOptions {
  videoId: string
  title?: string
  artist?: string
  dialect?: 'north' | 'south' | 'central'
  includeTones?: boolean
  includePhonemics?: boolean
  qualityThreshold?: number
}

export interface LyricsProcessingResult {
  success: boolean
  lyrics?: VietnameseLyrics
  error?: string
  warnings?: string[]
  processingStats?: {
    syllablesDetected: number
    tonesMarked: number
    confidence: number
    processingTime: number
  }
}

// Vietnamese tone diacritic mapping
const VIETNAMESE_TONES: { [key: string]: string } = {
  'a': 'àáảãạ',
  'e': 'èéẻẽẹ',
  'i': 'ìíỉĩị',
  'o': 'òóỏõọ',
  'u': 'ùúủũụ',
  'y': 'ỳýỷỹỵ',
  'ă': 'ằắẳẵặ',
  'â': 'ầấẩẫậ',
  'ê': 'ềếểễệ',
  'ô': 'ồốổỗộ',
  'ơ': 'ờớởỡợ',
  'ư': 'ừứửữự'
}

// Detect Vietnamese tone from character
function detectTone(char: string): number {
  for (const [base, toned] of Object.entries(VIETNAMESE_TONES)) {
    for (let i = 0; i < toned.length; i++) {
      if (toned[i] === char) {
        return i + 1 // Tones 1-5 (tone 6 is unmarked)
      }
    }
  }
  return 6 // No tone marking (ngang)
}

// Normalize Vietnamese text for processing
function normalizeVietnameseText(text: string): string {
  // Remove extra whitespace and normalize
  return text.trim()
    .replace(/\s+/g, ' ')
    .replace(/[""'']/g, '"')
    .replace(/[–—]/g, '-')
}

// Split Vietnamese text into syllables
function splitIntoSyllables(text: string): string[] {
  // Vietnamese syllable patterns (simplified)
  const syllablePattern = /[aăâeêioyuưbcdđfghjklmnpqrstvwxz]+/gi
  return text.match(syllablePattern) || []
}

// Generate phonetic representation
function generatePhonetic(syllable: string): string {
  // Simplified phonetic mapping for Vietnamese
  const phoneticMap: { [key: string]: string } = {
    'ch': 'tʃ',
    'gh': 'ɣ',
    'kh': 'x',
    'ng': 'ŋ',
    'nh': 'ɲ',
    'ph': 'f',
    'th': 'tʰ',
    'tr': 'ʈ'
  }

  let phonetic = syllable.toLowerCase()
  for (const [viet, ipa] of Object.entries(phoneticMap)) {
    phonetic = phonetic.replace(new RegExp(viet, 'g'), ipa)
  }
  
  return phonetic
}

export class VietnameseLyricsAPI {
  private apiEndpoint: string
  private fallbackLyrics: VietnameseLyrics[]

  constructor(apiEndpoint?: string) {
    this.apiEndpoint = apiEndpoint || '/api/vietnamese-lyrics'
    this.fallbackLyrics = this.createFallbackLyrics()
  }

  // Search for Vietnamese lyrics
  async searchLyrics(options: LyricsSearchOptions): Promise<LyricsProcessingResult> {
    try {
      // For development, use fallback lyrics
      if (process.env.NODE_ENV === 'development' || !this.apiEndpoint.startsWith('http')) {
        return this.getFallbackLyrics(options.videoId)
      }

      const response = await fetch(`${this.apiEndpoint}/search`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(options)
      })

      if (!response.ok) {
        throw new Error(`API request failed: ${response.status}`)
      }

      const result = await response.json()
      return this.processLyricsResponse(result)

    } catch (error) {
      console.warn('Vietnamese lyrics API unavailable, using fallback:', error)
      return this.getFallbackLyrics(options.videoId)
    }
  }

  // Process lyrics text into structured format
  async processLyricsText(
    text: string, 
    videoId: string, 
    options: Partial<LyricsSearchOptions> = {}
  ): Promise<LyricsProcessingResult> {
    const startTime = Date.now()
    
    try {
      const normalizedText = normalizeVietnameseText(text)
      const lines = normalizedText.split('\n').filter(line => line.trim())
      
      const lyricsLines: LyricLine[] = []
      let currentTime = 0
      const averageLineDuration = 3000 // 3 seconds per line (fallback)

      for (let i = 0; i < lines.length; i++) {
        const lineText = lines[i].trim()
        if (!lineText) continue

        const syllables = this.processSyllables(lineText, currentTime, averageLineDuration)
        
        lyricsLines.push({
          startTime: currentTime,
          endTime: currentTime + averageLineDuration,
          text: lineText,
          syllables,
          confidence: 0.85
        })

        currentTime += averageLineDuration + 500 // 500ms gap between lines
      }

      const lyrics: VietnameseLyrics = {
        id: `lyrics_${videoId}_${Date.now()}`,
        videoId,
        title: options.title || 'Vietnamese Song',
        artist: options.artist || 'Unknown Artist',
        lyrics: lyricsLines,
        metadata: {
          language: 'vi-VN',
          dialect: options.dialect || 'north',
          toneMarking: options.includeTones !== false ? 'full' : 'none',
          syllableCount: lyricsLines.reduce((sum, line) => sum + line.syllables.length, 0),
          wordCount: lyricsLines.length,
          processingTime: Date.now() - startTime
        }
      }

      return {
        success: true,
        lyrics,
        processingStats: {
          syllablesDetected: lyrics.metadata.syllableCount,
          tonesMarked: lyrics.lyrics.reduce((sum, line) => 
            sum + line.syllables.filter(s => s.tone !== 6).length, 0
          ),
          confidence: 0.85,
          processingTime: lyrics.metadata.processingTime
        }
      }

    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Processing failed'
      }
    }
  }

  // Process syllables with tone detection
  private processSyllables(text: string, startTime: number, duration: number): Syllable[] {
    const syllableTexts = splitIntoSyllables(text)
    const syllableDuration = duration / Math.max(syllableTexts.length, 1)
    
    return syllableTexts.map((syllableText, index) => {
      const syllableStartTime = startTime + (index * syllableDuration)
      const tone = this.detectDominantTone(syllableText)
      
      return {
        text: syllableText,
        startTime: syllableStartTime,
        endTime: syllableStartTime + syllableDuration,
        tone,
        phonetic: generatePhonetic(syllableText),
        confidence: 0.8
      }
    })
  }

  // Detect dominant tone in syllable
  private detectDominantTone(syllable: string): 1 | 2 | 3 | 4 | 5 | 6 {
    const tones = Array.from(syllable).map(char => detectTone(char)).filter(tone => tone !== 6)
    if (tones.length === 0) return 6
    
    // Return most common tone, or first detected tone
    const toneCount = tones.reduce((acc, tone) => {
      acc[tone] = (acc[tone] || 0) + 1
      return acc
    }, {} as Record<number, number>)
    
    const dominantTone = Object.entries(toneCount)
      .sort(([,a], [,b]) => b - a)[0][0]
    
    return parseInt(dominantTone) as 1 | 2 | 3 | 4 | 5 | 6
  }

  // Process API response
  private processLyricsResponse(response: any): LyricsProcessingResult {
    if (!response.success) {
      return {
        success: false,
        error: response.error || 'API processing failed'
      }
    }

    return {
      success: true,
      lyrics: response.lyrics,
      processingStats: response.stats
    }
  }

  // Get fallback lyrics for demo
  private getFallbackLyrics(videoId: string): LyricsProcessingResult {
    const fallback = this.fallbackLyrics.find(l => l.videoId === videoId) || this.fallbackLyrics[0]
    
    return {
      success: true,
      lyrics: {
        ...fallback,
        id: `fallback_${videoId}_${Date.now()}`
      },
      processingStats: {
        syllablesDetected: fallback.metadata.syllableCount,
        tonesMarked: fallback.lyrics.reduce((sum, line) => 
          sum + line.syllables.filter(s => s.tone !== 6).length, 0
        ),
        confidence: 0.9,
        processingTime: 50
      }
    }
  }

  // Create demo fallback lyrics
  private createFallbackLyrics(): VietnameseLyrics[] {
    return [
      {
        id: 'demo_vietnamese_1',
        videoId: 'demo',
        title: 'Lý Cây Bông',
        artist: 'Ca sĩ truyền thống',
        lyrics: [
          {
            startTime: 0,
            endTime: 4000,
            text: 'Lý cây bông lý cây bông',
            syllables: [
              { text: 'Lý', startTime: 0, endTime: 800, tone: 2, phonetic: 'li', confidence: 0.9 },
              { text: 'cây', startTime: 800, endTime: 1600, tone: 6, phonetic: 'kəj', confidence: 0.9 },
              { text: 'bông', startTime: 1600, endTime: 2400, tone: 6, phonetic: 'boŋm', confidence: 0.9 },
              { text: 'lý', startTime: 2400, endTime: 3200, tone: 2, phonetic: 'li', confidence: 0.9 },
              { text: 'cây', startTime: 3200, endTime: 4000, tone: 6, phonetic: 'kəj', confidence: 0.9 }
            ],
            confidence: 0.9
          },
          {
            startTime: 4500,
            endTime: 8500,
            text: 'Bông bông bông lá bông bông',
            syllables: [
              { text: 'Bông', startTime: 4500, endTime: 5300, tone: 6, phonetic: 'boŋm', confidence: 0.9 },
              { text: 'bông', startTime: 5300, endTime: 6100, tone: 6, phonetic: 'boŋm', confidence: 0.9 },
              { text: 'bông', startTime: 6100, endTime: 6900, tone: 6, phonetic: 'boŋm', confidence: 0.9 },
              { text: 'lá', startTime: 6900, endTime: 7700, tone: 2, phonetic: 'la', confidence: 0.9 },
              { text: 'bông', startTime: 7700, endTime: 8500, tone: 6, phonetic: 'boŋm', confidence: 0.9 }
            ],
            confidence: 0.9
          },
          {
            startTime: 9000,
            endTime: 13000,
            text: 'Đưa tay hái lá bông xanh',
            syllables: [
              { text: 'Đưa', startTime: 9000, endTime: 9800, tone: 6, phonetic: 'dɯa', confidence: 0.9 },
              { text: 'tay', startTime: 9800, endTime: 10600, tone: 6, phonetic: 'taj', confidence: 0.9 },
              { text: 'hái', startTime: 10600, endTime: 11400, tone: 2, phonetic: 'haj', confidence: 0.9 },
              { text: 'lá', startTime: 11400, endTime: 12200, tone: 2, phonetic: 'la', confidence: 0.9 },
              { text: 'bông', startTime: 12200, endTime: 13000, tone: 6, phonetic: 'boŋm', confidence: 0.9 }
            ],
            confidence: 0.9
          }
        ],
        metadata: {
          language: 'vi-VN',
          dialect: 'north',
          toneMarking: 'full',
          syllableCount: 15,
          wordCount: 3,
          processingTime: 120
        }
      }
    ]
  }

  // Get available dialects
  getAvailableDialects(): Array<{ code: string, name: string, description: string }> {
    return [
      { code: 'north', name: 'Bắc', description: 'Northern Vietnamese (Hanoi)' },
      { code: 'central', name: 'Trung', description: 'Central Vietnamese (Huế)' },
      { code: 'south', name: 'Nam', description: 'Southern Vietnamese (Saigon)' }
    ]
  }

  // Validate lyrics quality
  validateLyricsQuality(lyrics: VietnameseLyrics): { isValid: boolean, issues: string[] } {
    const issues: string[] = []

    // Check minimum syllable count
    if (lyrics.metadata.syllableCount < 10) {
      issues.push('Insufficient syllable count for quality karaoke')
    }

    // Check timing consistency
    const hasTimingIssues = lyrics.lyrics.some(line => 
      line.startTime >= line.endTime || 
      line.syllables.some(s => s.startTime >= s.endTime)
    )
    if (hasTimingIssues) {
      issues.push('Timing inconsistencies detected')
    }

    // Check tone coverage
    const toneCount = lyrics.lyrics.reduce((sum, line) => 
      sum + line.syllables.filter(s => s.tone !== 6).length, 0
    )
    const tonePercentage = toneCount / lyrics.metadata.syllableCount
    if (tonePercentage < 0.3) {
      issues.push('Low tone marking coverage (Vietnamese requires tone awareness)')
    }

    return {
      isValid: issues.length === 0,
      issues
    }
  }
}

// Singleton instance
export const vietnameseLyricsAPI = new VietnameseLyricsAPI()

// Convenience functions
export async function getVietnameseLyrics(
  videoId: string, 
  options: Partial<LyricsSearchOptions> = {}
): Promise<LyricsProcessingResult> {
  return vietnameseLyricsAPI.searchLyrics({ videoId, ...options })
}

export async function processVietnameseLyrics(
  text: string, 
  videoId: string, 
  options: Partial<LyricsSearchOptions> = {}
): Promise<LyricsProcessingResult> {
  return vietnameseLyricsAPI.processLyricsText(text, videoId, options)
}

export function detectVietnameseContent(text: string): boolean {
  // Check for Vietnamese-specific characters
  const vietnameseChars = /[àáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵđĐ]/
  return vietnameseChars.test(text)
}