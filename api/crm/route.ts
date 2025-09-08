import { VercelRequest, VercelResponse } from '@vercel/node';

// CRM Routing with Tool Calling via Llama
interface RouteRequest {
  triage_result: any; // From triage endpoint
  available_queues?: string[];
  available_owners?: string[];
}

interface RouteResult {
  recommended_queue: string;
  recommended_owner?: string;
  confidence: number;
  reasoning: string;
  suggested_actions: {
    action: string;
    tool: string;
    parameters: any;
  }[];
}

const baseURL = process.env.OPENAI_BASE_URL || "http://localhost:11434/v1";
const apiKey = process.env.OPENAI_API_KEY || "ollama";
const model = process.env.LLM_MODEL || "llama3.1:8b-instruct";

// Available CRM tools
const crmTools = [
  {
    type: "function",
    function: {
      name: "create_ticket",
      description: "Create a support ticket in the CRM system",
      parameters: {
        type: "object",
        properties: {
          title: { type: "string" },
          priority: { type: "string", enum: ["P0", "P1", "P2", "P3"] },
          queue: { type: "string" },
          assignee: { type: "string" },
          labels: { type: "array", items: { type: "string" } }
        },
        required: ["title", "priority", "queue"]
      }
    }
  },
  {
    type: "function",
    function: {
      name: "lookup_contact",
      description: "Look up existing contact information",
      parameters: {
        type: "object",
        properties: {
          email: { type: "string" },
          phone: { type: "string" },
          name: { type: "string" }
        }
      }
    }
  },
  {
    type: "function",
    function: {
      name: "schedule_followup",
      description: "Schedule a follow-up task",
      parameters: {
        type: "object",
        properties: {
          date: { type: "string" },
          task: { type: "string" },
          assignee: { type: "string" },
          reminder: { type: "boolean" }
        },
        required: ["date", "task"]
      }
    }
  }
];

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed', allowed_methods: ['POST'] });
  }

  try {
    const {
      triage_result,
      available_queues = ['support', 'sales', 'partnerships', 'dev'],
      available_owners = ['auto-assign']
    }: RouteRequest = req.body;

    if (!triage_result) {
      return res.status(400).json({
        error: 'Missing required field: triage_result',
        example: {
          triage_result: { intent: 'support', priority: 'P1', summary: '...' },
          available_queues: ['support', 'sales', 'partnerships'],
          available_owners: ['john@aican.dev', 'sarah@aican.dev']
        }
      });
    }

    const routingPrompt = [
      {
        role: "system",
        content: `You are a CRM routing agent for AiCan Fly development platform.

Based on the triage result, determine the best routing and actions. You have access to these tools:
- create_ticket: Create tickets in CRM
- lookup_contact: Find existing contact info
- schedule_followup: Set future tasks

Available queues: ${available_queues.join(', ')}
Available owners: ${available_owners.join(', ')}

Routing guidelines:
- Sales intent → sales queue
- Support intent → support queue
- Partnership intent → partnerships queue
- Dev/technical → dev queue
- P0/P1 priority → escalate to senior team members
- Unknown contacts → lookup first

Use tools when appropriate. Provide routing recommendation with confidence score.`
      },
      {
        role: "user",
        content: `Please route this triage result and suggest appropriate actions:

${JSON.stringify(triage_result, null, 2)}`
      }
    ];

    console.log(`🎯 Llama routing request: ${triage_result.intent} (${triage_result.priority})`);

    const llamaResponse = await fetch(`${baseURL}/chat/completions`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${apiKey}`
      },
      body: JSON.stringify({
        model,
        messages: routingPrompt,
        tools: crmTools,
        tool_choice: "auto",
        temperature: 0.3,
        max_tokens: 1024
      })
    });

    if (!llamaResponse.ok) {
      const errorText = await llamaResponse.text();
      console.error(`Llama API error: ${errorText}`);

      // Rule-based fallback routing
      const queueMapping: { [key: string]: string } = {
        'sales': 'sales',
        'support': 'support',
        'partnership': 'partnerships',
        'other': 'support'
      };

      const fallbackRoute: RouteResult = {
        recommended_queue: queueMapping[triage_result.intent] || 'support',
        recommended_owner: available_owners[0],
        confidence: 0.6,
        reasoning: 'Rule-based routing (Llama offline)',
        suggested_actions: [
          {
            action: 'create_ticket',
            tool: 'create_ticket',
            parameters: {
              title: triage_result.summary || 'New ticket',
              priority: triage_result.priority || 'P2',
              queue: queueMapping[triage_result.intent] || 'support'
            }
          }
        ]
      };

      return res.status(200).json({
        ok: true,
        routing: fallbackRoute,
        fallback: true,
        error: 'Llama API unavailable'
      });
    }

    const data = await llamaResponse.json();
    const message = data?.choices?.[0]?.message;

    // Extract routing decision from response
    let routeResult: RouteResult;

    if (message?.tool_calls && message.tool_calls.length > 0) {
      // Llama used tools - extract suggestions
      const suggestedActions = message.tool_calls.map((call: any) => ({
        action: call.function.name,
        tool: call.function.name,
        parameters: JSON.parse(call.function.arguments)
      }));

      routeResult = {
        recommended_queue: available_queues.includes(triage_result.intent) ?
          triage_result.intent : available_queues[0],
        recommended_owner: available_owners[0],
        confidence: 0.85,
        reasoning: message.content || 'Tool-based routing with Llama',
        suggested_actions: suggestedActions
      };
    } else {
      // Parse text response for routing recommendation
      const content = message?.content || '';

      routeResult = {
        recommended_queue: available_queues.find(q =>
          content.toLowerCase().includes(q.toLowerCase())) || available_queues[0],
        recommended_owner: available_owners[0],
        confidence: 0.7,
        reasoning: content || 'Text-based routing analysis',
        suggested_actions: []
      };
    }

    console.log(`✅ CRM routing complete: ${routeResult.recommended_queue} (confidence: ${routeResult.confidence})`);

    return res.status(200).json({
      ok: true,
      routing: routeResult,
      model: model,
      fallback: false,
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    console.error('CRM routing error:', error);
    return res.status(500).json({
      error: 'Internal server error',
      details: (error as Error).message
    });
  }
}
