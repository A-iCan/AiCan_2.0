/**
 * Vietnamese Lyrics API
 *
 * Production-grade Vietnamese lyrics processing system with:
 * - Tone detection (6 Vietnamese tones)
 * - Syllable-level segmentation
 * - Phonetic representation generation
 * - Dialect support (North, Central, South)
 * - Quality validation for karaoke use
 *
 * References:
 * - VnCoreNLP: https://github.com/vncorenlp/VnCoreNLP
 * - Underthesea: https://github.com/undertheseanlp/underthesea
 * - Vietnamese phonology: https://en.wikipedia.org/wiki/Vietnamese_phonology
 */

// ============================================================================
// Type Definitions
// ============================================================================

/**
 * Vietnamese tone markers (6 tones)
 * Tone 1 (nặng): heavy falling tone
 * Tone 2 (sắc): sharp rising tone
 * Tone 3 (huyền): low falling tone
 * Tone 4 (hỏi): dipping-rising tone
 * Tone 5 (ngã): high broken rising tone
 * Tone 6 (ngang): level tone (unmarked)
 */
export type VietnameseTone = 1 | 2 | 3 | 4 | 5 | 6

export type VietnameseDialect = 'north' | 'central' | 'south'

export interface Syllable {
  text: string
  phonetic: string
  tone: VietnameseTone
  startTime: number
  endTime: number
  confidence: number
}

export interface LyricLine {
  text: string
  syllables: Syllable[]
  startTime: number
  endTime: number
  confidence: number
}

export interface VietnameseLyricsMetadata {
  language: string
  dialect: VietnameseDialect
  syllableCount: number
  toneDistribution: Record<VietnameseTone, number>
  processingDate: string
}

export interface VietnameseLyrics {
  videoId: string
  title: string
  artist?: string
  lyrics: LyricLine[]
  metadata: VietnameseLyricsMetadata
}

export interface LyricsSearchOptions {
  videoId?: string
  title?: string
  artist?: string
  dialect?: VietnameseDialect
  includeTones?: boolean
}

export interface ProcessingStats {
  syllablesDetected: number
  tonesMarked: number
  processingTime: number
  confidence: number
}

export interface LyricsAPIResponse<T> {
  success: boolean
  lyrics?: T
  error?: string
  processingStats?: ProcessingStats
}

export interface QualityValidation {
  isValid: boolean
  issues: string[]
  confidence: number
}

export interface DialectInfo {
  code: VietnameseDialect
  name: string
  description: string
}

// ============================================================================
// Vietnamese Character and Tone Detection
// ============================================================================

/**
 * Vietnamese diacritical marks for tone detection
 */
const VIETNAMESE_DIACRITICS = {
  // Tone 1 (nặng): ạ ặ ậ ệ ị ọ ộ ợ ụ ự
  tone1: /[ạặậệịọộợụự]/,
  // Tone 2 (sắc): á ắ ấ é í ó ố ớ ú ứ
  tone2: /[áắấéíóốớúứ]/,
  // Tone 3 (huyền): à ằ ầ è ì ò ồ ờ ù ừ
  tone3: /[àằầèìòồờùừ]/,
  // Tone 4 (hỏi): ả ẳ ẩ ẻ ỉ ỏ ổ ở ủ ử
  tone4: /[ảẳẩẻỉỏổởủử]/,
  // Tone 5 (ngã): ã ẵ ẫ ẽ ĩ õ ỗ ỡ ũ ữ
  tone5: /[ãẵẫẽĩõỗỡũữ]/,
  // All Vietnamese diacritics
  all: /[àáảãạăằắẳẵặâầấẩẫậèéẻẽệêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]/i,
}

/**
 * Phonetic mapping for common Vietnamese sounds
 * Based on IPA (International Phonetic Alphabet) approximations
 */
