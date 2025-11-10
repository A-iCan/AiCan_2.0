import express from 'express';
import cors from 'cors';
import { z } from 'zod';
import { parse13 } from '@bxz/engine/cards';
import { enumerateArrangements } from '@bxz/engine/enumerate';
import { isLegalArrangement } from '@bxz/engine/legality';
import { scoreHeadsUp } from '@bxz/engine/score';
import { estimateEV } from '@bxz/engine/ev';
import { ClosedFaceBaseline } from '@bxz/engine/royalties';
import { Arrangement, Card, Rules, FiveKind, Rank } from '@bxz/engine/types';
import { readFileSync, existsSync } from 'fs';
import { join } from 'path';

const app = express();
app.use(cors());
app.use(express.json());

// Profile loading with proper JSON parsing and merging
function loadProfile(profileName: string = 'closed-face'): Rules {
  try {
    const profilePath = join(process.cwd(), 'packages/engine/src/profiles', `${profileName}.json`);
    if (!existsSync(profilePath)) {
      console.warn(`Profile ${profileName} not found, using baseline`);
      return ClosedFaceBaseline;
    }
    
    const data = JSON.parse(readFileSync(profilePath, 'utf-8'));
    
    // Handle "extends" field (e.g., xap-xam-vn.json extends closed-face.json)
    let baseData = data;
    if (data.extends) {
      const basePath = join(process.cwd(), 'packages/engine/src/profiles', data.extends);
      if (existsSync(basePath)) {
        const baseJson = JSON.parse(readFileSync(basePath, 'utf-8'));
        baseData = { ...baseJson, ...data }; // Merge: data overrides baseJson
      }
    }
    
    // Convert JSON royalty objects to functions
    const backRoyaltyMap: Record<string, number> = baseData.backRoyalty || {};
    const midRoyaltyMap: Record<string, number> = baseData.midRoyalty || {};
    const frontPairMap: Record<string, number> = baseData.frontRoyaltyPair || {};
    const frontTripsMap: Record<string, number> = baseData.frontRoyaltyTrips || {};
    
    // Build Rules object
    const rules: Rules = {
      perHandPoint: baseData.perHandPoint ?? ClosedFaceBaseline.perHandPoint,
      scoopBonus: baseData.scoopBonus ?? ClosedFaceBaseline.scoopBonus,
      royaltiesOnFoul: baseData.royaltiesOnFoul ?? ClosedFaceBaseline.royaltiesOnFoul,
      backRoyalty: (k: FiveKind, key: number[]) => backRoyaltyMap[k] ?? ClosedFaceBaseline.backRoyalty(k, key),
      midRoyalty: (k: FiveKind, key: number[]) => midRoyaltyMap[k] ?? ClosedFaceBaseline.midRoyalty(k, key),
      frontRoyaltyPair: (r: Rank) => {
        const rankStr = r.toString();
        return frontPairMap[rankStr] ?? ClosedFaceBaseline.frontRoyaltyPair(r);
      },
      frontRoyaltyTrips: (r: Rank) => {
        const rankStr = r.toString();
        return frontTripsMap[rankStr] ?? ClosedFaceBaseline.frontRoyaltyTrips(r);
      },
      specials: baseData.specials ?? ClosedFaceBaseline.specials
    };
    
    return rules;
  } catch (err) {
    console.error(`Error loading profile ${profileName}:`, err);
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

// Routes (error middleware must be after routes)

app.post('/analyze', (req, res) => {
  try {
    const validated = AnalyzeSchema.parse(req.body);
    const { cards, beam } = validated;
    
    const parsed = parse13(cards);
    const cands = enumerateArrangements(parsed, beam ?? { backTopK: 80, middleTopK: 80 });
    
    if (cands.length === 0) {
      return res.status(400).json({ error: 'NO_LEGAL_ARRANGEMENTS', message: 'No legal arrangements found for this hand' });
    }
    
    // Select best by simple royalty+row strength proxy against a neutral policy (no opponent) OR defer to /ev
    // Here: pick the lexicographically strongest (Back, Middle, Front) as baseline
    const best = cands[0];
    res.json({ count: cands.length, best, legal: isLegalArrangement(best) });
  } catch (err) {
    if (err instanceof z.ZodError) {
      return res.status(400).json({ error: 'VALIDATION_ERROR', details: err.errors });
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
    
    // Generate random opponent samples
    const oppSamples: Card[][] = [];
    for (let i = 0; i < samples; i++) {
      const deck = [...all52];
      const opp13: Card[] = [];
      // Remove my cards from deck (create a working copy)
      const myCardsCopy = [...myCards];
      const deckMinusMine = deck.filter(c => {
        const idx = myCardsCopy.findIndex(mc => mc.r === c.r && mc.s === c.s);
        if (idx >= 0) {
          myCardsCopy.splice(idx, 1);
          return false;
        }
        return true;
      });
      // Randomly select 13 cards
      for (let j = 0; j < 13; j++) {
        const idx = Math.floor(Math.random() * deckMinusMine.length);
        opp13.push(deckMinusMine.splice(idx, 1)[0]);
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

// Error handling middleware (must be after all routes)
app.use((err: any, req: express.Request, res: express.Response, next: express.NextFunction) => {
  console.error('Error:', err);
  res.status(500).json({ error: 'INTERNAL_ERROR', message: err.message });
});

app.listen(process.env.PORT||8080, ()=> console.log('BXZ API up'));
