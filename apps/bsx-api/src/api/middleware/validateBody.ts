// Request body validation middleware
// Authority: Standard Operating Procedure v24.1

import { Request, Response, NextFunction } from "express";

export const validateBody =
  (required: string[]) => (req: Request, res: Response, next: NextFunction) => {
    for (const k of required) {
      if (req.body?.[k] === undefined) {
        return res.status(400).json({ error: `Missing field: ${k}` });
      }
    }
    next();
  };

