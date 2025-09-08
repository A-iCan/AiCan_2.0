import { VercelRequest, VercelResponse } from '@vercel/node';

// CRM Dashboard - Complete workflow demonstration
interface CRMWorkflowRequest {
  message: string;
  sender?: {
    name?: string;
    email?: string;
    phone?: string;
  };
  locale?: string;
  include_safety?: boolean;
}

interface CRMWorkflowResult {
  triage: any;
  routing: any;
  safety_check?: any;
  workflow_steps: string[];
  status: 'completed' | 'partial' | 'error';
  processing_time_ms: number;
}

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (req.method !== 'POST') {
    return res.status(405).json({
      error: 'Method not allowed',
      allowed_methods: ['POST'],
      description: 'Complete CRM workflow: triage → safety → routing'
    });
  }

  const startTime = Date.now();

  try {
    const {
      message,
      sender = {},
      locale = 'en',
      include_safety = true
    }: CRMWorkflowRequest = req.body;

    if (!message) {
      return res.status(400).json({
        error: 'Missing required field: message',
        example: {
          message: "Hi, I'm interested in partnering with AiCan Fly for travel affiliate marketing.",
          sender: { name: "John Doe", email: "john@example.com" },
          locale: "en",
          include_safety: true
        }
      });
    }

    const workflowSteps: string[] = [];
    let triageResult: any;
    let routingResult: any;
    let safetyResult: any;

    try {
      // Step 1: CRM Triage
      workflowSteps.push('Starting CRM triage classification');
      const triageResponse = await fetch(`${req.headers.host ? `https://${req.headers.host}` : 'http://localhost:3000'}/api/crm/triage`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: message,
          locale: locale
        })
      });

      if (triageResponse.ok) {
        const triageData = await triageResponse.json();
        triageResult = triageData.triage;
        workflowSteps.push(`Triage completed: ${triageResult.intent} (${triageResult.priority})`);
      } else {
        workflowSteps.push('Triage failed - using fallback classification');
        triageResult = {
          intent: 'other',
          priority: 'P2',
          summary: 'Auto-classified - manual review needed',
          contact: sender
        };
      }

      // Step 2: Safety Check (if requested)
      if (include_safety) {
        workflowSteps.push('Running safety classification');
        const safetyResponse = await fetch(`${req.headers.host ? `https://${req.headers.host}` : 'http://localhost:3000'}/api/crm/guard`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            content: message,
            type: 'prompt'
          })
        });

        if (safetyResponse.ok) {
          const safetyData = await safetyResponse.json();
          safetyResult = safetyData.guard_result;
          workflowSteps.push(`Safety check: ${safetyResult.classification} (${safetyResult.categories_violated.length} violations)`);
        } else {
          workflowSteps.push('Safety check failed - assuming safe content');
          safetyResult = { safe: true, classification: 'safe', confidence: 0.5 };
        }
      }

      // Step 3: Routing (only if content is safe)
      if (!include_safety || safetyResult.safe) {
        workflowSteps.push('Determining optimal routing');
        const routingResponse = await fetch(`${req.headers.host ? `https://${req.headers.host}` : 'http://localhost:3000'}/api/crm/route`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            triage_result: triageResult,
            available_queues: ['support', 'sales', 'partnerships', 'dev'],
            available_owners: ['auto-assign', 'team-lead']
          })
        });

        if (routingResponse.ok) {
          const routingData = await routingResponse.json();
          routingResult = routingData.routing;
          workflowSteps.push(`Routing complete: ${routingResult.recommended_queue} queue`);
        } else {
          workflowSteps.push('Routing failed - using default assignment');
          routingResult = {
            recommended_queue: 'support',
            recommended_owner: 'auto-assign',
            confidence: 0.5,
            reasoning: 'Fallback routing'
          };
        }
      } else {
        workflowSteps.push('Routing skipped - unsafe content detected');
        routingResult = {
          recommended_queue: 'safety-review',
          recommended_owner: 'safety-team',
          confidence: 0.9,
          reasoning: 'Content flagged by safety filter'
        };
      }

    } catch (workflowError) {
      workflowSteps.push(`Workflow error: ${workflowError}`);
    }

    const processingTime = Date.now() - startTime;

    const result: CRMWorkflowResult = {
      triage: triageResult,
      routing: routingResult,
      safety_check: safetyResult,
      workflow_steps: workflowSteps,
      status: triageResult && routingResult ? 'completed' : 'partial',
      processing_time_ms: processingTime
    };

    console.log(`🔄 CRM workflow complete in ${processingTime}ms: ${result.status}`);

    // Enhanced response with actionable insights
    return res.status(200).json({
      ok: true,
      workflow: result,
      summary: {
        message_preview: message.substring(0, 100) + (message.length > 100 ? '...' : ''),
        recommended_action: result.routing?.recommended_queue || 'manual-review',
        priority_level: result.triage?.priority || 'P2',
        safety_status: result.safety_check?.classification || 'not-checked',
        estimated_response_time: result.triage?.priority === 'P0' ? '< 1 hour' :
                                 result.triage?.priority === 'P1' ? '< 4 hours' :
                                 result.triage?.priority === 'P2' ? '< 24 hours' : '< 3 days'
      },
      dev_platform: {
        llama_model: process.env.LLM_MODEL || 'llama3.1:8b',
        environment: 'development',
        endpoints_used: [
          '/api/crm/triage',
          include_safety ? '/api/crm/guard' : null,
          '/api/crm/route'
        ].filter(Boolean)
      },
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    const processingTime = Date.now() - startTime;
    console.error('CRM dashboard error:', error);

    return res.status(500).json({
      ok: false,
      error: 'CRM workflow failed',
      details: (error as Error).message,
      processing_time_ms: processingTime,
      timestamp: new Date().toISOString()
    });
  }
}
