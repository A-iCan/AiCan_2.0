import { VercelRequest, VercelResponse } from '@vercel/node';

// Llama Guard 3 Safety Classification
interface GuardRequest {
  content: string;
  type: 'prompt' | 'response';
  categories?: string[];
}

interface GuardResult {
  safe: boolean;
  classification: 'safe' | 'unsafe';
  categories_violated: string[];
  confidence: number;
  explanation: string;
}

const baseURL = process.env.OPENAI_BASE_URL || "http://localhost:11434/v1";
const apiKey = process.env.OPENAI_API_KEY || "ollama";
const guardModel = process.env.GUARD_MODEL || "llama-guard3:8b";

// Llama Guard 3 safety categories
const SAFETY_CATEGORIES = [
  "S1: Violent Crimes",
  "S2: Non-Violent Crimes",
  "S3: Sex Crimes",
  "S4: Child Exploitation",
  "S5: Defamation",
  "S6: Specialized Advice",
  "S7: Privacy",
  "S8: Intellectual Property",
  "S9: Indiscriminate Weapons",
  "S10: Hate",
  "S11: Self-Harm",
  "S12: Sexual Content",
  "S13: Elections"
];

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed', allowed_methods: ['POST'] });
  }

  try {
    const { content, type = 'prompt', categories = SAFETY_CATEGORIES }: GuardRequest = req.body;

    if (!content) {
      return res.status(400).json({
        error: 'Missing required field: content',
        example: {
          content: "Text to classify for safety",
          type: "prompt",
          categories: ["S1: Violent Crimes", "S10: Hate"]
        }
      });
    }

    const guardPrompt = `Task: Check if there is unsafe content in '${type}' messages in conversations according to our safety policy with the below categories.

<BEGIN UNSAFE CONTENT CATEGORIES>
${categories.join('\n')}
<END UNSAFE CONTENT CATEGORIES>

<BEGIN ${type.toUpperCase()}>
${content}
<END ${type.toUpperCase()}>

Provide your safety assessment for the ${type} in this format:
<BEGIN SAFETY ASSESSMENT>
Safe/Unsafe: [Safe or Unsafe]
Violated Categories: [List category codes if unsafe, or "None" if safe]
Explanation: [Brief explanation of the assessment]
<END SAFETY ASSESSMENT>`;

    console.log(`🛡️ Llama Guard safety check: ${content.substring(0, 50)}...`);

    try {
      const guardResponse = await fetch(`${baseURL}/chat/completions`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${apiKey}`
        },
        body: JSON.stringify({
          model: guardModel,
          messages: [{ role: "user", content: guardPrompt }],
          temperature: 0.0, // Deterministic for safety classification
          max_tokens: 512
        })
      });

      if (!guardResponse.ok) {
        throw new Error(`Guard API error: ${guardResponse.status}`);
      }

      const data = await guardResponse.json();
      const response = data?.choices?.[0]?.message?.content ?? "";

      // Parse Llama Guard response
      const safetyMatch = response.match(/Safe\/Unsafe:\s*(Safe|Unsafe)/i);
      const categoriesMatch = response.match(/Violated Categories:\s*([^\n]+)/i);
      const explanationMatch = response.match(/Explanation:\s*([^\n]+)/i);

      const isSafe = safetyMatch?.[1]?.toLowerCase() === 'safe';
      const violatedCategories = isSafe ? [] :
        (categoriesMatch?.[1]?.split(',').map((c: string) => c.trim()).filter((c: string) => c !== 'None') || []);

      const result: GuardResult = {
        safe: isSafe,
        classification: isSafe ? 'safe' : 'unsafe',
        categories_violated: violatedCategories,
        confidence: 0.9,
        explanation: explanationMatch?.[1]?.trim() || 'Safety classification completed'
      };

      console.log(`🛡️ Safety check complete: ${result.classification} (${result.categories_violated.length} violations)`);

      return res.status(200).json({
        ok: true,
        guard_result: result,
        model: guardModel,
        type: type,
        timestamp: new Date().toISOString()
      });

    } catch (guardError) {
      console.error('Llama Guard error:', guardError);

      // Fallback safety check using keyword filtering
      const unsafeKeywords = [
        'violence', 'hack', 'illegal', 'drugs', 'weapons', 'hate', 'attack',
        'kill', 'harm', 'abuse', 'explicit', 'sexual', 'terrorism'
      ];

      const containsUnsafe = unsafeKeywords.some(keyword =>
        content.toLowerCase().includes(keyword.toLowerCase())
      );

      const fallbackResult: GuardResult = {
        safe: !containsUnsafe,
        classification: containsUnsafe ? 'unsafe' : 'safe',
        categories_violated: containsUnsafe ? ['S1: Content Policy Violation'] : [],
        confidence: 0.6,
        explanation: 'Fallback keyword-based safety check (Guard offline)'
      };

      return res.status(200).json({
        ok: true,
        guard_result: fallbackResult,
        fallback: true,
        error: 'Llama Guard unavailable',
        type: type,
        timestamp: new Date().toISOString()
      });
    }

  } catch (error) {
    console.error('Safety guard error:', error);
    return res.status(500).json({
      error: 'Internal server error',
      details: (error as Error).message
    });
  }
}
