import { VercelRequest, VercelResponse } from '@vercel/node';

// CRM Triage with Llama 3.1 via Ollama
interface TriageRequest {
  text: string;
  locale?: string;
  attachments?: string[];
}

interface ContactInfo {
  name?: string;
  email?: string;
  phone?: string;
}

interface TriageResult {
  contact: ContactInfo;
  intent: 'sales' | 'support' | 'partnership' | 'other';
  priority: 'P0' | 'P1' | 'P2' | 'P3';
  language: string;
  summary: string;
  next_actions: string[];
}

const baseURL = process.env.OPENAI_BASE_URL || "http://localhost:11434/v1";
const apiKey = process.env.OPENAI_API_KEY || "ollama";
const model = process.env.LLM_MODEL || "llama3.1:8b-instruct";

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed', allowed_methods: ['POST'] });
  }

  try {
    const { text, locale = "en", attachments = [] }: TriageRequest = req.body;

    if (!text) {
      return res.status(400).json({
        error: 'Missing required field: text',
        example: {
          text: "Hi, I run a travel blog in Spanish and want to partner on affiliate bookings.",
          locale: "es",
          attachments: []
        }
      });
    }

    const schema = {
      type: "object",
      properties: {
        contact: {
          type: "object",
          properties: {
            name: { type: "string" },
            email: { type: "string" },
            phone: { type: "string" }
          }
        },
        intent: { type: "string", enum: ["sales", "support", "partnership", "other"] },
        priority: { type: "string", enum: ["P0", "P1", "P2", "P3"] },
        language: { type: "string" },
        summary: { type: "string" },
        next_actions: { type: "array", items: { type: "string" } }
      },
      required: ["intent", "priority", "summary", "next_actions"]
    };

    const prompt = [
      {
        role: "system",
        content: `You are a CRM triage assistant for AiCan Fly development platform.
Extract structured JSON ONLY matching this schema: ${JSON.stringify(schema)}.

Guidelines:
- Classify intent: sales (new business), support (help/bugs), partnership (affiliates/integrations), other
- Set priority: P0 (urgent/outage), P1 (important), P2 (normal), P3 (low)
- Extract contact info if available
- Identify language used
- Create 2-3 word summary
- List specific next actions (2-4 items)
- Be concise and accurate

Language: ${locale}`
      },
      {
        role: "user",
        content: text
      }
    ];

    console.log(`🧠 Llama CRM triage request: ${text.substring(0, 100)}...`);

    // Call Ollama via OpenAI-compatible API
    const llamaResponse = await fetch(`${baseURL}/chat/completions`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${apiKey}`
      },
      body: JSON.stringify({
        model,
        messages: prompt,
        temperature: 0.1, // Low temperature for structured output
        max_tokens: 512,
        response_format: { type: "json_object" }
      })
    });

    if (!llamaResponse.ok) {
      const errorText = await llamaResponse.text();
      console.error(`Llama API error: ${errorText}`);

      // Fallback to rule-based triage
      const fallbackTriage: TriageResult = {
        contact: {},
        intent: text.toLowerCase().includes('partner') ? 'partnership' :
                text.toLowerCase().includes('support') ? 'support' : 'other',
        priority: 'P2',
        language: locale,
        summary: 'Auto-classified (Llama offline)',
        next_actions: ['Review message', 'Assign to appropriate team']
      };

      return res.status(200).json({
        ok: true,
        triage: fallbackTriage,
        fallback: true,
        error: 'Llama API unavailable'
      });
    }

    const data = await llamaResponse.json();
    const content = data?.choices?.[0]?.message?.content ?? "{}";

    let triageResult: TriageResult;
    try {
      triageResult = JSON.parse(content);
    } catch (parseError) {
      // Fallback parsing
      triageResult = {
        contact: {},
        intent: 'other',
        priority: 'P2',
        language: locale,
        summary: 'Parse error - manual review needed',
        next_actions: ['Manual review required', 'Check original message']
      };
    }

    console.log(`✅ CRM triage complete: ${triageResult.intent} (${triageResult.priority})`);

    return res.status(200).json({
      ok: true,
      triage: triageResult,
      model: model,
      fallback: false,
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    console.error('CRM triage error:', error);
    return res.status(500).json({
      error: 'Internal server error',
      details: (error as Error).message
    });
  }
}
