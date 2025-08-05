import axios from 'axios'

interface CorrectionRequest {
  url: string
  timestamp?: number
  csrfToken?: string
}

interface CorrectionResponse {
  success: boolean
  song_title: string
  confidence: number
  corrected_lyrics?: string
  processing_time?: number
  error_message?: string
}

export class VietnameseLyricsCorrector {
  private apiUrl: string
  private csrfToken: string

  constructor(apiUrl: string = 'http://localhost:3002') {
    this.apiUrl = apiUrl
    this.csrfToken = this.generateCSRFToken()
  }

  private generateCSRFToken(): string {
    return Math.random().toString(36).substring(2, 15) + 
           Math.random().toString(36).substring(2, 15)
  }

  async correctLyrics(youtubeUrl: string): Promise<CorrectionResponse> {
    try {
      const response = await axios.post<CorrectionResponse>(
        `${this.apiUrl}/correct-lyrics`,
        {
          url: youtubeUrl,
          timestamp: Date.now()
        },
        {
          headers: {
            'Content-Type': 'application/json',
            'X-CSRF-Token': this.csrfToken,
            'X-Requested-With': 'XMLHttpRequest'
          },
          timeout: 10000
        }
      )

      return response.data
    } catch (error) {
      console.error('Vietnamese correction error:', error)
      
      // Return fallback response
      return {
        success: false,
        song_title: '',
        confidence: 0,
        error_message: error instanceof Error ? error.message : 'Correction failed'
      }
    }
  }

  async detectVietnamese(text: string): Promise<boolean> {
    const vietnameseChars = 'àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ'
    const vietnameseCount = text.split('').filter(char => 
      vietnameseChars.includes(char.toLowerCase())
    ).length
    
    const totalChars = text.replace(/[^a-zA-Zàáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]/g, '').length
    
    return totalChars > 0 && (vietnameseCount / totalChars) > 0.1
  }

  applyLocalCorrections(text: string): string {
    // Common Vietnamese character corrections
    const corrections: { [key: string]: string } = {
      'a`': 'à', 'a\'': 'á', 'a?': 'ả', 'a~': 'ã', 'a.': 'ạ',
      'ă`': 'ằ', 'ă\'': 'ắ', 'ă?': 'ẳ', 'ă~': 'ẵ', 'ă.': 'ặ',
      'â`': 'ầ', 'â\'': 'ấ', 'â?': 'ẩ', 'â~': 'ẫ', 'â.': 'ậ',
      'e`': 'è', 'e\'': 'é', 'e?': 'ẻ', 'e~': 'ẽ', 'e.': 'ẹ',
      'ê`': 'ề', 'ê\'': 'ế', 'ê?': 'ể', 'ê~': 'ễ', 'ê.': 'ệ',
      'i`': 'ì', 'i\'': 'í', 'i?': 'ỉ', 'i~': 'ĩ', 'i.': 'ị',
      'o`': 'ò', 'o\'': 'ó', 'o?': 'ỏ', 'o~': 'õ', 'o.': 'ọ',
      'ô`': 'ồ', 'ô\'': 'ố', 'ô?': 'ổ', 'ô~': 'ỗ', 'ô.': 'ộ',
      'ơ`': 'ờ', 'ơ\'': 'ớ', 'ơ?': 'ở', 'ơ~': 'ỡ', 'ơ.': 'ợ',
      'u`': 'ù', 'u\'': 'ú', 'u?': 'ủ', 'u~': 'ũ', 'u.': 'ụ',
      'ư`': 'ừ', 'ư\'': 'ứ', 'ư?': 'ử', 'ư~': 'ữ', 'ư.': 'ự',
      'y`': 'ỳ', 'y\'': 'ý', 'y?': 'ỷ', 'y~': 'ỹ', 'y.': 'ỵ',
      'dd': 'đ', 'DD': 'Đ'
    }

    let correctedText = text
    for (const [pattern, replacement] of Object.entries(corrections)) {
      correctedText = correctedText.replace(new RegExp(pattern, 'g'), replacement)
    }

    return correctedText
  }
}

// Singleton instance
export const vietnameseCorrector = new VietnameseLyricsCorrector()