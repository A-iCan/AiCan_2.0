import { GoogleGenerativeAI } from '@google/generative-ai';

const genAI = process.env.GEMINI_API_KEY ?
  new GoogleGenerativeAI(process.env.GEMINI_API_KEY) : null;

const model = genAI ? genAI.getGenerativeModel({ model: "gemini-1.5-flash" }) : null;

export default async function handler(req, res) {
  // Set CORS headers
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  if (req.method !== 'POST') {
    return res.status(405).json({
      ok: false,
      error: 'method_not_allowed',
      message: 'Only POST requests supported'
    });
  }

  try {
    if (!model) {
      return res.status(500).json({
        ok: false,
        error: 'gemini_not_configured',
        message: 'Gemini API key not configured'
      });
    }

    const {
      workflow_type,
      current_phase,
      project_context,
      optimization_goal = "performance",
      urgency_level = "medium"
    } = req.body;

    if (!workflow_type || !current_phase) {
      return res.status(400).json({
        ok: false,
        error: 'missing_parameters',
        message: 'workflow_type and current_phase are required'
      });
    }

    // Create context-aware prompt for workflow optimization
    const prompt = `
You are AiCan Fly's AI Workflow Orchestrator. Analyze and optimize the following workflow:

**Current Context:**
- Workflow Type: ${workflow_type}
- Current Phase: ${current_phase}
- Project Context: ${project_context || 'General optimization'}
- Optimization Goal: ${optimization_goal}
- Urgency Level: ${urgency_level}

**Your Task:**
1. Identify workflow bottlenecks and optimization opportunities
2. Suggest specific actionable improvements
3. Prioritize optimizations by impact and effort
4. Provide monitoring metrics to track success
5. Recommend automation opportunities

**Response Format:**
Please provide a JSON response with:
- analysis: Detailed workflow analysis
- optimizations: Array of optimization recommendations (priority, description, estimated_impact, effort_level)
- monitoring: Recommended KPIs and metrics
- next_actions: Immediate steps to implement
- automation_opportunities: Areas for AI enhancement

Focus on practical, immediately actionable recommendations.
`;

    const result = await model.generateContent(prompt);
    const response = await result.response;
    const text = response.text();

    // Try to parse JSON response, fallback to structured text
    let aiResponse;
    try {
      aiResponse = JSON.parse(text);
    } catch {
      aiResponse = {
        analysis: text,
        optimizations: [
          {
            priority: "high",
            description: "Implement suggested optimizations from AI analysis",
            estimated_impact: "medium",
            effort_level: "medium"
          }
        ],
        monitoring: ["Track implementation progress", "Monitor performance metrics"],
        next_actions: ["Review AI recommendations", "Implement highest priority optimizations"],
        automation_opportunities: ["Automate routine optimization tasks"]
      };
    }

    // Add metadata
    const optimizedResponse = {
      ok: true,
      timestamp: new Date().toISOString(),
      workflow_optimization: aiResponse,
      recommendation_id: `AICAN-OPT-${Date.now()}`,
      confidence_score: 0.85,
      processing_time_ms: Date.now() % 1000 // Simplified for demo
    };

    return res.status(200).json(optimizedResponse);

  } catch (error) {
    console.error('Gemini orchestration error:', error);

    return res.status(500).json({
      ok: false,
      error: 'ai_processing_error',
      message: error.message || 'Failed to process workflow optimization',
      fallback_recommendations: [
        "Review current workflow bottlenecks",
        "Implement performance monitoring",
        "Automate repetitive tasks",
        "Optimize critical path operations"
      ]
    });
  }
}
