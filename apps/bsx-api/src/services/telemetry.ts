// Telemetry emitter for BSX API
// Authority: Standard Operating Procedure v24.1

import { BSXTelemetry } from '../types';
import * as fs from 'fs';
import * as path from 'path';

const TELEMETRY_FILE = process.env.BSX_TELEMETRY_FILE || 
  path.join(__dirname, '../../telemetry/bsx_telemetry.jsonl');

// Ensure directory exists
const telemetryDir = path.dirname(TELEMETRY_FILE);
if (!fs.existsSync(telemetryDir)) {
  fs.mkdirSync(telemetryDir, { recursive: true });
}

export async function emitTelemetry(telemetry: BSXTelemetry): Promise<void> {
  try {
    const line = JSON.stringify(telemetry) + '\n';
    fs.appendFileSync(TELEMETRY_FILE, line, 'utf8');
  } catch (error) {
    console.error('Failed to emit telemetry:', error);
    // Don't throw - telemetry failures shouldn't break the API
  }
}

// Nightly roll-up function (to be called by cron job)
export async function generateNightlyRollup(): Promise<{
  date: string;
  total_requests: number;
  meter_spend_estimate: number;
  subscription_utilization: Record<string, number>;
  error_rate_pct: number;
  p95_latency_ms: number;
  foul_incidents: number;
}> {
  // Read all telemetry lines from today
  const today = new Date().toISOString().split('T')[0];
  const lines = fs.readFileSync(TELEMETRY_FILE, 'utf8').split('\n').filter(Boolean);
  
  const todayTelemetry: BSXTelemetry[] = lines
    .map(line => {
      try {
        return JSON.parse(line) as BSXTelemetry;
      } catch {
        return null;
      }
    })
    .filter((t): t is BSXTelemetry => t !== null && t.ts.startsWith(today));
  
  const latencies = todayTelemetry.map(t => t.latency_ms).sort((a, b) => a - b);
  const p95_latency = latencies[Math.floor(latencies.length * 0.95)] || 0;
  
  const foulIncidents = todayTelemetry.filter(t => t.foul_risk_pct > 0).length;
  
  // Aggregate quota snapshots
  const quotaUtilization: Record<string, number[]> = {};
  for (const t of todayTelemetry) {
    for (const [key, value] of Object.entries(t.quota_snapshot)) {
      if (!quotaUtilization[key]) quotaUtilization[key] = [];
      quotaUtilization[key].push(value);
    }
  }
  
  const subscriptionUtilization: Record<string, number> = {};
  for (const [key, values] of Object.entries(quotaUtilization)) {
    subscriptionUtilization[key] = values.length > 0 
      ? Math.max(...values) 
      : 0;
  }
  
  return {
    date: today,
    total_requests: todayTelemetry.length,
    meter_spend_estimate: todayTelemetry.length * 0.001, // Placeholder
    subscription_utilization: subscriptionUtilization,
    error_rate_pct: 0, // Would need error tracking
    p95_latency_ms: p95_latency,
    foul_incidents: foulIncidents
  };
}

