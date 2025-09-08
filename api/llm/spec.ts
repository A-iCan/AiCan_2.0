import { VercelRequest, VercelResponse } from '@vercel/node';

interface GeminiConfig {
  apiKey: string;
  defaultModel: string;
  fastModel: string;
  reasoningModel: string;
}

const getGeminiConfig = (): GeminiConfig => ({
  apiKey: process.env.GEMINI_API_KEY || '',
  defaultModel: 'gemini-1.5-flash',
  fastModel: 'gemini-1.5-flash-8b',
  reasoningModel: 'gemini-1.5-pro'
});

const callGeminiAPI = async (prompt: string, model: string, temperature: number = 0.7): Promise<any> => {
  const config = getGeminiConfig();

  if (!config.apiKey) {
    throw new Error('Gemini API key not configured');
  }

  const apiUrl = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${config.apiKey}`;

  try {
    const response = await fetch(apiUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        contents: [{
          parts: [{ text: prompt }]
        }],
        generationConfig: {
          temperature: temperature,
          topK: 1,
          topP: 1,
          maxOutputTokens: 2048,
        }
      })
    });

    if (!response.ok) {
      console.warn(`Gemini API error ${response.status}, falling back to mock response`);
      return {
        mock: true,
        response: `Mock AI specification for: ${prompt}`,
        model: model
      };
    }

    const data = await response.json();
    return {
      mock: false,
      response: data.candidates?.[0]?.content?.parts?.[0]?.text || 'No response generated',
      model: model,
      usage: data.usageMetadata
    };
  } catch (error) {
    console.warn(`Gemini API call failed: ${error}, falling back to mock`);
    return {
      mock: true,
      response: `Mock AI specification for: ${prompt}`,
      model: model
    };
  }
};

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed', allowed_methods: ['POST'] });
  }

  try {
    const { idea, requirements, format = 'json', complexity = 'medium' } = req.body;

    if (!idea) {
      return res.status(400).json({
        error: 'Missing required field: idea',
        example: { idea: "Flight booking app with arrival-time search", requirements: ["layover optimization", "price comparison"], format: "json", complexity: "complex" }
      });
    }

    const config = getGeminiConfig();

    // Use reasoning model for complex specs, especially arrival-time/layover logic
    const selectedModel = complexity === 'complex' || idea.toLowerCase().includes('arrival') ||
                          idea.toLowerCase().includes('layover') || idea.toLowerCase().includes('flight') ?
                          config.reasoningModel : config.defaultModel;

    // Enhanced prompt for specification generation
    const enhancedPrompt = `Create a detailed technical specification for: "${idea}"

Requirements: ${requirements ? requirements.join(', ') : 'Standard web application features'}

Please provide a comprehensive specification including:
1. Architecture overview
2. Core features and user stories
3. Technical stack recommendations
4. API endpoints and data models
5. Implementation timeline
6. Complexity assessment
7. Risk factors and mitigation strategies

${idea.toLowerCase().includes('arrival') || idea.toLowerCase().includes('flight') ?
`Special focus on:
- Arrival-time optimization algorithms
- Multi-leg flight combination logic
- Real-time pricing and availability
- Layover time calculations
- Virtual interlining capabilities` : ''}

Format as structured JSON with clear sections.

Specification:`;

    // Call Gemini API for specification generation
    const geminiResult = await callGeminiAPI(enhancedPrompt, selectedModel, 0.3);

    // Parse the specification or provide structured fallback
    let specification;
    try {
      if (format === 'json' && !geminiResult.mock) {
        specification = JSON.parse(geminiResult.response);
      } else {
        throw new Error('Use structured fallback');
      }
    } catch {
      specification = {
        title: `Technical Specification: ${idea}`,
        requirements: requirements || [],
        architecture: idea.toLowerCase().includes('flight') ? 'microservices with real-time data' : 'standard web architecture',
        tech_stack: [
          'Next.js', 'TypeScript', 'Vercel',
          idea.toLowerCase().includes('flight') ? 'Flight APIs (Amadeus/Duffel)' : 'Standard APIs',
          'Gemini AI', 'Database'
        ],
        core_features: requirements || ['User authentication', 'Data management', 'Responsive UI'],
        estimated_complexity: complexity,
        timeline: complexity === 'complex' ? '4-6 weeks' : '2-3 weeks',
        special_considerations: idea.toLowerCase().includes('arrival') ? [
          'Arrival-time optimization algorithms',
          'Multi-provider flight search integration',
          'Real-time price monitoring',
          'Layover calculation logic'
        ] : []
      };
    }

    const response = {
      success: true,
      endpoint: 'spec',
      data: {
        specification: specification,
        raw_response: geminiResult.mock ? undefined : geminiResult.response,
        format: format,
        generated_at: new Date().toISOString(),
        parameters: {
          model: selectedModel,
          complexity,
          mock: geminiResult.mock
        },
        usage: geminiResult.usage
      }
    };

    console.log(`📋 LLM Spec request processed: ${idea} (${selectedModel})`);
    res.status(200).json(response);
  } catch (error) {
    console.error('Error in /api/llm/spec:', error);
    res.status(500).json({ error: 'Internal server error', details: (error as Error).message });
  }
}
