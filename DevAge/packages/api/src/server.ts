import express from 'express';
import cors from 'cors';
import { z } from 'zod';
import rateLimit from 'express-rate-limit';
import Piscina from 'piscina';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import { parse13 } from '@bxz/engine/cards';
import { scoreHeadsUp } from '@bxz/engine/score';
import { estimateEV } from '@bxz/engine/ev';
import { loadProfile } from '@bxz/engine/config';
import { Arrangement, Card } from '@bxz/engine/types';
import { GoogleGenerativeAI } from '@google/generative-ai';

const app = express();

// Security: Rate limiting (P1 Gap fix)
const limiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 100, // Limit each IP to 100 requests per windowMs
  message: 'Too many requests from this IP, please try again later.'
});
app.use(limiter);

// Security: CORS configuration (P1 Gap fix)
const allowedOrigins = process.env.ALLOWED_ORIGINS?.split(',') || ['http://localhost:3000'];
const isDevelopment = process.env.NODE_ENV !== 'production';
app.use(cors({
  origin: (origin, callback) => {
    // In development, allow requests without origin (e.g., Postman, curl)
    // In production, require origin header
    if (!origin) {
      if (isDevelopment) {
        callback(null, true);
      } else {
        callback(new Error('CORS: Origin header required in production'));
      }
      return;
    }
    if (allowedOrigins.includes(origin)) {
      callback(null, true);
    } else {
      callback(new Error('Not allowed by CORS'));
    }
  },
  credentials: true
}));

app.use(express.json());

// Initialize worker thread pool for async enumeration (BUG-PERF-01 fix)
const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
// Use absolute path to worker file (will be worker.js after compilation)
const workerPath = join(__dirname, 'worker.js');
const workerPool = new Piscina({
  filename: workerPath,
  maxThreads: 4, // Adjust based on CPU cores
  minThreads: 2
});

// Validation schemas
  // Normalize profile name (remove .json extension if present)
  const normalizedName = profileName.endsWith('.json') ? profileName.slice(0, -5) : profileName;
  
  // Cycle detection
  if (visited.has(normalizedName)) {
    console.warn(`Circular extends detected for profile: ${normalizedName}`);
    return ClosedFaceBaseline;
  }
  visited.add(normalizedName);
  
  try {
    const profilePath = join(process.cwd(), 'packages/engine/src/profiles', `${normalizedName}.json`);
    const data = JSON.parse(readFileSync(profilePath, 'utf-8'));
    
    // Load base profile first if extends is specified
    let baseProfile: typeof ClosedFaceBaseline = ClosedFaceBaseline;
    if (data.extends) {
      // Normalize extends name
      const extendsName = data.extends.endsWith('.json') ? data.extends.slice(0, -5) : data.extends;
      baseProfile = loadProfile(extendsName, visited); // Pass same visited set for cycle detection
    }
    
    // Start with base profile (or baseline if no extends)
    let profile: typeof ClosedFaceBaseline = {
      perHandPoint: data.perHandPoint ?? baseProfile.perHandPoint,
      scoopBonus: data.scoopBonus ?? baseProfile.scoopBonus,
      royaltiesOnFoul: data.royaltiesOnFoul ?? baseProfile.royaltiesOnFoul,
      backRoyalty: baseProfile.backRoyalty,
      midRoyalty: baseProfile.midRoyalty,
      frontRoyaltyPair: baseProfile.frontRoyaltyPair,
      frontRoyaltyTrips: baseProfile.frontRoyaltyTrips,
      specials: baseProfile.specials ?? []
    };
    
    // Convert royalty objects to functions (override base if provided in current profile)
    if (data.backRoyalty && typeof data.backRoyalty === 'object') {
      const royaltyMap = data.backRoyalty as Record<string, number>;
      profile.backRoyalty = (k: FiveKind) => royaltyMap[k] ?? 0;
    }
    
    if (data.midRoyalty && typeof data.midRoyalty === 'object') {
      const royaltyMap = data.midRoyalty as Record<string, number>;
      profile.midRoyalty = (k: FiveKind) => royaltyMap[k] ?? 0;
    }
    
    if (data.frontRoyaltyPair && typeof data.frontRoyaltyPair === 'object') {
      const royaltyMap = data.frontRoyaltyPair as Record<string, number>;
      profile.frontRoyaltyPair = (r: Rank) => royaltyMap[String(r)] ?? 0;
    }
    
    if (data.frontRoyaltyTrips && typeof data.frontRoyaltyTrips === 'object') {
      const royaltyMap = data.frontRoyaltyTrips as Record<string, number>;
      profile.frontRoyaltyTrips = (r: Rank) => royaltyMap[String(r)] ?? 0;
    }
    
    // Handle specials if provided (override base specials)
    if (data.specials && Array.isArray(data.specials)) {
      profile.specials = data.specials;
    }
    
    return profile;
  } catch (error) {
    console.error(`Error loading profile ${normalizedName}:`, error);
    return ClosedFaceBaseline;
  }
}

