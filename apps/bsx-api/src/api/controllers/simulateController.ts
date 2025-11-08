// Simulate controller with Coordination Pattern Protocol envelopes
// Authority: Standard Operating Procedure v24.1

import { Request, Response } from "express";
import { evaluateCandidate } from "../../services/evaluator";
import { appendStatusAndCoordination } from "../../infra/bus";

export async function simulate(req: Request, res: Response) {
  appendStatusAndCoordination("simulate", "ACK");
  
  const started = Date.now();
  try {
    const result = await evaluateCandidate(req.body);
    const latency = Date.now() - started;
    appendStatusAndCoordination("simulate", "COMPLETE", { 
      latency_ms: latency, 
      result: { samples: result.samples } 
    });
    return res.json(result);
  } catch (e: any) {
    appendStatusAndCoordination("simulate", "ERROR", { message: e?.message });
    return res.status(500).json({ error: "Simulation failure" });
  }
}

