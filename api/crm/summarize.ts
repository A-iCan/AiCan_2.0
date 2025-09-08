import { VercelRequest, VercelResponse } from '@vercel/node';

// CRM Thread Summarization with Llama
interface SummarizeRequest {
  thread: string;
  max_bullets?: number;
  focus?: 'next_steps' | 'decisions' | 'full_context';
}

interface SummaryResult {
  key_points: string[];
  next_steps: string[];
  decisions_made: string[];
  participants: string[];
  timeline: string;
  priority_level: 'high' | 'medium' | 'low';
}

const baseURL = process.env.OPENAI_BASE_URL || "http://localhost:11434/v1";
const apiKey = process.env.OPENAI_API_KEY || "ollama";
const model = process.env.LLM_MODEL || "llama3.1:8b-instruct";

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed', allowed_methods: ['POST'] });
  }

  try {
    const { thread, max_bullets = 5, focus = 'full_context' }: SummarizeRequest = req.body;

    if (!thread) {
      return res.status(400).json({
        error: 'Missing required field: thread',
        example: {
          thread: "Email thread or conversation content...",
          max_bullets: 5,
          focus: "next_steps"
        }
      });
    }

    const schema = {
      type: "object",
      properties: {
        key_points: { type: "array", items: { type: "string" } },
        next_steps: { type: "array", items: { type: "string" } },
        decisions_made: { type: "array", items: { type: "string" } },
        participants: { type: "array", items: { type: "string" } },
        timeline: { type: "string" },
        priority_level: { type: "string", enum: ["high", "medium", "low"] }
      },
      required: ["key_points", "next_steps", "priority_level"]
    };

    const focusInstructions = {
      'next_steps': 'Focus heavily on actionable next steps and who should do what.',
      'decisions': 'Focus on decisions made, agreed-upon directions, and commitments.',
      'full_context': 'Provide balanced summary of key points, decisions, and actions.'
    };

    const prompt = [
      {
        role: "system",
        content: `You are a CRM conversation summarizer for AiCan Fly development platform.

Summarize the conversation thread into structured JSON matching this schema: ${JSON.stringify(schema)}.

${focusInstructions[focus]}

Guidelines:
- Extract max ${max_bullets} key points
- Identify clear next steps with owners if mentioned
- Note any decisions or commitments made
- List participants if identifiable
- Estimate timeline if mentioned
- Assess priority: high (urgent/blocking), medium (important), low (routine)
- Be concise but comprehensive`
      },
      {
        role: "user",
        content: `Please summarize this conversation thread:\n\n${thread}`
      }
    ];

    console.log(`📝 Llama summarization request: ${thread.substring(0, 100)}...`);

    const llamaResponse = await fetch(`${baseURL}/chat/completions`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${apiKey}`
      },
      body: JSON.stringify({
        model,
        messages: prompt,
        temperature: 0.2, // Low temperature for consistent summaries
        max_tokens: 1024,
        response_format: { type: "json_object" }
      })
    });

    if (!llamaResponse.ok) {
      const errorText = await llamaResponse.text();
      console.error(`Llama API error: ${errorText}`);

      // Fallback summary
      const fallbackSummary: SummaryResult = {
        key_points: ['Conversation requires manual review'],
        next_steps: ['Review original thread', 'Assign appropriate team member'],
        decisions_made: [],
        participants: [],
        timeline: 'Unknown',
        priority_level: 'medium'
      };

      return res.status(200).json({
        ok: true,
        summary: fallbackSummary,
        fallback: true,
        error: 'Llama API unavailable'
      });
    }

    const data = await llamaResponse.json();
    const content = data?.choices?.[0]?.message?.content ?? "{}";

    let summaryResult: SummaryResult;
    try {
      summaryResult = JSON.parse(content);
    } catch (parseError) {
      summaryResult = {
        key_points: ['Summary parsing failed - manual review needed'],
        next_steps: ['Manual review required'],
        decisions_made: [],
        participants: [],
        timeline: 'Unknown',
        priority_level: 'medium'
      };
    }

    console.log(`✅ Thread summarization complete: ${summaryResult.key_points.length} points, ${summaryResult.next_steps.length} actions`);

    return res.status(200).json({
      ok: true,
      summary: summaryResult,
      model: model,
      focus: focus,
      fallback: false,
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    console.error('CRM summarization error:', error);
    return res.status(500).json({
      error: 'Internal server error',
      details: (error as Error).message
    });
  }
}
