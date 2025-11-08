/**
 * Arrangement Optimizer Routes
 */

import { Router } from 'express';
import { ArrangementController } from '../controllers/arrangementController';

const router = Router();
const controller = new ArrangementController();

/**
 * POST /api/arrange
 * Optimize card arrangement
 */
router.post('/arrange', (req, res) => {
  controller.optimize(req, res);
});

export default router;

