/**
 * TEXT EXTRACTION MODULE
 * Extracts captions/text from Gemini Storybook slides
 * Handles multiple language structures
 *
 * Usage: const text = await extractSlideText(slideElement);
 */

class TextExtractor {
  constructor() {
    this.patterns = {
      paragraph: 'p, span[lang], div[data-caption], [role="textbox"]',
      aria: '[aria-label*="caption"], [aria-label*="text"], [role="heading"]',
      data: '[data-text], [data-caption], [data-content]',
      semantic: 'article, section[data-slide], main'
    };

    this.languagePatterns = {
      es: { name: 'Spanish', regex: /^[áéíóúñ¿¡]|[áéíóúñ]/g },
      fr: { name: 'French', regex: /^[àâäèêëîïôùûüœæç]|[àâäèêëîïôùûüœæç]/g },
      de: { name: 'German', regex: /^[äöüß]|[äöüß]/g },
      pt: { name: 'Portuguese', regex: /^[ãõâêô]|[ãõâêô]/g },
      zh: { name: 'Mandarin', regex: /[\u4e00-\u9fff]/g },
      ja: { name: 'Japanese', regex: /[\u3040-\u309F\u30A0-\u30FF]/g },
      ko: { name: 'Korean', regex: /[\uAC00-\uD7AF]/g },
      ar: { name: 'Arabic', regex: /[\u0600-\u06FF]/g },
      ru: { name: 'Russian', regex: /[\u0400-\u04FF]/g },
      hi: { name: 'Hindi', regex: /[\u0900-\u0950]/g }
    };
  }

  /**
   * Extract text from a single slide element
   */
  async extractFromSlide(slideElement) {
    if (!slideElement) {
      return {
        text: '',
        language: 'unknown',
        confidence: 0,
        sources: [],
        error: 'No slide element provided'
      };
    }

    const sources = [];
    let text = '';
    let confidence = 0;

    // Strategy 1: Direct text content
    const directText = this.extractDirectText(slideElement);
    if (directText.text.length > 10) {
      sources.push({ method: 'direct_text', confidence: 0.95 });
      text = directText.text;
      confidence = Math.max(confidence, 0.95);
    }

    // Strategy 2: Aria labels
    if (!text) {
      const ariaText = this.extractAriaLabels(slideElement);
      if (ariaText.length > 10) {
        sources.push({ method: 'aria_labels', confidence: 0.85 });
        text = ariaText;
        confidence = Math.max(confidence, 0.85);
      }
    }

    // Strategy 3: Data attributes
    if (!text) {
      const dataText = this.extractDataAttributes(slideElement);
      if (dataText.length > 10) {
        sources.push({ method: 'data_attributes', confidence: 0.75 });
        text = dataText;
        confidence = Math.max(confidence, 0.75);
      }
    }

    // Strategy 4: Semantic HTML
    if (!text) {
      const semanticText = this.extractSemantic(slideElement);
      if (semanticText.length > 10) {
        sources.push({ method: 'semantic_html', confidence: 0.65 });
        text = semanticText;
        confidence = Math.max(confidence, 0.65);
      }
    }

    // Detect language
    const language = this.detectLanguage(text);

    // Clean and normalize
    const cleanText = this.normalizeText(text);

    return {
      text: cleanText,
      language: language,
      confidence: confidence,
      sources: sources,
      character_count: cleanText.length,
      word_count: cleanText.split(/\s+/).length,
      extracted_at: new Date().toISOString()
    };
  }

  /**
   * Strategy 1: Extract direct paragraph text
   */
  extractDirectText(element) {
    const paragraphs = Array.from(element.querySelectorAll(this.patterns.paragraph))
      .map(el => {
        const text = el.textContent?.trim();
        const isVisible = this.isElementVisible(el);
        return { text, isVisible, length: text?.length || 0 };
      })
      .filter(p => p.isVisible && p.length > 10)
      .sort((a, b) => b.length - a.length);

    return {
      text: paragraphs.map(p => p.text).join(' ').trim(),
      count: paragraphs.length
    };
  }

  /**
   * Strategy 2: Extract from aria-labels
   */
  extractAriaLabels(element) {
    const labels = Array.from(element.querySelectorAll(this.patterns.aria))
      .map(el => {
        const label = el.getAttribute('aria-label') || el.getAttribute('aria-describedby');
        const text = el.textContent?.trim();
        return label || text || '';
      })
      .filter(text => text && text.length > 10);

    return labels.join(' ').trim();
  }

  /**
   * Strategy 3: Extract from data attributes
   */
  extractDataAttributes(element) {
    const dataElements = Array.from(element.querySelectorAll(this.patterns.data));
    const texts = dataElements.map(el => {
      return el.getAttribute('data-text') ||
             el.getAttribute('data-caption') ||
             el.getAttribute('data-content') ||
             el.textContent?.trim() || '';
    }).filter(text => text && text.length > 10);

    return texts.join(' ').trim();
  }

  /**
   * Strategy 4: Extract from semantic HTML
   */
  extractSemantic(element) {
    const semanticText = Array.from(element.querySelectorAll(this.patterns.semantic))
      .map(el => el.textContent?.trim())
      .filter(text => text && text.length > 20)
      .join(' ');

    return semanticText;
  }

  /**
   * Detect language from text
   */
  detectLanguage(text) {
    if (!text || text.length < 10) return { code: 'unknown', name: 'Unknown', confidence: 0 };

    // Count character matches for each language
    const langScores = {};

    for (const [code, pattern] of Object.entries(this.languagePatterns)) {
      const matches = (text.match(pattern.regex) || []).length;
      if (matches > 0) {
        langScores[code] = {
          name: pattern.name,
          score: matches,
          percentage: (matches / text.length) * 100
        };
      }
    }

    // Return language with highest match percentage
    let detectedLang = { code: 'en', name: 'English', confidence: 0 };

    for (const [code, data] of Object.entries(langScores)) {
      if (data.percentage > detectedLang.confidence) {
        detectedLang = {
          code: code,
          name: data.name,
          confidence: Math.min(data.percentage, 100)
        };
      }
    }

    return detectedLang;
  }

  /**
   * Normalize text (remove extra whitespace, etc)
   */
  normalizeText(text) {
    return text
      .replace(/\s+/g, ' ')           // Collapse whitespace
      .replace(/[\n\r\t]/g, ' ')      // Remove control chars
      .trim()
      .substring(0, 1000);            // Max 1000 chars
  }

  /**
   * Check if element is visible
   */
  isElementVisible(element) {
    if (!element) return false;
    const style = window.getComputedStyle(element);
    return style.display !== 'none' &&
           style.visibility !== 'hidden' &&
           style.opacity !== '0';
  }
}

// Export for use in content.js (browser global)
if (typeof window !== 'undefined') {
  window.TextExtractor = TextExtractor;
}
// Export for Node.js (testing)
if (typeof module !== 'undefined' && module.exports) {
  module.exports = TextExtractor;
}

