// Validation schemas
// Authority: Standard Operating Procedure v24.1

import { z } from "zod";

export const CardSchema = z.object({
  rank: z.enum(["2","3","4","5","6","7","8","9","T","J","Q","K","A"]),
  suit: z.enum(["S","H","D","C"])
});

export const AdviseRequestSchema = z.object({
  cards: z.array(CardSchema).length(13),
  options: z.object({
    top_k: z.number().int().min(1).max(10).default(3),
    ev_mode: z.enum(["none","pool"]).default("none"),
    ev_rollouts: z.number().int().min(1000).max(200000).default(50000)
  }).default({})
});

