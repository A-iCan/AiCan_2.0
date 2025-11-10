import express from 'express';
import cors from 'cors';
import { parse13 } from '@bxz/engine/cards';
import { enumerateArrangements } from '@bxz/engine/enumerate';
import { isLegalArrangement } from '@bxz/engine/legality';
import { scoreHeadsUp } from '@bxz/engine/score';
import { ClosedFaceBaseline } from '@bxz/engine/royalties';
import { Arrangement } from '@bxz/engine/types';

const app = express();
app.use(cors());
app.use(express.json());

app.post('/analyze', (req,res)=>{
  const { cards, beam } = req.body as { cards: string[]; beam?: { backTopK?: number; middleTopK?: number } };
  const parsed = parse13(cards);
  const cands = enumerateArrangements(parsed, beam ?? { backTopK: 80, middleTopK: 80 });
  // Select best by simple royalty+row strength proxy against a neutral policy (no opponent) OR defer to /ev
  // Here: pick the lexicographically strongest (Back, Middle, Front) as baseline
  const best = cands[0];
  res.json({ count: cands.length, best, legal: best? isLegalArrangement(best): false });
});

app.post('/score', (req,res)=>{
  const { mine, opp, profile } = req.body;
  const rules = ClosedFaceBaseline; // TODO: load by profile
  res.json(scoreHeadsUp(mine as Arrangement, opp as Arrangement, rules));
});

app.listen(process.env.PORT||8080, ()=> console.log('BXZ API up'));

