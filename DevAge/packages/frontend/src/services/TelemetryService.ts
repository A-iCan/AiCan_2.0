// This service now correctly sends data to our *own* backend /api/telemetry
export const TelemetryService = {
  post(event: string, props?: Record<string, any>) {
    return fetch('/api/telemetry', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ event, props, ts: Date.now() })
    }).catch((err) => {
      console.error("Telemetry failed:", err);
    });
  }
};

