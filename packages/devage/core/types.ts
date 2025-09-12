import { z } from 'zod';

export const Task = z.object({ 
  id: z.string().uuid().optional(), 
  title: z.string(), 
  phase: z.enum([
    'capture',
    'enrich', 
    'research',
    'triage',
    'analyze',
    'plan',
    'build',
    'orchestrate',
    'monitor',
    'publish'
  ]).optional(), 
  payload: z.record(z.any()).default({}) 
});

export type Task = z.infer<typeof Task>;
export type AgentResult = { ok: boolean; data?: any; error?: string; };