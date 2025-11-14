import { Router } from "express";
import { z } from "zod";
export const opponentRouter = Router();

const db = new Map<string, any>(); // replace with persistent store later

opponentRouter.get("/:id", (req, res) => {
  const v = db.get(req.params.id) ?? { id: req.params.id, profile: "random" };
  res.json(v);
});

opponentRouter.post("/update", (req, res, next) => {
  try {
    const Body = z.object({
      id: z.string(),
      outcomes: z.array(z.object({
        candidateId: z.string(),
        scoreDelta: z.number(),
        fouled: z.boolean()
      }))
    });
    const b = Body.parse(req.body);
    // TODO: Bayesian update; for now, count fouls and avg score
    const stats = b.outcomes.reduce((acc,o)=>({ n: acc.n+1, fouls: acc.fouls+(o.fouled?1:0), sum: acc.sum+o.scoreDelta }), { n:0,fouls:0,sum:0});
    db.set(b.id, { id: b.id, profile: "random", stats });
    res.status(204).end();
  } catch (e:any) { e.status=400; next(e); }
});

