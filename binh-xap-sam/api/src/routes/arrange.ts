import { Router } from 'express';
import { validate13 } from '../services/validate';
import { generateCandidates } from '../services/arranger';
import { ArrangeRequest } from '../domain/types';

const r = Router();

r.post('/', (req, res, next) => {
  try {
    const body = req.body as ArrangeRequest;
    validate13(body.cards as any);
    const candidates = generateCandidates(body);
    return res.status(200).send({ candidates });
  } catch (e) { return next(e); }
});

export default r;

