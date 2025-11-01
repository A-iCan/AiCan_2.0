import type { NextApiRequest, NextApiResponse } from 'next';
import { createLicense } from '../../services/licenseService';

type ResponseData = {
  success: boolean;
  license_key?: string;
  message?: string;
  error?: string;
};

export default async function handler(
  req: NextApiRequest,
  res: NextApiResponse<ResponseData>,
) {
  if (req.method !== 'POST') {
    return res.status(405).json({ success: false, message: 'Method not allowed' });
  }

  try {
    const { email, sale_id, max_usage } = req.body;

    if (!email) {
      return res.status(400).json({ success: false, message: 'Email is required' });
    }

    const license = await createLicense({
      email,
      sale_id,
      max_usage: max_usage || null,
    });

    res.status(201).json({
      success: true,
      license_key: license.license_key,
      message: `License created for ${email}`,
    });
  } catch (error) {
    console.error('Error creating license:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to create license',
    });
  }
}
