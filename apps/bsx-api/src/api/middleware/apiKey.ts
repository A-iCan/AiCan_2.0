import { Request, Response, NextFunction } from "express";

export function apiKeyAuth(req: Request, res: Response, next: NextFunction) {
  const k = req.header("x-api-key");
  const allow = (process.env.BSX_API_KEY || "").split(",").map(s => s.trim()).filter(Boolean);
  if (!k || !allow.includes(k)) return res.status(401).json({ error: "Unauthorized" });
  return next();
}