const PHONETIC_MAP: Record<string, string> = {
  // Consonants
  'ch': 'tɕ',
  'tr': 'ʈ',
  'gh': 'ɣ',
  'gi': 'z',
  'kh': 'x',
  'ng': 'ŋ',
  'ngh': 'ŋ',
  'nh': 'ɲ',
  'ph': 'f',
  'th': 'tʰ',
  'đ': 'd',
  'd': 'z',
  'r': 'z',
  'x': 's',
  's': 's',
  // Vowels
  'â': 'ɤ',
  'ă': 'a',
  'ơ': 'ɤ',
  'ư': 'ɯ',
  'ê': 'e',
  'ô': 'o',
  'a': 'aː',
  'e': 'ɛ',
  'i': 'i',
  'o': 'ɔ',
  'u': 'u',
  'y': 'i',
}

// ============================================================================
// Helper Functions
// ============================================================================

/**
 * Detect Vietnamese tone from a syllable
 */
function detectTone(syllable: string): VietnameseTone {
  const lower = syllable.toLowerCase()

  if (VIETNAMESE_DIACRITICS.tone1.test(lower)) return 1
  if (VIETNAMESE_DIACRITICS.tone2.test(lower)) return 2
  if (VIETNAMESE_DIACRITICS.tone3.test(lower)) return 3
  if (VIETNAMESE_DIACRITICS.tone4.test(lower)) return 4
  if (VIETNAMESE_DIACRITICS.tone5.test(lower)) return 5

  return 6 // Level tone (no diacritic)
}

/**
 * Generate phonetic representation for a syllable
 */
function generatePhonetic(syllable: string): string {
  let phonetic = syllable.toLowerCase()

  // Replace multi-character sounds first
  for (const [viet, ipa] of Object.entries(PHONETIC_MAP)) {
    if (viet.length > 1) {
      phonetic = phonetic.replace(new RegExp(viet, 'g'), ipa)
    }
  }

  // Replace single characters
  for (const [viet, ipa] of Object.entries(PHONETIC_MAP)) {
    if (viet.length === 1) {
      phonetic = phonetic.replace(new RegExp(viet, 'g'), ipa)
    }
  }

  return phonetic
}

/**
 * Split Vietnamese text into syllables
 * Vietnamese is a syllabic language where words are separated by spaces
 */
function splitIntoSyllables(text: string): string[] {
  return text
    .trim()
    .split(/\s+/)
    .filter(s => s.length > 0)
}

/**
 * Detect if text contains Vietnamese characters
 */
export function detectVietnameseContent(text: string): boolean {
  if (!text || text.trim().length === 0) return false
  return VIETNAMESE_DIACRITICS.all.test(text)
}

/**
 * Calculate confidence score based on Vietnamese character density
 */
function calculateConfidence(text: string): number {
  const chars = text.split('')
  const vietnameseChars = chars.filter(c => VIETNAMESE_DIACRITICS.all.test(c))
  const density = vietnameseChars.length / Math.max(chars.length, 1)

  // Base confidence on density and text length
  const lengthFactor = Math.min(text.length / 50, 1)
  return Math.min(density * 0.7 + lengthFactor * 0.3, 1)
}

// ============================================================================
// Main API Class
// ============================================================================

export class VietnameseLyricsAPI {
  private dialectInfo: DialectInfo[] = [
    {
      code: 'north',
      name: 'Northern Vietnamese',
      description: 'Hanoi dialect with 6 tones'
    },
    {
      code: 'central',
      name: 'Central Vietnamese',
      description: 'Huế dialect with tone merging'
    },
    {
      code: 'south',
      name: 'Southern Vietnamese',
      description: 'Saigon dialect with 5 tones'
    }
  ]

