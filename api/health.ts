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

export default function handler(req: VercelRequest, res: VercelResponse) {
  const config = getGeminiConfig();

  res.status(200).json({
    ok: true,
    timestamp: new Date().toISOString(),
    service: 'aicanfly-vercel-functions',
    endpoints: ['/api/health', '/api/llm/idea', '/api/llm/spec'],
    gemini_config: {
      api_configured: !!config.apiKey,
      default_model: config.defaultModel,
      fast_model: config.fastModel,
      reasoning_model: config.reasoningModel
    },
    deployment: {
      platform: 'vercel',
      status: 'production-ready'
    }
  });
}
