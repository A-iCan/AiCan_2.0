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
        response: `Mock AI response for: ${prompt}`,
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
      response: `Mock AI response for: ${prompt}`,
      model: model
    };
  }
};

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed', allowed_methods: ['POST'] });
  }

  try {
    const { prompt, context, temperature = 0.7, complexity = 'routine' } = req.body;

    if (!prompt) {
      return res.status(400).json({
        error: 'Missing required field: prompt',
        example: { prompt: "Generate app idea for travel booking", context: "mobile app", temperature: 0.7, complexity: "routine" }
      });
    }

    const config = getGeminiConfig();

    // Choose model based on complexity
    const selectedModel = complexity === 'complex' ? config.reasoningModel : config.fastModel;

    // Enhanced prompt for idea generation
    const enhancedPrompt = `Generate a creative and practical app idea based on: "${prompt}"

Context: ${context || 'general'}
Focus on: User needs, technical feasibility, and market potential
Format: Provide a concise title, description, and key features

Idea:`;

    // Call Gemini API
    const geminiResult = await callGeminiAPI(enhancedPrompt, selectedModel, temperature);

    const response = {
      success: true,
      endpoint: 'idea',
      data: {
        idea: geminiResult.response,
        context: context || 'general',
        confidence: geminiResult.mock ? 0.5 : 0.9,
        generated_at: new Date().toISOString(),
        parameters: {
          temperature,
          model: selectedModel,
          complexity,
          mock: geminiResult.mock
        },
        usage: geminiResult.usage
      }
    };

    console.log(`💡 LLM Idea request processed: ${prompt} (${selectedModel})`);
    res.status(200).json(response);
  } catch (error) {
    console.error('Error in /api/llm/idea:', error);
    res.status(500).json({ error: 'Internal server error', details: (error as Error).message });
  }
}
