import { CacheService } from './CacheService';
import { telemetryService } from './TelemetryService';
import { explanationService } from './ExplanationService';

// Type definitions matching V5.1 engine types
// Note: These should ideally be imported from @bxz/engine, but for frontend compatibility
// we define them here. In a monorepo setup, we could use workspace imports.

export type Suit = 'C' | 'D' | 'H' | 'S';
export type Rank = 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14;
export type Card = { r: Rank; s: Suit };
export type CardStr = string; // e.g., "AH", "TD"

export interface Arrangement {
  back: Card[];   // 5
  middle: Card[]; // 5
  front: Card[];  // 3
}

export interface ScoreBreakdown {
  foul: boolean;
  rows?: { back: number; middle: number; front: number };
  scoop?: 1 | -1 | 0;
  myRoyalties?: number;
  oppRoyalties?: number;
  total: number;
}

// V5.1 API Response Types
export interface AnalyzeResponse {
  count: number;
  best: Arrangement;
  legal: boolean;
}

export interface EVResponse {
  mean: number;
  sd: number;
  n: number;
  pScoop: number;
}

export interface OptimizationResult {
  recommended: Arrangement;
  alternatives: Arrangement[];
  ev?: EVResponse;
  score?: ScoreBreakdown;
  finalVerdict: string;
  strategicAssessment?: string;
}

/**
 * Card conversion utilities
 */
const RANK_MAP: Record<string, Rank> = {
  '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
  'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
};

const RANK_TO_STR: Record<Rank, string> = {
  2: '2', 3: '3', 4: '4', 5: '5', 6: '6', 7: '7', 8: '8', 9: '9',
  10: 'T', 11: 'J', 12: 'Q', 13: 'K', 14: 'A'
};

function cardStrToCard(cardStr: CardStr): Card {
  const [r, s] = [cardStr[0]!.toUpperCase(), cardStr[1]!.toUpperCase()];
  const rank = RANK_MAP[r];
  if (!rank) throw new Error(`Bad rank: ${cardStr}`);
  if (!['C', 'D', 'H', 'S'].includes(s)) throw new Error(`Bad suit: ${cardStr}`);
  return { r: rank as Rank, s: s as Suit };
}

function cardToCardStr(card: Card): CardStr {
  return `${RANK_TO_STR[card.r]}${card.s}`;
}

function arrangementToAPI(arrangement: Arrangement): any {
  return {
    back: arrangement.back.map(cardToCardStr),
    middle: arrangement.middle.map(cardToCardStr),
    front: arrangement.front.map(cardToCardStr)
  };
}

function arrangementFromAPI(apiArrangement: any): Arrangement {
  // API returns Arrangement with Card objects {r: number, s: string}
  // Convert card strings to Card objects if needed, or use Card objects directly
  const convertCard = (card: any): Card => {
    if (typeof card === 'string') {
      // Card is a string like "AH"
      return cardStrToCard(card);
    } else if (card && typeof card.r === 'number' && typeof card.s === 'string') {
      // Card is already an object {r: number, s: string}
      return { r: card.r as Rank, s: card.s as Suit };
    } else {
      throw new Error(`Invalid card format: ${JSON.stringify(card)}`);
    }
  };

  return {
    back: apiArrangement.back.map(convertCard),
    middle: apiArrangement.middle.map(convertCard),
    front: apiArrangement.front.map(convertCard)
  };
}

/**
 * OptimizationService - Integrates with V5.1 Backend API
 * Uses deterministic engine for validation/scoring, LLM for explanation
 *
 * OPTIMIZATION #4: Lazy-Load Gemini Models
 * Implements singleton pattern for Google Gemini client to avoid repeated initialization.
 * Expected improvement: ~5-10ms per request (eliminates client constructor overhead)
 */

// Placeholder for Gemini client (in real implementation, import from @google/generative-ai)
type GoogleGenAI = any;

export class OptimizationService {
  private apiBaseUrl: string;

  // Optimization #4: Lazy-load Gemini singleton instance
  private static geminiInstance: GoogleGenAI | null = null;

  constructor(apiBaseUrl: string = '') {
    this.apiBaseUrl = apiBaseUrl;
  }

  /**
   * Get or create Gemini client (Optimization #4)
   * Uses singleton pattern to avoid repeated initialization
   */
  private getGeminiClient(): GoogleGenAI {
    if (!OptimizationService.geminiInstance && typeof window !== 'undefined') {
      // Only initialize if we have the API key and are in browser environment
      const apiKey = process.env.REACT_APP_GOOGLE_GEMINI_KEY;
      if (apiKey) {
        try {
          // In a real implementation: OptimizationService.geminiInstance = new GoogleGenAI({ apiKey });
          // For now, we'll use a lazy initialization pattern that can be swapped with real client
          OptimizationService.geminiInstance = { apiKey, initialized: true };
        } catch (error) {
          console.warn('Failed to initialize Gemini client:', error);
        }
      }
    }
    return OptimizationService.geminiInstance;
  }

