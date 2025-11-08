// Opponent controller with Coordination Pattern Protocol envelopes
// Authority: Standard Operating Procedure v24.1

import { Request, Response } from "express";
import { getOpponent, updateOpponent } from "../../services/opponentModel";
import { appendStatusAndCoordination } from "../../infra/bus";

export async function getProfile(req: Request, res: Response) {
  appendStatusAndCoordination("opponent_get", "ACK");
  
  const p = getOpponent(req.params.id);
  appendStatusAndCoordination("opponent_get", "COMPLETE", { id: p.id });
  res.json(p);
}

export async function updateProfile(req: Request, res: Response) {
  appendStatusAndCoordination("opponent_update", "ACK");
  
  const { id, delta } = req.body as { id: string; delta: any };
  const p = updateOpponent(id, delta);
  appendStatusAndCoordination("opponent_update", "COMPLETE", { id: p.id });
  res.json(p);
}

