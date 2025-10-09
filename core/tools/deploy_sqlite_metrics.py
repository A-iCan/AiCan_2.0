import sqlite3
import os

DB_PATH = os.path.expanduser('~/DevAge/s23g/monitoring/metrics.db')
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# Create tables
c.execute('''CREATE TABLE IF NOT EXISTS metrics
             (timestamp TEXT, agent TEXT, metric_name TEXT, value REAL)''')
c.execute('''CREATE TABLE IF NOT EXISTS heartbeats  
             (timestamp TEXT, agent TEXT, status TEXT, cpu REAL, memory REAL)''')
c.execute('''CREATE TABLE IF NOT EXISTS events
             (timestamp TEXT, agent TEXT, event_type TEXT, severity TEXT, message TEXT)''')

conn.commit()
conn.close()

print(f"SUCCESS: SQLite metrics DB created at {DB_PATH}")