// Validation schemas
const AnalyzeSchema = z.object({
  cards: z.array(z.string().regex(/^[2-9TJQKA][CDHS]$/i)).length(13),
  beam: z.object({
    backTopK: z.number().int().positive().optional(),
    middleTopK: z.number().int().positive().optional()
  }).optional()
});

const ScoreSchema = z.object({
  mine: z.object({
    back: z.array(z.any()).length(5),
    middle: z.array(z.any()).length(5),
    front: z.array(z.any()).length(3)
  }),
  opp: z.object({
    back: z.array(z.any()).length(5),
    middle: z.array(z.any()).length(5),
    front: z.array(z.any()).length(3)
  }),
  profile: z.string().optional()
});

const EVSchema = z.object({
  mine: z.object({
    back: z.array(z.any()).length(5),
    middle: z.array(z.any()).length(5),
    front: z.array(z.any()).length(3)
  }),
  samples: z.number().int().positive().max(10000).optional(),
  profile: z.string().optional()
});

// Error handling middleware (must be after all routes)
app.use((err: any, req: express.Request, res: express.Response, next: express.NextFunction) => {
  console.error('Error:', err);
  res.status(500).json({ error: 'INTERNAL_ERROR', message: err.message });
});

app.post('/analyze', async (req, res) => {
  try {
    const validated = AnalyzeSchema.parse(req.body);
    const { cards, beam } = validated;
    
    const parsed = parse13(cards);
    
    // BUG-PERF-01 FIX: Execute enumeration in worker thread pool to prevent blocking event loop
    const result = await workerPool.run({ cards: parsed, beam: beam ?? { backTopK: 80, middleTopK: 80 } });
    
    res.json(result);
  } catch (err) {
    if (err instanceof z.ZodError) {
      return res.status(400).json({ error: 'VALIDATION_ERROR', details: err.errors });
    }
    if (err instanceof Error && err.message === 'NO_LEGAL_ARRANGEMENTS') {
      return res.status(400).json({ error: 'NO_LEGAL_ARRANGEMENTS', message: 'No legal arrangements found for this hand' });
    }
    throw err;
  }
});

app.post('/score', (req, res) => {
  try {
    const validated = ScoreSchema.parse(req.body);
    const { mine, opp, profile } = validated;
    
    const rules = loadProfile(profile);
    const result = scoreHeadsUp(mine as Arrangement, opp as Arrangement, rules);
    res.json(result);
  } catch (err) {
    if (err instanceof z.ZodError) {
      return res.status(400).json({ error: 'VALIDATION_ERROR', details: err.errors });
    }
    throw err;
  }
});

