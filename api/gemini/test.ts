import { VercelRequest, VercelResponse } from '@vercel/node';
import { GoogleGenerativeAI } from '@google/generative-ai';

// Gemini API Test Endpoint
export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (req.method !== 'POST') {
    return res.status(405).json({
      error: 'Method not allowed',
      allowed_methods: ['POST'],
      description: 'Test Gemini API integration'
    });
  }

  try {
    const { prompt = 'Hello, how are you?' } = req.body;

    const apiKey = process.env.GEMINI_API_KEY;
    const model = process.env.GEMINI_API_MODEL || 'gemini-2.0-flash-exp';

    if (!apiKey) {
      return res.status(500).json({
        ok: false,
        error: 'Gemini API key not configured',
        env_check: 'GEMINI_API_KEY missing'
      });
    }

    console.log(`🤖 Gemini test request: ${prompt.substring(0, 50)}...`);

    const genAI = new GoogleGenerativeAI(apiKey);
    const geminiModel = genAI.getGenerativeModel({ model });

    const result = await geminiModel.generateContent(prompt);
    const response = await result.response;
    const text = response.text();

    console.log(`✅ Gemini response generated: ${text.substring(0, 100)}...`);

    return res.status(200).json({
      ok: true,
      gemini: {
        model: model,
        prompt: prompt,
        response: text
      },
      config: {
        model_used: model,
        api_available: true
      },
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    console.error('Gemini API error:', error);

    return res.status(500).json({
      ok: false,
      error: 'Gemini API request failed',
      details: (error as Error).message,
      config: {
        api_key_present: !!process.env.GEMINI_API_KEY,
        model_config: process.env.GEMINI_API_MODEL || 'default'
      },
      timestamp: new Date().toISOString()
    });
  }
}
