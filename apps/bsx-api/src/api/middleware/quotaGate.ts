// Quota gate middleware for subscription-first routing
// Authority: Standard Operating Procedure v24.1

import { Request, Response, NextFunction } from "express";
import { routeByResource } from "../../infra/router";

export const quotaGate = (resource: string) =>
  async (req: Request, res: Response, next: NextFunction) => {
    const ok = await routeByResource(resource); // increments quota if allowed
    if (!ok) return res.status(429).json({ error: "Quota exceeded", resource });
    next();
  };