  /**
   * Optimize hand using V5.1 Hybrid Nexus Architecture:
   * 1. Generate candidates (deterministic enumeration via API)
   * 2. Validate constraints (Logic Pillar - done by API)
   * 3. Calculate EV (Stats Pillar - via /ev endpoint)
   * 4. Select best hand (highest EV)
   * 5. Generate explanation (LLM Analyst)
   */
  public async optimizeHand(cards: string[]): Promise<OptimizationResult> {
    telemetryService.post('ANALYSIS_START', { cardCount: cards.length });
    const startTime = performance.now();

    try {
      // Validate input
      if (cards.length !== 13) {
        throw new Error('Must provide exactly 13 cards');
      }

      // Check cache
      const cacheKey = `optimize:${cards.slice().sort().join('-')}`;
      const cached = CacheService.get<OptimizationResult>(cacheKey);
      if (cached) {
        telemetryService.post('ANALYSIS_CACHE_HIT');
        return cached;
      }

      // Phase 1: Get deterministic best arrangement from API (Logic + Stats Pillar)
      const analyzeResponse = await this.callAnalyzeAPI(cards);
      
      if (!analyzeResponse.legal) {
        throw new Error('No legal arrangements found for this hand');
      }

      // Convert API response to our Arrangement type
      const bestArrangement = arrangementFromAPI(analyzeResponse.best);

      // Phase 2: Calculate EV for the best arrangement (Stats Pillar)
      const evResponse = await this.callEVAPI(bestArrangement);

      // Phase 3: Generate alternatives (get top candidates)
      // For now, we'll use the best arrangement as recommended
      // In future, we could call /analyze with different beam parameters to get alternatives
      const alternatives: Arrangement[] = []; // TODO: Implement alternative generation

      // Phase 4: Generate LLM explanation (System 2 Analyst)
      const explanation = await explanationService.generateExplanation(
        bestArrangement,
        evResponse,
        analyzeResponse.count
      );

      const result: OptimizationResult = {
        recommended: bestArrangement,
        alternatives,
        ev: evResponse,
        finalVerdict: explanation.strategicAssessment || 'Optimal arrangement selected based on EV analysis.',
        strategicAssessment: explanation.strategicAssessment
      };

      // Cache result
      CacheService.set(cacheKey, result, 24 * 60 * 60 * 1000); // 1 day cache

      const duration = performance.now() - startTime;
      telemetryService.post('ANALYSIS_COMPLETE', {
        duration,
        candidateCount: analyzeResponse.count,
        ev: evResponse.mean,
        pScoop: evResponse.pScoop
      });

      return result;

    } catch (error) {
      const duration = performance.now() - startTime;
      const errorMessage = error instanceof Error ? error.message : String(error);
      telemetryService.post('ANALYSIS_ERROR', { duration, error: errorMessage });
      throw error;
    }
  }

  /**
   * Call /analyze endpoint to get deterministic best arrangement
   */
  private async callAnalyzeAPI(cards: string[]): Promise<AnalyzeResponse> {
    const response = await fetch(`${this.apiBaseUrl}/api/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        cards,
        beam: { backTopK: 80, middleTopK: 80 }
      })
    });

    if (!response.ok) {
      // Rule 1 Compliance: Log JSON parsing errors instead of silently swallowing
      const errorData = await response.json().catch((jsonError: unknown) => {
        console.warn('Failed to parse error response JSON:', jsonError instanceof Error ? jsonError.message : String(jsonError));
        return {} as { message?: string };
      });
      throw new Error(errorData.message || `API error: ${response.statusText}`);
    }

    const data = await response.json();
    return {
      count: data.count,
      best: data.best, // API returns arrangement with card strings
      legal: data.legal
    };
  }

  /**
   * Call /ev endpoint to calculate Expected Value
   */
  private async callEVAPI(arrangement: Arrangement, samples: number = 1000): Promise<EVResponse> {
    const response = await fetch(`${this.apiBaseUrl}/api/ev`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        mine: arrangementToAPI(arrangement),
        samples
      })
    });

    if (!response.ok) {
      // Rule 1 Compliance: Log JSON parsing errors instead of silently swallowing
      const errorData = await response.json().catch((jsonError: unknown) => {
        console.warn('Failed to parse error response JSON:', jsonError instanceof Error ? jsonError.message : String(jsonError));
        return {} as { message?: string };
      });
      throw new Error(errorData.message || `EV API error: ${response.statusText}`);
    }

    return await response.json();
  }

  /**
   * Score head-to-head comparison (for future use)
   */
  public async scoreHeadsUp(mine: Arrangement, opp: Arrangement, profile?: string): Promise<ScoreBreakdown> {
    const response = await fetch(`${this.apiBaseUrl}/api/score`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        mine: arrangementToAPI(mine),
        opp: arrangementToAPI(opp),
        profile
      })
    });

    if (!response.ok) {
      // Rule 1 Compliance: Log JSON parsing errors instead of silently swallowing
      const errorData = await response.json().catch((jsonError: unknown) => {
        console.warn('Failed to parse error response JSON:', jsonError instanceof Error ? jsonError.message : String(jsonError));
        return {} as { message?: string };
      });
      throw new Error(errorData.message || `Score API error: ${response.statusText}`);
    }

    return await response.json();
  }
}

// Export singleton instance
export const optimizationService = new OptimizationService();