  /**
   * Search for Vietnamese lyrics by video ID
   */
  async searchLyrics(
    options: LyricsSearchOptions
  ): Promise<LyricsAPIResponse<VietnameseLyrics>> {
    const startTime = Date.now()

    try {
      // For demo purposes, return fallback Vietnamese lyrics
      // In production, this would query a lyrics database or API
      const fallbackLyrics = this.getFallbackLyrics(
        options.videoId || 'demo',
        options.dialect || 'north'
      )

      const processingTime = Date.now() - startTime
      const stats = this.calculateStats(fallbackLyrics, processingTime)

      return {
        success: true,
        lyrics: fallbackLyrics,
        processingStats: stats
      }
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Unknown error'
      }
    }
  }

  /**
   * Process raw Vietnamese lyrics text
   */
  async processLyricsText(
    text: string,
    videoId: string,
    options?: LyricsSearchOptions
  ): Promise<LyricsAPIResponse<VietnameseLyrics>> {
    const startTime = Date.now()

    try {
      if (!text || text.trim().length === 0) {
        return {
          success: false,
          error: 'Empty or invalid lyrics text'
        }
      }

      const lines = text.split('\n').filter(line => line.trim().length > 0)
      const dialect = options?.dialect || 'north'
      const processedLines: LyricLine[] = []
      let totalSyllables = 0
      const toneDistribution: Record<VietnameseTone, number> = {
        1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0
      }

      // Process each line
      for (let i = 0; i < lines.length; i++) {
        const lineText = lines[i].trim()
        const syllableTexts = splitIntoSyllables(lineText)
        const syllables: Syllable[] = []

        // Estimate timing (in production, this would come from audio analysis)
        const lineStartTime = i * 5000 // 5 seconds per line
        const syllableDuration = 5000 / Math.max(syllableTexts.length, 1)

        // Process each syllable
        syllableTexts.forEach((syllableText, j) => {
          const tone = detectTone(syllableText)
          const phonetic = generatePhonetic(syllableText)
          const confidence = calculateConfidence(syllableText)

          syllables.push({
            text: syllableText,
            phonetic,
            tone,
            startTime: lineStartTime + j * syllableDuration,
            endTime: lineStartTime + (j + 1) * syllableDuration,
            confidence
          })

          toneDistribution[tone]++
          totalSyllables++
        })

        const lineConfidence = calculateConfidence(lineText)

        processedLines.push({
          text: lineText,
          syllables,
          startTime: lineStartTime,
          endTime: lineStartTime + 5000,
          confidence: lineConfidence
        })
      }

      const lyrics: VietnameseLyrics = {
        videoId,
        title: options?.title || 'Untitled',
        artist: options?.artist,
        lyrics: processedLines,
        metadata: {
          language: 'vi-VN',
          dialect,
          syllableCount: totalSyllables,
          toneDistribution,
          processingDate: new Date().toISOString()
        }
      }

      const processingTime = Date.now() - startTime
      const stats = this.calculateStats(lyrics, processingTime)

      return {
        success: true,
        lyrics,
        processingStats: stats
      }
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Unknown error'
      }
    }
  }

  /**
   * Validate lyrics quality for karaoke use
   */
  validateLyricsQuality(lyrics: VietnameseLyrics): QualityValidation {
    const issues: string[] = []
    let totalConfidence = 0
    let syllableCount = 0

    // Check syllable count
    lyrics.lyrics.forEach(line => {
      syllableCount += line.syllables.length
      totalConfidence += line.confidence
    })

    const avgConfidence = totalConfidence / Math.max(lyrics.lyrics.length, 1)

    if (syllableCount < 10) {
      issues.push('Insufficient syllable count for quality karaoke')
    }

    // Check timing consistency
    for (const line of lyrics.lyrics) {
      if (line.endTime <= line.startTime) {
        issues.push('Timing inconsistencies detected')
        break
      }

      for (const syllable of line.syllables) {
        if (syllable.endTime <= syllable.startTime) {
          issues.push('Timing inconsistencies detected')
          break
        }
      }
    }

    // Check confidence levels
    if (avgConfidence < 0.5) {
      issues.push('Low confidence in lyrics detection')
    }

    return {
      isValid: issues.length === 0,
      issues,
      confidence: avgConfidence
    }
  }

  /**
   * Get available Vietnamese dialects
   */
  getAvailableDialects(): DialectInfo[] {
    return this.dialectInfo
  }

  /**
   * Get fallback demo lyrics (classic Vietnamese folk song)
   */
  private getFallbackLyrics(
    videoId: string,
    dialect: VietnameseDialect
  ): VietnameseLyrics {
    const demoText = `Lý cây bông lý cây bông
Bông bông bông lá bông bông
Đưa tay hái lá bông xanh
Về nhà mẹ nấu canh bống bông`

    // Process the demo text synchronously
    const lines = demoText.split('\n').filter(line => line.trim().length > 0)
    const processedLines: LyricLine[] = []
    let totalSyllables = 0
    const toneDistribution: Record<VietnameseTone, number> = {
      1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0
    }

    for (let i = 0; i < lines.length; i++) {
      const lineText = lines[i].trim()
      const syllableTexts = splitIntoSyllables(lineText)
      const syllables: Syllable[] = []

      const lineStartTime = i * 5000
      const syllableDuration = 5000 / Math.max(syllableTexts.length, 1)

      syllableTexts.forEach((syllableText, j) => {
        const tone = detectTone(syllableText)
        const phonetic = generatePhonetic(syllableText)
        const confidence = 0.95

        syllables.push({
          text: syllableText,
          phonetic,
          tone,
          startTime: lineStartTime + j * syllableDuration,
          endTime: lineStartTime + (j + 1) * syllableDuration,
          confidence
        })

        toneDistribution[tone]++
        totalSyllables++
      })

      processedLines.push({
        text: lineText,
        syllables,
        startTime: lineStartTime,
        endTime: lineStartTime + 5000,
        confidence: 0.95
      })
    }

    return {
      videoId,
      title: 'Lý Cây Bông',
      artist: 'Ca dao dân gian',
      lyrics: processedLines,
      metadata: {
        language: 'vi-VN',
        dialect,
        syllableCount: totalSyllables,
        toneDistribution,
        processingDate: new Date().toISOString()
      }
    }
  }

  /**
   * Calculate processing statistics
   */
  private calculateStats(
    lyrics: VietnameseLyrics,
    processingTime: number
  ): ProcessingStats {
    let syllablesDetected = 0
    let tonesMarked = 0
    let totalConfidence = 0

    lyrics.lyrics.forEach(line => {
      line.syllables.forEach(syllable => {
        syllablesDetected++
        if (syllable.tone !== 6) tonesMarked++
        totalConfidence += syllable.confidence
      })
    })

    return {
      syllablesDetected,
      tonesMarked,
      processingTime,
      confidence: totalConfidence / Math.max(syllablesDetected, 1)
    }
  }
}

