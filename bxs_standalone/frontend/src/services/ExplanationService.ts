import { GoogleGenerativeAI } from "@google/generative-ai";
import type { Arrangement, Card } from './OptimizationService';
import type { EVResponse } from './OptimizationService';

/**
 * ExplanationService - LLM-based Strategic Assessment (System 2 Analyst)
 * Takes quantitative results from V5.1 API and generates human-readable explanations
 */
export class ExplanationService {
  private genAI: GoogleGenerativeAI;
  private model: string = "gemini-1.5-pro-latest";

  constructor() {
    const apiKey = import.meta.env.VITE_GEMINI_API_KEY;
    if (!apiKey) {
      console.warn("VITE_GEMINI_API_KEY not set. Explanation service will be disabled.");
    }
    this.genAI = new GoogleGenerativeAI(apiKey || "");
  }

  /**
   * Generate strategic assessment for an arrangement
   */
  public async generateExplanation(
    arrangement: Arrangement,
    ev: EVResponse,
    candidateCount: number
  ): Promise<{ strategicAssessment: string }> {
    if (!import.meta.env.VITE_GEMINI_API_KEY) {
      return {
        strategicAssessment: `Arrangement selected from ${candidateCount} candidates. EV: ${ev.mean.toFixed(2)} (±${ev.sd.toFixed(2)}). Scoop probability: ${(ev.pScoop * 100).toFixed(1)}%.`
      };
    }

    try {
      const model = this.genAI.getGenerativeModel({ model: this.model });

      // Format arrangement for LLM
      const frontStr = this.formatCards(arrangement.front);
      const middleStr = this.formatCards(arrangement.middle);
      const backStr = this.formatCards(arrangement.back);

      const prompt = `
You are a world-class Binh Xap Xam (Closed-Face Chinese Poker) GTO Analyst (System 2).

Analyze the following arrangement and provide a strategic assessment.

**Arrangement:**
- Front (3 cards): ${frontStr}
- Middle (5 cards): ${middleStr}
- Back (5 cards): ${backStr}

**Quantitative Analysis:**
- Expected Value (EV): ${ev.mean.toFixed(2)} points (±${ev.sd.toFixed(2)})
- Scoop Probability: ${(ev.pScoop * 100).toFixed(1)}%
- Candidates Evaluated: ${candidateCount}

**Analysis Guidelines:**
1. Interpret the EV: Positive EV is good, negative is bad. Higher is better.
2. Scoop Equity: Higher scoop probability indicates stronger front/middle hands.
3. Strategic Trade-offs: Explain the balance between royalties and scoop potential.
4. Risk Assessment: Evaluate the risk/reward profile of this arrangement.

Provide a concise (2-3 sentences) strategic assessment explaining why this arrangement is optimal or what trade-offs it represents.
      `;

      const result = await model.generateContent(prompt);
      const response = await result.response;
      const text = response.text();

      return {
        strategicAssessment: text.trim()
      };

    } catch (error) {
      console.error("Explanation generation failed:", error);
      return {
        strategicAssessment: `Arrangement selected from ${candidateCount} candidates. EV: ${ev.mean.toFixed(2)} (±${ev.sd.toFixed(2)}). Scoop probability: ${(ev.pScoop * 100).toFixed(1)}%.`
      };
    }
  }

  /**
   * Format cards array to readable string
   */
  private formatCards(cards: Card[]): string {
    const rankMap: Record<number, string> = {
      2: '2', 3: '3', 4: '4', 5: '5', 6: '6', 7: '7', 8: '8', 9: '9',
      10: 'T', 11: 'J', 12: 'Q', 13: 'K', 14: 'A'
    };
    return cards.map(c => `${rankMap[c.r]}${c.s}`).join(', ');
  }
}

// Export singleton instance
export const explanationService = new ExplanationService();

