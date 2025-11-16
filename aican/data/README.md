# AiCan Data Directory

**Phase 0 Infrastructure** | Created: 2025-11-16 | SOP v25.3

This directory contains runtime data and schemas for the AiCan system.

## Contents

### 1. `episodic_memory.db` (TAA Scientific Notebook)

**Purpose:** SQLite database for TAA (Test, Assess, Adapt) system to log agent activities, hypotheses, and H0M validation metrics.

**Schema:**
```sql
CREATE TABLE activity_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    correlation_id TEXT,
    agent_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    value REAL,
    data_json TEXT
);
```

**Indexes:** timestamp, agent_id, correlation_id

**Usage:** All agents log decisions and outcomes here for meta-learning and hypothesis validation.

### 2. `product_catalog.yaml`

**Purpose:** Canonical product catalog for ProductAgent (H59) - replaces STUB data.

**Structure:**
- Product ID, name, features
- Pricing (USD/month)
- Tier (enterprise, professional, research)
- Description

**Products:**
- `product-agent-core`: $99/mo - Workflow orchestration API
- `gmail-product-agent-saas`: $19.99/mo - Email productivity assistant
- `taa-scientific-notebook`: $149/mo - Research platform

### 3. `crm_leads_schema.yaml`

**Purpose:** CRM lead schema for SalesAgent (H60) - replaces STUB data.

**Fields:**
- `lead_id` (string): Unique identifier
- `email` (string): Contact email
- `company_name` (string): Organization
- `status` (enum): Pipeline status (new, qualified, disqualified, follow_up, converted, dormant)
- `last_interaction_ts` (datetime): Last contact timestamp
- `score_h0m` (float 0.0-1.0): Lead quality score (NNP equivalent)
- `product_interest` (array): Product IDs of interest
- `notes` (text): Freeform interaction notes

## Initialization

Run the initialization script to create this infrastructure:

```bash
python3 aican/scripts/init_phase0_infrastructure.py
```

This will:
1. Create the data directory
2. Initialize episodic_memory.db with schema and indexes
3. Generate product_catalog.yaml with current offerings
4. Generate crm_leads_schema.yaml with field definitions and sample data

## Notes

- This directory is `.gitignore`d - data files are not committed to version control
- The initialization script IS committed and should be run on fresh deployments
- For production, consider migrating episodic_memory.db to PostgreSQL
- For CRM integration, connect to real CRM API instead of YAML files

## Verification

After initialization, verify infrastructure:

```bash
# Check database
sqlite3 aican/data/episodic_memory.db "SELECT COUNT(*) FROM activity_logs;"

# Check YAML files
python3 -c "import yaml; print(yaml.safe_load(open('aican/data/product_catalog.yaml')))"
python3 -c "import yaml; print(yaml.safe_load(open('aican/data/crm_leads_schema.yaml')))"
```

## Phase 0 Status

✅ **Infrastructure Grounding Complete**
- TAA Scientific Notebook: Operational
- Product Catalog: Real data (3 products)
- CRM Schema: Defined with sample lead

**NNP Impact:** Addresses CC4 audit finding of 0.20 infrastructure score. Target: >0.50 after Phase 1.
