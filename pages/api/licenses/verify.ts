import type { NextApiRequest, NextApiResponse } from 'next';
import { verifyLicense } from '../../services/licenseService';

type ResponseData = {
  valid: boolean;
  message?: string;
};

export default async function handler(
  req: NextApiRequest,
  res: NextApiResponse<ResponseData>,
) {
  if (req.method !== 'GET') {
    return res.status(405).json({ valid: false, message: 'Method not allowed' });
  }

  try {
    const { license_key } = req.query;

    if (!license_key || typeof license_key !== 'string') {
      return res.status(400).json({ valid: false, message: 'License key is required' });
    }

    const result = await verifyLicense(license_key);
    res.status(200).json(result);
  } catch (error) {
    console.error('Error verifying license:', error);
    res.status(500).json({ valid: false, message: 'Verification failed' });
  }
}
