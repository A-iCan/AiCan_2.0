import type { NextApiRequest, NextApiResponse } from 'next';
import { verifyLicense } from '../services/licenseService';

export async function requireLicense(
  req: NextApiRequest,
  res: NextApiResponse,
  licenseKey?: string,
): Promise<boolean> {
  const key = licenseKey || (req.headers['x-license-key'] as string);

  if (!key) {
    res.status(401).json({ success: false, message: 'License key required' });
    return false;
  }

  const result = await verifyLicense(key);
  if (!result.valid) {
    res.status(403).json({ success: false, message: 'Invalid license' });
    return false;
  }

  return true;
}
