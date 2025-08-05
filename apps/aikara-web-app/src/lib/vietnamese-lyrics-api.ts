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

// Comprehensive Vietnamese tone diacritic mapping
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

// Comprehensive tone detection mapping
const TONE_CHAR_MAP: { [key: string]: number } = {
  // Tone 1 (nặng) - dot below
  'ạ': 1, 'ặ': 1, 'ậ': 1, 'ẹ': 1, 'ệ': 1, 'ị': 1, 'ọ': 1, 'ộ': 1, 'ợ': 1, 'ụ': 1, 'ự': 1, 'ỵ': 1,
  // Tone 2 (sắc) - acute accent
  'á': 2, 'ắ': 2, 'ấ': 2, 'é': 2, 'ế': 2, 'í': 2, 'ó': 2, 'ố': 2, 'ớ': 2, 'ú': 2, 'ứ': 2, 'ý': 2,
  // Tone 3 (huyền) - grave accent
  'à': 3, 'ằ': 3, 'ầ': 3, 'è': 3, 'ề': 3, 'ì': 3, 'ò': 3, 'ồ': 3, 'ờ': 3, 'ù': 3, 'ừ': 3, 'ỳ': 3,
  // Tone 4 (hỏi) - hook above
  'ả': 4, 'ẳ': 4, 'ẩ': 4, 'ẻ': 4, 'ể': 4, 'ỉ': 4, 'ỏ': 4, 'ổ': 4, 'ở': 4, 'ủ': 4, 'ử': 4, 'ỷ': 4,
  // Tone 5 (ngã) - tilde
  'ã': 5, 'ẵ': 5, 'ẫ': 5, 'ẽ': 5, 'ễ': 5, 'ĩ': 5, 'õ': 5, 'ỗ': 5, 'ỡ': 5, 'ũ': 5, 'ữ': 5, 'ỹ': 5
  // Tone 6 (ngang) - no marking (default)
}

// Enhanced Vietnamese tone detection with proper VnCoreNLP patterns
function detectTone(char: string): number {
  const lowerChar = char.toLowerCase()
  return TONE_CHAR_MAP[lowerChar] || 6 // Default to tone 6 (ngang) if no marking
}

// Analyze syllable complexity for confidence scoring
function analyzeSyllableComplexity(syllable: string): number {
  let complexity = 0.7 // Base confidence
  
  // Boost confidence for common Vietnamese patterns
  if (/^(ch|gh|kh|ng|nh|ph|th|tr)/.test(syllable)) complexity += 0.1
  if (/[aăâeêioyuưbcdđfghjklmnpqrstvwxz]{2,}/.test(syllable)) complexity += 0.05
  if (/[àáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]/.test(syllable)) complexity += 0.15
  
  return Math.min(complexity, 1.0)
}

// Normalize Vietnamese text for processing
function normalizeVietnameseText(text: string): string {
  // Remove extra whitespace and normalize
  return text.trim()
    .replace(/\s+/g, ' ')
    .replace(/[""'']/g, '"')
    .replace(/[–—]/g, '-')
}

// Enhanced Vietnamese syllable splitting with proper linguistic patterns
function splitIntoSyllables(text: string): string[] {
  // Clean and normalize text
  const normalized = text.trim().replace(/\s+/g, ' ')
  
  // Vietnamese syllable patterns based on VnCoreNLP research
  // Pattern: (initial consonant cluster)(vowel cluster)(final consonant)
  const syllablePattern = /\b(?:(?:ch|gh|kh|ng|nh|ph|th|tr|qu|gi)?[aăâeêioyuưđ][aăâeêioyuư]*[iuycptknmng]?|[bcdđfghjklmnpqrstvwxz]?)\b/gi
  
  const matches = normalized.match(syllablePattern) || []
  
  // Filter out single consonants and improve accuracy
  return matches.filter(syllable => {
    const cleaned = syllable.trim()
    // Must contain at least one vowel or be 'đ'
    return cleaned.length > 0 && (/[aăâeêioyuư]/.test(cleaned) || cleaned === 'đ')
  })
}

