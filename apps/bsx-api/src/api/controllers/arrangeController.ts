// Arrange controller with Coordination Pattern Protocol envelopes
// Authority: Standard Operating Procedure v24.1

import { Request, Response } from "express";
import { isDistinct13, Hand13 } from "../../domain/cards";
import { generateCandidates } from "../../services/candidateGenerator";
import { appendStatusAndCoordination } from "../../infra/bus";

export async function arrange(req: Request, res: Response) {
  appendStatusAndCoordination("arrange", "ACK");
  
  const { cards, maxCandidates = 5 } = req.body as { cards: Hand13; maxCandidates?: number };

  if (!isDistinct13(cards)) {
    appendStatusAndCoordination("arrange", "ERROR", { reason: "Invalid 13-card input" });
    return res.status(400).json({ error: "Invalid 13-card input" });
  }
  
  const out = generateCandidates(cards, { maxCandidates });
  appendStatusAndCoordination("arrange", "COMPLETE", { candidates: out.length });
  return res.json({ candidates: out });
}