app.post('/ev', (req, res) => {
  try {
    const validated = EVSchema.parse(req.body);
    const { mine, samples = 1000, profile } = validated;
    
    const rules = loadProfile(profile);
    
    // Generate full deck
    const suits: Array<'C'|'D'|'H'|'S'> = ['C', 'D', 'H', 'S'];
    const ranks: number[] = [2,3,4,5,6,7,8,9,10,11,12,13,14];
    const all52: Card[] = [];
    for (const r of ranks) {
      for (const s of suits) {
        all52.push({ r: r as any, s });
      }
    }
    
    // Get my cards (create a copy to avoid mutation)
    const myCards: Card[] = [...mine.back, ...mine.middle, ...mine.front];
    
    // GAP-003 FIX: Pre-calculate deckMinus once (optimization)
    const deckMinusMine = all52.filter(c => {
      return !myCards.some(mc => mc.r === c.r && mc.s === c.s);
    });
    
    // Generate random opponent samples
    const oppSamples: Card[][] = [];
    for (let i = 0; i < samples; i++) {
      const deck = [...deckMinusMine]; // Use pre-calculated deck
      const opp13: Card[] = [];
      // Randomly select 13 cards
      for (let j = 0; j < 13; j++) {
        const idx = Math.floor(Math.random() * deck.length);
        opp13.push(deck.splice(idx, 1)[0]);
      }
      oppSamples.push(opp13);
    }
    
    const evResult = estimateEV(mine as Arrangement, rules, oppSamples, all52);
    res.json(evResult);
  } catch (err) {
    if (err instanceof z.ZodError) {
      return res.status(400).json({ error: 'VALIDATION_ERROR', details: err.errors });
    }
    throw err;
  }
});

// Explanation endpoint (server-side, secure API key)
const ExplainSchema = z.object({
  arrangement: z.object({
    back: z.array(z.any()).length(5),
    middle: z.array(z.any()).length(5),
    front: z.array(z.any()).length(3)
  }),
  ev: z.object({
    mean: z.number(),
    sd: z.number(),
    n: z.number(),
    pScoop: z.number()
  }),
  candidateCount: z.number()
});

// Rate limiting for /explain endpoint (stricter than general limiter)
const explainLimiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 20, // Limit each IP to 20 requests per window
  message: 'Too many explanation requests from this IP, please try again later.'
});

// Size limit middleware (64KB max)
const MAX_EXPLAIN_BODY_SIZE = 64 * 1024; // 64KB

