import { GoogleGenerativeAI } from '@google/generative-ai';
import { ENV } from '../env.js';
import { logger } from '../logger.js';

let client: GoogleGenerativeAI | null = null;

export function getGemini() {
  if (!ENV.GEMINI_API_KEY) {
    logger.error("GEMINI_API_KEY is not configured.");
    return null;
  }
  if (!client) {
    client = new GoogleGenerativeAI(ENV.GEMINI_API_KEY);
  }
  return client;
}
