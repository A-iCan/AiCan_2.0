// Updated routes using production controllers
// Authority: Standard Operating Procedure v24.1

import { Router } from 'express';
import * as gameController from '../controllers/gameController';

const router = Router();

router.post('/arrange', gameController.arrange);
router.post('/evaluate', gameController.evaluate);
router.post('/simulate', gameController.simulate);

export default router;