app.post('/explain', explainLimiter, (req, res, next) => {
  // Check content-type
  if (req.get('content-type')?.toLowerCase() !== 'application/json') {
    return res.status(415).json({ error: 'CONTENT_TYPE_ERROR', message: 'Content-Type must be application/json' });
  }

  // Check body size
  const contentLength = parseInt(req.get('content-length') || '0', 10);
  if (contentLength > MAX_EXPLAIN_BODY_SIZE) {
    return res.status(413).json({ error: 'PAYLOAD_TOO_LARGE', message: `Request body exceeds ${MAX_EXPLAIN_BODY_SIZE} bytes` });
  }

  next();
}, async (req, res) => {
  const startTime = Date.now();
  const requestId = `explain-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  
  try {
    const validated = ExplainSchema.parse(req.body);
    const { arrangement, ev, candidateCount } = validated;
    
    const apiKey = process.env.GEMINI_API_KEY;
    if (!apiKey) {
      // Fallback: return deterministic explanation without LLM
      return res.json({
        strategicAssessment: `Arrangement selected from ${candidateCount} candidates. EV: ${ev.mean.toFixed(2)} (±${ev.sd.toFixed(2)}). Scoop probability: ${(ev.pScoop * 100).toFixed(1)}%.`
      });
    }

    const genAI = new GoogleGenerativeAI(apiKey);
    const model = genAI.getGenerativeModel({ 
      model: 'gemini-1.5-pro-latest',
      generationConfig: {
        responseMimeType: 'application/json',
        responseSchema: {
          type: 'object',
          properties: {
            strategicAssessment: {
              type: 'string',
              description: 'A concise (2-3 sentences) strategic assessment explaining why this arrangement is optimal or what trade-offs it represents.'
            }
          },
          required: ['strategicAssessment']
        }
      }
    });

    // Format cards for prompt
    const formatCards = (cards: any[]): string => {
      const rankMap: Record<number, string> = {
        2: '2', 3: '3', 4: '4', 5: '5', 6: '6', 7: '7', 8: '8', 9: '9',
        10: 'T', 11: 'J', 12: 'Q', 13: 'K', 14: 'A'
      };
      return cards.map((c: any) => `${rankMap[c.r]}${c.s}`).join(', ');
    };

    const prompt = `
You are a world-class Binh Xap Xam (Closed-Face Chinese Poker) GTO Analyst (System 2).

Analyze the following arrangement and provide a strategic assessment.

**Arrangement:**
- Front (3 cards): ${formatCards(arrangement.front)}
- Middle (5 cards): ${formatCards(arrangement.middle)}
- Back (5 cards): ${formatCards(arrangement.back)}

**Quantitative Analysis:**
- Expected Value (EV): ${ev.mean.toFixed(2)} points (±${ev.sd.toFixed(2)})
- Scoop Probability: ${(ev.pScoop * 100).toFixed(1)}%
- Candidates Evaluated: ${candidateCount}

**Analysis Guidelines:**
1. Interpret the EV: Positive EV is good, negative is bad. Higher is better.
2. Scoop Equity: Higher scoop probability indicates stronger front/middle hands.
3. Strategic Trade-offs: Explain the balance between royalties and scoop potential.
4. Risk Assessment: Evaluate the risk/reward profile of this arrangement.

Provide a concise (2-3 sentences) strategic assessment explaining why this arrangement is optimal or what trade-offs it represents.
    `;

    const result = await model.generateContent(prompt);
    const response = await result.response;
    const jsonText = response.text();
    
    // Parse structured JSON response
    const parsed = JSON.parse(jsonText);
    
    // Sanitize: ensure no prompt/source leakage
    const sanitized = {
      strategicAssessment: String(parsed.strategicAssessment || '').substring(0, 1000) // Max length
    };

    const latency = Date.now() - startTime;
    const responseSize = JSON.stringify(sanitized).length;

    // Audit log (hashed user ID, timestamp, bytes in/out, latency)
    console.log(JSON.stringify({
      type: 'explain_request',
      request_id: requestId,
      timestamp: new Date().toISOString(),
      latency_ms: latency,
      bytes_in: JSON.stringify(req.body).length,
      bytes_out: responseSize,
      success: true
    }));

    res.json(sanitized);

  } catch (err) {
    const latency = Date.now() - startTime;
    
    // Audit log for errors
    console.error(JSON.stringify({
      type: 'explain_request',
      request_id: requestId,
      timestamp: new Date().toISOString(),
      latency_ms: latency,
      error: err instanceof Error ? err.message : String(err),
      success: false
    }));

    if (err instanceof z.ZodError) {
      return res.status(400).json({ error: 'VALIDATION_ERROR', details: err.errors });
    }
    
    // Fallback on LLM error (no source leakage)
    const validated = ExplainSchema.safeParse(req.body);
    if (validated.success) {
      const { ev, candidateCount } = validated.data;
      res.json({
        strategicAssessment: `Arrangement selected from ${candidateCount} candidates. EV: ${ev.mean.toFixed(2)} (±${ev.sd.toFixed(2)}). Scoop probability: ${(ev.pScoop * 100).toFixed(1)}%.`
      });
    } else {
      res.status(400).json({ error: 'INVALID_REQUEST', message: 'Invalid request format' });
    }
  }
});

app.listen(process.env.PORT||8080, ()=> console.log('BXZ API up'));

export default app; // Export for testing
