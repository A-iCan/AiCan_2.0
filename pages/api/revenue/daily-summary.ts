// api/revenue/daily-summary.ts
// Real revenue aggregation endpoint - connects to PostgreSQL sales table
// Returns daily revenue metrics for dashboard visualization

import { NextApiRequest, NextApiResponse } from 'next';
import { Pool } from 'pg';

// Initialize PostgreSQL connection pool
const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
  max: 20,
  idleTimeoutMillis: 30000,
  connectionTimeoutMillis: 2000,
});

interface DailyRevenue {
  date: string;
  revenue: number;
  transaction_count: number;
  avg_transaction: number;
}

interface DashboardMetrics {
  total_revenue: number;
  total_transactions: number;
  average_transaction: number;
  daily_data: DailyRevenue[];
  period: string;
  last_updated: string;
}

export default async function handler(
  req: NextApiRequest,
  res: NextApiResponse<DashboardMetrics | { error: string }>
) {
  if (req.method !== 'GET') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const client = await pool.connect();

  try {
    // Get query parameters for date range (default: last 30 days)
    const days = parseInt(req.query.days as string) || 30;
    const startDate = new Date();
    startDate.setDate(startDate.getDate() - days);

    // Query 1: Daily revenue aggregation
    const dailyQuery = `
      SELECT
        DATE(created_at) as date,
        SUM(amount) as revenue,
        COUNT(*) as transaction_count,
        AVG(amount) as avg_transaction
      FROM sales
      WHERE
        created_at >= $1
        AND status != 'refunded'
      GROUP BY DATE(created_at)
      ORDER BY date DESC;
    `;

    // Query 2: Total metrics
    const totalQuery = `
      SELECT
        SUM(amount) as total_revenue,
        COUNT(*) as total_transactions,
        AVG(amount) as average_transaction
      FROM sales
      WHERE
        created_at >= $1
        AND status != 'refunded';
    `;

    const [dailyResult, totalResult] = await Promise.all([
      client.query(dailyQuery, [startDate.toISOString()]),
      client.query(totalQuery, [startDate.toISOString()]),
    ]);

    // Format response
    const dailyData: DailyRevenue[] = dailyResult.rows.map((row: any) => ({
      date: row.date.toISOString().split('T')[0],
      revenue: parseFloat(row.revenue) || 0,
      transaction_count: parseInt(row.transaction_count),
      avg_transaction: parseFloat(row.avg_transaction) || 0,
    }));

    const totalRow = totalResult.rows[0];
    const metrics: DashboardMetrics = {
      total_revenue: parseFloat(totalRow.total_revenue) || 0,
      total_transactions: parseInt(totalRow.total_transactions) || 0,
      average_transaction: parseFloat(totalRow.average_transaction) || 0,
      daily_data: dailyData,
      period: `Last ${days} days`,
      last_updated: new Date().toISOString(),
    };

    // Cache response for 5 minutes
    res.setHeader('Cache-Control', 'public, max-age=300');
    res.status(200).json(metrics);

  } catch (error) {
    console.error('Revenue aggregation error:', error);
    res.status(500).json({
      error: 'Failed to fetch revenue data',
    });
  } finally {
    client.release();
  }
}
