#!/usr/bin/env python3
"""
Initialize Scientific Notebook Database for TAA Infrastructure
Creates schema and populates test data for H59/H60 metrics
"""
import sqlite3
import os
from datetime import datetime, timedelta
import random

DB_PATH = os.path.expanduser("~/AiCan_2.0/data/scientific_notebook.db")

def create_schema(conn):
    """Create activity_logs table schema"""
    cursor = conn.cursor()

    # Create activity_logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            value REAL NOT NULL,
            metadata TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    print(f"[DB INIT] Schema created successfully at {DB_PATH}")

def populate_test_data(conn):
    """Populate database with test metrics for H59/H60 agents"""
    cursor = conn.cursor()

    # Clear existing test data
    cursor.execute("DELETE FROM activity_logs WHERE agent_id IN ('H60_SALES_AGENT', 'H59_PRODUCT_AGENT')")

    # Generate H60 (SalesAgent) lead scoring accuracy metrics
    # Simulating high performance (0.85-0.92 accuracy)
    base_time = datetime.now() - timedelta(hours=24)
    for i in range(30):
        accuracy = 0.85 + random.uniform(0, 0.07)  # 0.85-0.92 range
        timestamp = base_time + timedelta(minutes=i * 30)

        cursor.execute("""
            INSERT INTO activity_logs (agent_id, event_type, value, metadata, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """, (
            'H60_SALES_AGENT',
            'LEAD_SCORE_ACCURACY',
            accuracy,
            f'{{"lead_batch": {i}, "sample_size": 100}}',
            timestamp.isoformat()
        ))

    # Generate H59 (ProductAgent) draft quality scores
    # Simulating high quality (0.88-0.95 quality)
    for i in range(30):
        quality = 0.88 + random.uniform(0, 0.07)  # 0.88-0.95 range
        timestamp = base_time + timedelta(minutes=i * 30)

        cursor.execute("""
            INSERT INTO activity_logs (agent_id, event_type, value, metadata, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """, (
            'H59_PRODUCT_AGENT',
            'DRAFT_QUALITY_SCORE',
            quality,
            f'{{"content_type": "marketing", "draft_id": {i}}}',
            timestamp.isoformat()
        ))

    conn.commit()

    # Verify data
    cursor.execute("SELECT COUNT(*) FROM activity_logs WHERE agent_id = 'H60_SALES_AGENT'")
    h60_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM activity_logs WHERE agent_id = 'H59_PRODUCT_AGENT'")
    h59_count = cursor.fetchone()[0]

    cursor.execute("SELECT AVG(value) FROM activity_logs WHERE agent_id = 'H60_SALES_AGENT'")
    h60_avg = cursor.fetchone()[0]

    cursor.execute("SELECT AVG(value) FROM activity_logs WHERE agent_id = 'H59_PRODUCT_AGENT'")
    h59_avg = cursor.fetchone()[0]

    print(f"[DB INIT] Test data populated:")
    print(f"  - H60 Sales Agent: {h60_count} records, avg accuracy: {h60_avg:.4f}")
    print(f"  - H59 Product Agent: {h59_count} records, avg quality: {h59_avg:.4f}")
    print(f"  - Expected NNP: {(h60_avg + h59_avg) / 2:.4f} (should trigger PR if >= 0.70)")

if __name__ == "__main__":
    print("[DB INIT] Initializing Scientific Notebook Database...")

    # Ensure data directory exists
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    # Create or connect to database
    conn = sqlite3.connect(DB_PATH)

    try:
        create_schema(conn)
        populate_test_data(conn)
        print(f"[DB INIT] SUCCESS: Database ready at {DB_PATH}")
    except Exception as e:
        print(f"[DB INIT] ERROR: {e}")
        raise
    finally:
        conn.close()