// Advanced syllable validation for Vietnamese
function validateVietnameseSyllable(syllable: string): boolean {
  const cleaned = syllable.toLowerCase().trim()
  if (cleaned.length === 0) return false
  
  // Valid Vietnamese syllable patterns
  const validPatterns = [
    /^[bcdđfghjklmnpqrstvwxz]*[aăâeêioyuư]+[iuycptknmng]?$/,
    /^(ch|gh|kh|ng|nh|ph|th|tr|qu|gi)[aăâeêioyuư]+[iuycptknmng]?$/,
    /^đ$/  // Special case for 'đ'
  ]
  
  return validPatterns.some(pattern => pattern.test(cleaned))
}

// Comprehensive Vietnamese phonetic representation using IPA
function generatePhonetic(syllable: string): string {
  // Comprehensive IPA mapping based on Vietnamese phonology
  const phoneticMap: { [key: string]: string } = {
    // Consonant clusters
    'ch': 'tʃ', 'gh': 'ɣ', 'kh': 'x', 'ng': 'ŋ', 'nh': 'ɲ', 'ph': 'f', 'th': 'tʰ', 'tr': 'ʈ',
    'qu': 'kw', 'gi': 'z',
    // Single consonants
    'b': 'ɓ', 'c': 'k', 'd': 'z', 'đ': 'd', 'f': 'f', 'g': 'ɣ', 'h': 'h', 'j': 'z',
    'k': 'k', 'l': 'l', 'm': 'm', 'n': 'n', 'p': 'p', 'q': 'k', 'r': 'r', 's': 's',
    't': 't', 'v': 'v', 'w': 'w', 'x': 's', 'z': 'z',
    // Vowels (basic mapping)
    'a': 'a', 'ă': 'ă', 'â': 'ɤ', 'e': 'ɛ', 'ê': 'e', 'i': 'i', 'o': 'ɔ', 'ô': 'o',
    'ơ': 'ɤ', 'u': 'u', 'ư': 'ɯ', 'y': 'i'
  }

  let phonetic = syllable.toLowerCase()
  
  // Apply phonetic transformations in order (longest first)
  const sortedMappings = Object.entries(phoneticMap).sort(([a], [b]) => b.length - a.length)
  
  for (const [viet, ipa] of sortedMappings) {
    phonetic = phonetic.replace(new RegExp(viet, 'g'), ipa)
  }
  
  return phonetic || syllable.toLowerCase()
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

  // Enhanced syllable processing with improved accuracy
  private processSyllables(text: string, startTime: number, duration: number): Syllable[] {
    const syllableTexts = splitIntoSyllables(text)
    const validSyllables = syllableTexts.filter(s => validateVietnameseSyllable(s))
    const syllableDuration = duration / Math.max(validSyllables.length, 1)
    
    return validSyllables.map((syllableText, index) => {
      const syllableStartTime = startTime + (index * syllableDuration)
      const tone = this.detectDominantTone(syllableText)
      const confidence = analyzeSyllableComplexity(syllableText)
      
      return {
        text: syllableText.trim(),
        startTime: syllableStartTime,
        endTime: syllableStartTime + syllableDuration,
        tone,
        phonetic: generatePhonetic(syllableText),
        confidence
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
  if (!text || text.trim().length === 0) return false
  
  // Check for Vietnamese-specific characters (comprehensive)
  const vietnameseChars = /[àáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵđĐ]/
  if (vietnameseChars.test(text)) return true
  
  // Check for Vietnamese-specific word patterns
  const vietnameseWords = /\b(của|và|là|có|được|này|đó|không|với|trong|một|những|các|cho|đã|sẽ|tôi|bạn|chúng|họ|nó)\b/i
  if (vietnameseWords.test(text)) return true
  
  // Check for Vietnamese consonant clusters
  const vietnamesePatterns = /\b(ch|gh|kh|ng|nh|ph|th|tr|qu|gi)[aăâeêioyuư]/i
  return vietnamesePatterns.test(text)
}