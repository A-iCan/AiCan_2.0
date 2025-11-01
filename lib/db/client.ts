import { Pool, QueryResult } from '@vercel/postgres';

let pool: Pool | null = null;

export async function getPool() {
  if (!pool) {
    const { Pool } = await import('@vercel/postgres');
    pool = new Pool({
      connectionString: process.env.POSTGRES_URL,
    });
  }
  return pool;
}

export async function query(text: string, params?: any[]): Promise<QueryResult> {
  const pool = await getPool();
  return pool.query(text, params);
}

export async function initialize() {
  const pool = await getPool();

  // Create tables if they don't exist
  await pool.query(`
    CREATE TABLE IF NOT EXISTS gumroad_events (
      id SERIAL PRIMARY KEY,
      sale_id VARCHAR(255) UNIQUE NOT NULL,
      timestamp TIMESTAMP DEFAULT NOW(),
      event_type VARCHAR(50) DEFAULT 'sale',
      price DECIMAL(10, 2) NOT NULL,
      currency VARCHAR(3) NOT NULL,
      email VARCHAR(255),
      product_id VARCHAR(255),
      status VARCHAR(20) DEFAULT 'processed',
      raw_payload JSONB
    )
  `);

  await pool.query(`
    CREATE TABLE IF NOT EXISTS revenue_daily (
      date DATE PRIMARY KEY,
      total_revenue DECIMAL(12, 2) DEFAULT 0,
      transaction_count INT DEFAULT 0,
      avg_order_value DECIMAL(10, 2),
      last_updated TIMESTAMP DEFAULT NOW()
    )
  `);

  await pool.query(`
    CREATE INDEX IF NOT EXISTS idx_gumroad_timestamp ON gumroad_events(timestamp DESC)
  `);

  await pool.query(`
    CREATE INDEX IF NOT EXISTS idx_gumroad_email ON gumroad_events(email)
  `);

  return { success: true, message: 'Database initialized' };
}
