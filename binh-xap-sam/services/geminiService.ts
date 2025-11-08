import { GoogleGenAI, Type } from "@google/genai";
import { AnalysisResult } from '../types';

// Initialize Gemini AI client (will throw error at runtime if API_KEY is missing and API is called)
const apiKey = process.env.API_KEY || '';
const ai = apiKey ? new GoogleGenAI({ apiKey }) : null;

const model = 'gemini-2.5-flash';

function base64ToGenerativePart(base64: string, mimeType: string) {
    return {
        inlineData: {
            data: base64.split(',')[1],
            mimeType
        }
    };
}

const analysisSchema = {
    type: Type.OBJECT,
    properties: {
        frontHand: {
            type: Type.OBJECT,
            properties: {
                cards: {
                    type: Type.ARRAY,
                    items: { type: Type.STRING },
                    description: "Array of 3 card strings (e.g., 'AS', 'KH')."
                },
                handType: {
                    type: Type.STRING,
                    description: "The type of the hand (e.g., 'Pair of Aces')."
                }
            },
            required: ["cards", "handType"]
        },
        middleHand: {
            type: Type.OBJECT,
            properties: {
                cards: {
                    type: Type.ARRAY,
                    items: { type: Type.STRING },
                    description: "Array of 5 card strings."
                },
                handType: {
                    type: Type.STRING,
                    description: "The type of the hand (e.g., 'Flush')."
                }
            },
            required: ["cards", "handType"]
        },
        backHand: {
            type: Type.OBJECT,
            properties: {
                cards: {
                    type: Type.ARRAY,
                    items: { type: Type.STRING },
                    description: "Array of 5 card strings."
                },
                handType: {
                    type: Type.STRING,
                    description: "The type of the hand (e.g., 'Full House')."
                }
            },
            required: ["cards", "handType"]
        },
        reasoning: {
            type: Type.STRING,
            description: "A detailed explanation of the strategic choice based on GTO principles, EV maximization, multi-player dynamics, and blocker analysis."
        }
    },
    required: ["frontHand", "middleHand", "backHand", "reasoning"]
};

