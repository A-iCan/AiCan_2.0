#!/usr/bin/env python3
"""
Phase 0 Infrastructure Initialization Script

Purpose: Create TAA Scientific Notebook database and data schemas
Created: 2025-11-16 (Phase 0 - Infrastructure Grounding)
SOP: v25.3 (ADSM-compliant)

This script initializes:
1. episodic_memory.db - TAA Scientific Notebook for H0M validation
2. product_catalog.yaml - Real product data to replace STUBs
3. crm_leads_schema.yaml - CRM schema for SalesAgent

Usage:
    python3 aican/scripts/init_phase0_infrastructure.py
"""

import sqlite3
import os
import yaml
from pathlib import Path
from datetime import datetime


def create_data_directory():
    """Ensure data directory exists."""
    data_dir = Path("aican/data")
    data_dir.mkdir(parents=True, exist_ok=True)
    print(f"✅ Data directory: {data_dir}")
    return data_dir


def create_episodic_memory_db(data_dir: Path):
    """Initialize TAA episodic memory database."""
    db_path = data_dir / "episodic_memory.db"

    if db_path.exists():
        print(f"⚠️  Database already exists at {db_path}")
        return db_path

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    # Core table for logging all agent decisions/outcomes/metrics
    cursor.execute("""
        CREATE TABLE activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            correlation_id TEXT,
            agent_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            value REAL,
            data_json TEXT
        )
    """)

    # Add indexes for common queries
    cursor.execute("CREATE INDEX idx_timestamp ON activity_logs(timestamp)")
    cursor.execute("CREATE INDEX idx_agent_id ON activity_logs(agent_id)")
    cursor.execute("CREATE INDEX idx_correlation_id ON activity_logs(correlation_id)")

    # Insert initialization record
    cursor.execute("""
        INSERT INTO activity_logs (timestamp, correlation_id, agent_id, event_type, value, data_json)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().isoformat(),
        "init-phase0",
        "CC",
        "infrastructure_init",
        0.48,
        '{"phase": "0", "action": "episodic_memory_created"}'
    ))

    conn.commit()
    conn.close()

    print(f"✅ Scientific Notebook created: {db_path}")
    return db_path


def create_product_catalog(data_dir: Path):
    """Create product catalog YAML."""
    catalog_path = data_dir / "product_catalog.yaml"

    catalog = {
        "products": [
            {
                "id": "product-agent-core",
                "name": "AiCan Workflow Agent API Subscription",
                "features": [
                    "orchestration",
                    "multi_llm_routing",
                    "cost_guardrails",
                    "autonomous_execution"
                ],
                "price_usd_per_mo": 99.00,
                "tier": "enterprise",
                "description": "Core API access for autonomous workflow execution and orchestration."
            },
            {
                "id": "gmail-product-agent-saas",
                "name": "Gmail Productivity Agent (Draft & Triage)",
                "features": [
                    "email_drafting",
                    "priority_triage",
                    "style_matching",
                    "smart_replies"
                ],
                "price_usd_per_mo": 19.99,
                "tier": "professional",
                "description": "Personal AI assistant for email management and productivity."
            },
            {
                "id": "taa-scientific-notebook",
                "name": "TAA Scientific Notebook & MLOps",
                "features": [
                    "hypothesis_tracking",
                    "metric_validation",
                    "automated_testing",
                    "model_versioning"
                ],
                "price_usd_per_mo": 149.00,
                "tier": "research",
                "description": "Research-grade hypothesis testing and model validation platform."
            }
        ],
        "metadata": {
            "version": "1.0.0",
            "last_updated": datetime.now().strftime("%Y-%m-%d"),
            "schema_type": "product_catalog"
        }
    }

    with open(catalog_path, "w") as f:
        yaml.dump(catalog, f, default_flow_style=False, sort_keys=False)

    print(f"✅ Product catalog created: {catalog_path}")
    return catalog_path


def create_crm_schema(data_dir: Path):
    """Create CRM leads schema YAML."""
    schema_path = data_dir / "crm_leads_schema.yaml"

    schema = {
        "schema": [
            {
                "field": "lead_id",
                "type": "string",
                "required": True,
                "description": "Unique identifier for the lead (UUID format recommended)"
            },
            {
                "field": "email",
                "type": "string",
                "required": True,
                "description": "Primary contact email address"
            },
            {
                "field": "company_name",
                "type": "string",
                "required": False,
                "description": "Organization or company name"
            },
            {
                "field": "status",
                "type": "enum",
                "values": ["new", "qualified", "disqualified", "follow_up", "converted", "dormant"],
                "default": "new",
                "description": "Current lead status in the sales pipeline"
            },
            {
                "field": "last_interaction_ts",
                "type": "datetime",
                "required": True,
                "description": "Timestamp of the last email, call, or interaction (ISO 8601 format)"
            },
            {
                "field": "score_h0m",
                "type": "float",
                "required": False,
                "min": 0.0,
                "max": 1.0,
                "description": "H0M hypothesis validation score for lead quality (NNP equivalent)"
            },
            {
                "field": "product_interest",
                "type": "array",
                "items_type": "string",
                "description": "List of product IDs from product_catalog that the lead is interested in"
            },
            {
                "field": "notes",
                "type": "text",
                "required": False,
                "description": "Freeform notes about interactions and context"
            }
        ],
        "metadata": {
            "version": "1.0.0",
            "last_updated": datetime.now().strftime("%Y-%m-%d"),
            "schema_type": "crm_leads",
            "storage_backend": "sqlite"
        },
        "sample_leads": [
            {
                "lead_id": "lead-001-test",
                "email": "test@example.com",
                "company_name": "Acme Corp",
                "status": "qualified",
                "last_interaction_ts": "2025-11-16T00:00:00Z",
                "score_h0m": 0.72,
                "product_interest": ["product-agent-core"],
                "notes": "Expressed strong interest in autonomous workflow orchestration"
            }
        ]
    }

    with open(schema_path, "w") as f:
        yaml.dump(schema, f, default_flow_style=False, sort_keys=False)

    print(f"✅ CRM schema created: {schema_path}")
    return schema_path


def verify_infrastructure():
    """Verify all infrastructure was created correctly."""
    print("\n=== Verification ===")

    # Verify database
    db_path = Path("aican/data/episodic_memory.db")
    if db_path.exists():
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM activity_logs")
        count = cursor.fetchone()[0]
        conn.close()
        print(f"✅ episodic_memory.db: {count} records")
    else:
        print(f"❌ episodic_memory.db: NOT FOUND")
        return False

    # Verify YAML files
    for yaml_file in ["product_catalog.yaml", "crm_leads_schema.yaml"]:
        yaml_path = Path(f"aican/data/{yaml_file}")
        if yaml_path.exists():
            with open(yaml_path) as f:
                data = yaml.safe_load(f)
            print(f"✅ {yaml_file}: loaded successfully")
        else:
            print(f"❌ {yaml_file}: NOT FOUND")
            return False

    print("\n✅ ALL INFRASTRUCTURE VERIFIED")
    return True


def main():
    """Main initialization routine."""
    print("=== Phase 0 Infrastructure Initialization ===")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print(f"SOP: v25.3 (ADSM-compliant)\n")

    # Create infrastructure
    data_dir = create_data_directory()
    create_episodic_memory_db(data_dir)
    create_product_catalog(data_dir)
    create_crm_schema(data_dir)

    # Verify
    if verify_infrastructure():
        print("\n🎯 Phase 0 infrastructure initialization complete")
        return 0
    else:
        print("\n❌ Infrastructure verification failed")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
