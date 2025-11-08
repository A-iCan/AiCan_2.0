/**
 * Structured Output JSON Schema for Gemini Story Planning
 * Ensures deterministic, parseable responses
 */

import { Type } from '@google/genai';

export const storyPlanSchema = {
  type: Type.OBJECT,
  properties: {
    title: {
      type: Type.STRING,
      description: 'Story title, engaging and age-appropriate'
    },
    author: {
      type: Type.STRING,
      description: 'Author name or "Gemini"'
    },
    theme_keywords: {
      type: Type.ARRAY,
      items: { type: Type.STRING },
      minItems: 5,
      maxItems: 10,
      description: 'Theme keywords for categorization'
    },
    reading_level: {
      type: Type.STRING,
      enum: ['preK', 'K', 'grade1', 'grade2'],
      description: 'Target reading level'
    },
    pages: {
      type: Type.ARRAY,
      minItems: 6,
      maxItems: 16,
      items: {
        type: Type.OBJECT,
        properties: {
          id: {
            type: Type.STRING,
            description: 'Unique page identifier (e.g., "1", "2")'
          },
          text: {
            type: Type.STRING,
            description: '1-2 short sentences for on-screen display (max 35 words)'
          },
          image_prompt: {
            type: Type.STRING,
            description: 'Detailed visual prompt: characters, scene, lighting, composition, style'
          },
          audio_ssml: {
            type: Type.STRING,
            description: 'SSML narration for TTS (speakable, with breaks)'
          },
          durationSec: {
            type: Type.NUMBER,
            description: 'Estimated slide duration in seconds (based on narration length)'
          },
          safety_notes: {
            type: Type.ARRAY,
            items: { type: Type.STRING },
            description: 'Any safety concerns or sensitive content notes'
          }
        },
        required: ['id', 'text', 'image_prompt', 'audio_ssml', 'durationSec']
      }
    }
  },
  required: ['title', 'pages', 'reading_level', 'theme_keywords']
} as const;
