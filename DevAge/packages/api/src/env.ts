import { z } from 'zod';

const envSchema = z.object({
  PORT: z.coerce.number().int().positive().default(8080),
  NODE_ENV: z.enum(['development', 'production', 'test']).default('development'),
  ALLOWED_ORIGIN: z.string().default('*'),
  GEMINI_API_KEY: z.string().optional(),
});

export const ENV = envSchema.parse(process.env);