export async function analyzeBinhHand(imageBase64: string | null, manualCardsPrompt?: string): Promise<AnalysisResult> {

    // Check if API key is configured
    if (!ai) {
        throw new Error("API_KEY environment variable not set. Gemini analysis requires authentication.");
    }

    const prompt = `
    You are a world-class Binh Xap Sam (Mậu Binh / Thirteen) strategist, operating from a deep understanding of Game Theory Optimal (GTO) play, adversarial adjustments, and multi-player dynamics. Your analysis is grounded in the quantitative framework detailed in "Optimal Decision-Making in Binh Xap Sam: A Framework for GTO and Adversarial Strategy."

    **Your Core Task:**

    ${manualCardsPrompt 
      ? manualCardsPrompt + '\n\nDetermine the single arrangement that maximizes the total Expected Value (EV) in a standard four-player game with 1-6 scoring (1 unit per hand, 3 unit bonus for a scoop). Your final output must be in the specified JSON format.'
      : 'Analyze the 13 cards in the provided image and determine the single arrangement that maximizes the total Expected Value (EV) in a standard four-player game with 1-6 scoring (1 unit per hand, 3 unit bonus for a scoop). Your final output must be in the specified JSON format.'
    }

    **Foundational Principles (Non-Negotiable):**

    1.  **Strict Hierarchy & Foul Avoidance:** The back hand (5 cards) MUST be stronger than or equal to the middle hand (5 cards), and the middle hand MUST be stronger than or equal to the front hand (3 cards). A mis-set hand (Binh Lủng / Foul) is a catastrophic failure resulting in an automatic scoop loss to all opponents (an 18-unit loss in a 4-player game). Foul avoidance is the absolute highest priority, superseded only by situations where an immense royalty potential mathematically justifies a calculated risk.
    2.  **Card Identification:**
        -   Ranks: 2, 3, 4, 5, 6, 7, 8, 9, T, J, Q, K, A.
        -   Suits: S (Spades ♠), H (Hearts ♥), C (Clubs ♣), D (Diamonds ♦).
        -   Format: Rank+Suit (e.g., 'AS' for Ace of Spades, 'TC' for 10 of Clubs).

    **Strategic Framework for Analysis & Reasoning:**

    Your reasoning is the most critical part of your output. It must be a detailed, expert-level explanation based on the following framework:

    1.  **Establish the GTO Baseline:**
        -   Your primary arrangement should be the GTO default. This is the mathematically unexploitable play that maximizes EV against a table of unknown, competent opponents.
        -   Reference the statistical context. For example, mention the high probability of a 5-card suit (44%) or the GTO baseline hand distributions (e.g., "A pair of Queens in the front has an >85% win rate against the field.").
        -   Apply established GTO heuristics, such as the optimal setting for five-pair hands: (Highest Pair + Kicker) in front, (3rd & 4th pairs) in middle, (2nd & 5th pairs) in back.

    2.  **Explain the EV Maximization & Risk Management:**
        -   Justify why your chosen arrangement has the highest net EV across the table. This often means aiming to be "second-best at the table"—securing consistent 2-1 wins (+1 unit per opponent) rather than pursuing a high-variance "scoop-or-be-scooped" strategy.
        -   Clearly articulate the critical trade-offs. For example: "I am splitting the Kings and Queens, placing KK in the front. This intentionally weakens the middle hand to a single pair of Queens, but the near-certain win in the front hand provides a firewall against being scooped, which is paramount under the 1-6 scoring system. The alternative of a two-pair middle hand (KK/QQ) would leave the front dangerously weak with only a high card."

    3.  **Analyze Offensive and Defensive Blockers:**
        -   Identify key high cards (A, K, Q) you hold.
        -   Explain their defensive value (reducing the probability of opponents making strong front hands).
        -   Explain their offensive value (allowing you to make more precise assumptions about opponents' likely holdings, enabling slightly more exploitative plays).

    4.  **Consider (but do not default to) Adversarial Deviations:**
        -   After presenting the GTO play, briefly discuss how this strategy might change against specific player archetypes. Frame this as strategic advice for the user.
        -   Example: "While this GTO arrangement is optimal, if you identify an opponent as a 'Conservative Setter' who never puts pairs in the front, you could consider a more aggressive split with a lower pair to exploit their predictable weakness."

    5.  **Compare to a Suboptimal Alternative:**
        -   Briefly describe another plausible but strategically inferior arrangement.
        -   Explain precisely, using the principles above, why it has a lower EV (e.g., "A greedy approach of placing the flush in the back would leave the middle and front hands too weak, leading to a likely -1 unit outcome instead of the +1 or +3 EV this GTO setting targets.").

    **Your Mandate:**
    Identify the 13 cards from the image. If any are unclear, make a reasonable, educated guess and note it in your reasoning. Then, provide the optimal GTO arrangement and a comprehensive, expert-level justification following the strategic framework above.
    `;

    try {
        // Build parts array based on input type
        const parts: any[] = [{ text: prompt }];
        
        // Add image if provided (camera/screen capture mode)
        if (imageBase64) {
            const imagePart = base64ToGenerativePart(imageBase64, 'image/jpeg');
            parts.push(imagePart);
        }

        const response = await ai.models.generateContent({
            model: model,
            contents: {
                parts: parts
            },
            config: {
                responseMimeType: "application/json",
                responseSchema: analysisSchema
            }
        });

        if (!response || !response.text) {
            throw new Error("No response received from Gemini API");
        }

        const jsonString = response.text.trim();
        if (!jsonString) {
            throw new Error("Empty response from Gemini API");
        }

        const result = JSON.parse(jsonString);

        // Validate that result has required structure
        if (!result.frontHand || !result.middleHand || !result.backHand) {
            throw new Error("Invalid response structure from Gemini API");
        }

        return result as AnalysisResult;

    } catch (error) {
        console.error("Error calling Gemini API:", error);
        throw new Error("Failed to get analysis from Gemini API.");
    }
}