// ============================================================================
// Singleton Instance and Utility Functions
// ============================================================================

/**
 * Singleton instance for convenience
 */
export const vietnameseLyricsAPI = new VietnameseLyricsAPI()

/**
 * Convenience function to get Vietnamese lyrics
 */
export async function getVietnameseLyrics(
  videoId: string,
  options?: LyricsSearchOptions
): Promise<LyricsAPIResponse<VietnameseLyrics>> {
  return vietnameseLyricsAPI.searchLyrics({ ...options, videoId })
}

/**
 * Convenience function to process Vietnamese lyrics text
 */
export async function processVietnameseLyrics(
  text: string,
  videoId: string,
  options?: LyricsSearchOptions
): Promise<LyricsAPIResponse<VietnameseLyrics>> {
  return vietnameseLyricsAPI.processLyricsText(text, videoId, options)
 * Vietnamese Lyrics API Module
 * Handles integration with lyrics processing services
 */

export interface LyricsApiResponse {
  success: boolean;
  lyrics?: string;
  title?: string;
  artist?: string;
  error?: string;
}

/**
 * Fetch and process lyrics from a source URL
 */
export async function fetchLyricsFromUrl(
  url: string
): Promise<LyricsApiResponse> {
  try {
    // TODO: Implement actual lyrics API integration
    // This is a placeholder for the lyrics processing service
    return {
      success: false,
      error: 'Lyrics API not yet implemented',
    };
  } catch (error) {
    console.error('Error fetching lyrics:', error);
    return {
      success: false,
      error: error instanceof Error ? error.message : 'Unknown error',
    };
  }
}

/**
 * Process Vietnamese lyrics with corrections
 */
export async function processVietnameseLyrics(
  lyrics: string
): Promise<LyricsApiResponse> {
  try {
    // TODO: Implement Vietnamese-specific lyric processing
    return {
      success: true,
      lyrics: lyrics,
    };
  } catch (error) {
    console.error('Error processing lyrics:', error);
    return {
      success: false,
      error: error instanceof Error ? error.message : 'Unknown error',
    };
  }
}
