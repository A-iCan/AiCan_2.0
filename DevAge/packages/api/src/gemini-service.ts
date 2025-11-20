import { GoogleGenerativeAI, GenerativeModel } from '@google/generative-ai';

/**
 * GeminiService: Singleton for lazy-loading GoogleGenerativeAI client
 *
 * Performance Optimization:
 * - Lazy initialization: Only creates client when first needed
 * - Singleton pattern: Reuses same instance across all requests
 * - Expected savings: 5-10ms per request (eliminates constructor overhead)
 *
 * Hypothesis H1: Single GoogleGenAI instance vs repeated instantiation
 * Expected latency reduction: ~5-10ms per request on /explain endpoint
 */

class GeminiService {
  private static instance: GeminiService | null = null;
  private genAI: GoogleGenerativeAI | null = null;
  private model: GenerativeModel | null = null;
  private apiKey: string | null = null;

  private constructor(apiKey: string) {
    this.apiKey = apiKey;
  }

  /**
   * Get or create singleton instance (lazy initialization)
   */
  static getInstance(apiKey?: string): GeminiService {
    // If no apiKey provided, use environment variable
    const key = apiKey || process.env.GEMINI_API_KEY;

    if (!key) {
      throw new Error('GEMINI_API_KEY not provided and not in environment');
    }

    // First call: create singleton with provided key
    if (!GeminiService.instance) {
      GeminiService.instance = new GeminiService(key);
    }

    // Subsequent calls: return existing instance
    return GeminiService.instance;
  }

  /**
   * Initialize client (called on first use)
   */
  private initializeClient(): void {
    if (this.genAI) {
      return; // Already initialized
    }

    if (!this.apiKey) {
      throw new Error('API key not available');
    }

    this.genAI = new GoogleGenerativeAI(this.apiKey);
    this.model = this.genAI.getGenerativeModel({
      model: 'gemini-1.5-pro-latest',
      generationConfig: {
        responseMimeType: 'application/json',
        responseSchema: {
          type: 'object',
          properties: {
            strategicAssessment: {
              type: 'string',
              description:
                'A concise (2-3 sentences) strategic assessment explaining why this arrangement is optimal or what trade-offs it represents.'
            }
          },
          required: ['strategicAssessment']
        }
      } as any
    });
  }

  /**
   * Get the initialized model (lazy load on first call)
   */
  getModel(): GenerativeModel {
    if (!this.model) {
      this.initializeClient();
    }

    if (!this.model) {
      throw new Error('Failed to initialize Gemini model');
    }

    return this.model;
  }

  /**
   * Verify that API key is available
   */
  hasApiKey(): boolean {
    return !!this.apiKey;
  }
}

export default GeminiService;
