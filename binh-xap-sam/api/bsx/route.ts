import { z, ZodError } from "zod";

// Vercel serverless function handler types
type VercelRequest = {
  method?: string;
  body?: unknown;
  headers?: Record<string, string | string[]>;
};

type VercelResponse = {
  status: (code: number) => VercelResponse;
  json: (data: unknown) => VercelResponse;
};

const HandSchema = z.object({
  cards: z.array(z.string()).min(3),
  manualCards: z.array(z.string()).optional().default([]),
  variant: z.enum(["13", "16", "17"]).default("13"),
});

type Variant = "13" | "16" | "17";
type Card = string;
const VALID = /^[2-9TJQKA][CDHS]$/i;

const normalize = (cards: Card[]) =>
  cards.map(c => c.toUpperCase()).filter(c => VALID.test(c));

function arrange(cards: Card[], variant: Variant, manual: Card[]) {
  const dedup = Array.from(new Set([...(manual ?? []), ...cards]));
  const sorted = normalize(dedup);
  if (variant === "13") return { top: sorted.slice(0,3), middle: sorted.slice(3,8), bottom: sorted.slice(8,13) };
  if (variant === "17") return { top: sorted.slice(0,3), middle: sorted.slice(3,8), bottom: sorted.slice(8,13), extra: sorted.slice(13,17) };
  return { top: sorted.slice(0,3), middle: sorted.slice(3,8), bottom: sorted.slice(8,13), extra: sorted.slice(13,16) };
}

export default async function handler(req: VercelRequest, res: VercelResponse) {
  try {
    // Only accept POST requests
    if (req.method !== 'POST') {
      return res.status(405).json({ ok: false, error: "method_not_allowed" });
    }

    const body = req.body ?? {};
    const { cards, manualCards, variant } = HandSchema.parse(body);
    const arrangement = arrange(cards, variant, manualCards ?? []);
    return res.status(200).json({ ok: true, arrangement });
  } catch (err) {
    if (err instanceof ZodError) {
      return res.status(400).json({ ok: false, error: "invalid_request", issues: err.issues });
    }
    return res.status(500).json({ ok: false, error: "internal_error" });
  }
}
