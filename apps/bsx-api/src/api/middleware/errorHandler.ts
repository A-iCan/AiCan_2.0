// Error handling middleware
// Authority: Standard Operating Procedure v24.1

import { Request, Response, NextFunction } from "express";

export function errorHandler(err: any, _req: Request, res: Response, _next: NextFunction) {
  // Fail-closed on evaluator errors
  const status = err?.status || 500;
  res.status(status).json({ error: err?.message || "Internal error" });
}

