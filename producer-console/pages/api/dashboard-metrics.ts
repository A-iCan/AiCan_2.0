import type { NextApiRequest, NextApiResponse } from 'next';

type Data = {
  total_revenue: number;
  transactions: number;
  timestamp: string;
};

export default function handler(
  req: NextApiRequest,
  res: NextApiResponse<Data>
) {
  res.status(200).json({
    total_revenue: 0,
    transactions: 0,
    timestamp: new Date().toISOString(),
  });
}
