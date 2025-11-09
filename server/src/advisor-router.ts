/**
 * Minimal Advisor Router - Google AI Studio (Gemini) Backend
 * 
 * Routes advisor calls to Gemini via AI Studio API key.
 * No UI changes - backend only.
 * 
 * SOP v25.1 compliant
 * Framework: NNP, F2S2, H0M
 */

import { GoogleGenerativeAI } from '@google/generative-ai';

const GOOGLE_AI_STUDIO_API_KEY = process.env.GOOGLE_AI_STUDIO_API_KEY;

if (!GOOGLE_AI_STUDIO_API_KEY) {
  throw new Error('GOOGLE_AI_STUDIO_API_KEY not configured. Set in Secret Manager.');
}

const genAI = new GoogleGenerativeAI(GOOGLE_AI_STUDIO_API_KEY);

/**
 * Advisor router - calls Gemini for arrangement rationale
 */
export async function getAdvisorRationale(
  arrangement: {
    frontHand: string[];
    midHand: string[];
    backHand: string[];
  },
  ev: {
    mean: number;
    pScooped: number;
  },
  options: {
    opponentArchetype?: 'GTO' | 'Conservative' | 'RoyaltyChaser';
    mode?: 'fast' | 'balanced' | 'thorough';
  } = {}
): Promise<{
  recommendation: 'PLAY' | 'SURRENDER';
  rationale: string;
  confidence: number;
}> {
  const { opponentArchetype = 'GTO', mode = 'balanced' } = options;

  // SURRENDER check (pScooped ≥ 0.40)
  if (ev.pScooped >= 0.40) {
    return {
      recommendation: 'SURRENDER',
      rationale: `High scoop probability (${(ev.pScooped * 100).toFixed(1)}%). Expected value: ${ev.mean.toFixed(2)} points.`,
      confidence: 0.95
    };
  }

  // Call Gemini for rationale
  const model = genAI.getGenerativeModel({ 
    model: mode === 'thorough' ? 'gemini-2.0-flash-exp' : 'gemini-1.5-flash'
  });

  const prompt = `You are a Binh Xap Sam (Chinese Poker) advisor. Analyze this arrangement:

Front Hand: ${arrangement.frontHand.join(', ')}
Mid Hand: ${arrangement.midHand.join(', ')}
Back Hand: ${arrangement.backHand.join(', ')}

Expected Value: ${ev.mean.toFixed(2)} points
Scoop Probability: ${(ev.pScooped * 100).toFixed(1)}%
Opponent Style: ${opponentArchetype}

Provide a brief rationale (2-3 sentences) explaining why this arrangement is optimal or what risks to watch for.`;

  try {
    const result = await model.generateContent(prompt);
    const response = await result.response;
    const text = response.text();

    return {
      recommendation: 'PLAY',
      rationale: text.trim(),
      confidence: ev.pScooped < 0.20 ? 0.90 : 0.75
    };
  } catch (error: any) {
    // Fallback if Gemini fails
    return {
      recommendation: 'PLAY',
      rationale: `EV: ${ev.mean.toFixed(2)} points. Scoop risk: ${(ev.pScooped * 100).toFixed(1)}%.`,
      confidence: 0.70
    };
  }
}

/**
 * A/B flag router (lightweight comparison)
 */
export async function compareArrangements(
  arrangementA: any,
  arrangementB: any,
  evA: any,
  evB: any
): Promise<{
  winner: 'A' | 'B' | 'TIE';
  delta: number;
  rationale: string;
}> {
  const delta = evB.mean - evA.mean;
  
  if (Math.abs(delta) < 0.1) {
    return {
      winner: 'TIE',
      delta,
      rationale: 'Arrangements are statistically equivalent.'
    };
  }

  const winner = delta > 0 ? 'B' : 'A';
  const rationale = `Arrangement ${winner} is better by ${Math.abs(delta).toFixed(2)} points EV.`;

  // Log for Jules analysis
  console.log(JSON.stringify({
    timestamp: new Date().toISOString(),
    comparison: { A: evA.mean, B: evB.mean, delta },
    winner
  }));

  return { winner, delta, rationale };
}

