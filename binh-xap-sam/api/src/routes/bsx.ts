import { Router } from 'express';

const router = Router();

const notImplemented = (_req: any, res: any) => {
  res.status(501).json({
    error: 'BSX GTO endpoints not yet implemented',
    status: 'not_implemented',
  });
};

router.post('/analyze', notImplemented);
router.post('/suggest', notImplemented);
router.post('/simulate', notImplemented);

export default router;

