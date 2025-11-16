-- DevAge Agent Marketplace schema
-- Table: marketplace_agent
-- Fields: agent_id (PK), creator_id, price_usd (NUMERIC), revenue_share (DECIMAL 0..1)

CREATE TABLE IF NOT EXISTS marketplace_agent (
	agent_id TEXT PRIMARY KEY,
	creator_id TEXT NOT NULL,
	price_usd NUMERIC(10,2) NOT NULL CHECK (price_usd >= 0),
	revenue_share DECIMAL(3,2) NOT NULL CHECK (revenue_share >= 0 AND revenue_share <= 1),
	created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


