// Telemetry types
// Authority: Standard Operating Procedure v24.1

export type Telemetry = {
  latency_p95_ms?: number;
  error_rate_pct?: number;
  throughput_per_hour?: number;
  saturation_cpu_pct?: number | null;
}

