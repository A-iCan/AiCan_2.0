import type { VercelRequest, VercelResponse } from '@vercel/node';
import { query } from '@/lib/db/client';

export default async function handler(
  req: VercelRequest,
  res: VercelResponse
) {
  if (req.method !== 'GET') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  try {
    const days = parseInt(req.query.days as string) || 7;

    const result = await query(
      `SELECT
        DATE(timestamp) as date,
        COUNT(*) as transaction_count,
        SUM(price) as total_revenue,
        AVG(price) as avg_order_value
      FROM gumroad_events
      WHERE timestamp >= NOW() - INTERVAL '${days} days'
      GROUP BY DATE(timestamp)
      ORDER BY date DESC`
    );

    return res.status(200).json({
      period_days: days,
      summary: result.rows,
      generated_at: new Date().toISOString(),
    });
  } catch (error) {
    console.error('❌ QUERY ERROR:', error);
    return res.status(500).json({ error: 'Query error' });
  }
}
