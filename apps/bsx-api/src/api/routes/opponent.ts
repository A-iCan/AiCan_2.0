import { Router } from "express";
import { z } from "zod";

const router = Router();

// Simple in-memory opponent profiles (replace with database)
const profiles = new Map<string, { prior: "random" | "tight" | "loose", strong_front_propensity: number, aggression_on_back: number }>();

router.get("/:id", (req, res) => {
  const id = req.params.id;
  const profile = profiles.get(id) || { prior: "random" as const, strong_front_propensity: 0.5, aggression_on_back: 0.5 };
  res.json({ id, ...profile });
});

router.post("/update", (req, res) => {
  const body = z.object({
    id: z.string(),
    prior: z.enum(["random", "tight", "loose"]).optional(),
    strong_front_propensity: z.number().min(0).max(1).optional(),
    aggression_on_back: z.number().min(0).max(1).optional()
  }).parse(req.body);
  
  const existing = profiles.get(body.id) || { prior: "random" as const, strong_front_propensity: 0.5, aggression_on_back: 0.5 };
  profiles.set(body.id, { ...existing, ...body });
  res.json({ id: body.id, ...profiles.get(body.id)! });
});

export default router;

