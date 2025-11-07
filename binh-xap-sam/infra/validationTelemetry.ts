// Validation telemetry utilities
// Minimal implementation to unblock deployment

interface Telemetry {
  startTime: number;
  endTime?: number;
  duration?: number;
}

export function emitValidationCoordination(
  eventName: string,
  phase: string,
  telemetry?: Telemetry,
  metadata?: Record<string, any>
): void {
  // Stub implementation - logs to console in development
  if (import.meta.env.DEV) {
    console.log('[ValidationCoordination]', {
      event: eventName,
      phase,
      telemetry,
      metadata,
      timestamp: new Date().toISOString()
    });
  }
  // In production, this would send to analytics service
}

export async function measureValidationPerformance<T>(
  fn: () => Promise<T>
): Promise<{ result: T; telemetry: Telemetry }> {
  const startTime = performance.now();

  try {
    const result = await fn();
    const endTime = performance.now();

    return {
      result,
      telemetry: {
        startTime,
        endTime,
        duration: endTime - startTime
      }
    };
  } catch (error) {
    const endTime = performance.now();

    // Re-throw but with telemetry attached
    const telemetryError = error as any;
    telemetryError.telemetry = {
      startTime,
      endTime,
      duration: endTime - startTime
    };

    throw error;
  }
}
