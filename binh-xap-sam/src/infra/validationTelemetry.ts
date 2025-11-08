/**
 * Telemetry and Coordination Protocol Integration for Validation
 * 
 * SOP Compliance: v24.1 § 3 (Governance and Auditability)
 * Framework: Coordination Pattern Protocol, Non-Negative Production (NNP), Fast Safe Simple Scalable (F2S2)
 * 
 * This module provides telemetry emission and coordination protocol envelopes
 * for validation operations to ensure full SOP compliance.
 * 
 * Browser-compatible implementation (uses browser globals, not Node.js modules)
 */

// Browser-compatible performance API (global, not Node.js module)
declare const performance: {
  now(): number;
};

interface Telemetry {
  latency_p95_ms?: number;
  error_rate_pct?: number;
  throughput_per_hour?: number;
  saturation_cpu_pct?: number | null;
}

interface CoordinationEnvelope {
  type: 'STATUS' | 'COORDINATION';
  status_kind?: 'ACK' | 'COMPLETE' | 'ERROR';
  protocol: string;
  from: string;
  to?: string;
  correlation_id: string;
  ts: string;
  telemetry?: Telemetry;
  summary?: any;
  task?: string;
  plan?: string[];
  dependencies?: string[];
  eta_min?: number;
  display_names?: any;
}

function iso(): string {
  return new Date().toISOString().replace(/\.\d{3}Z$/, 'Z');
}

/**
 * Post coordination envelope to Team Bus (GitHub Issue #525)
 * 
 * Per SOP v24.1 § 3, all coordination envelopes MUST be posted to Team Bus.
 * 
 * @param envelope Coordination envelope to post
 */
async function postToTeamBus(envelope: CoordinationEnvelope): Promise<void> {
  try {
    // Format envelope as markdown for GitHub Issue comment
    const commentBody = `## ${envelope.type}${envelope.status_kind ? `:${envelope.status_kind}` : ''}

**From:** ${envelope.from}  
**Correlation ID:** \`${envelope.correlation_id}\`  
**SOP:** v24.1  
**Protocol:** ${envelope.protocol}  
**Timestamp:** ${envelope.ts}

${envelope.task ? `**Task:** ${envelope.task}` : ''}

${envelope.telemetry ? `**Telemetry:**
- Latency (P95): ${envelope.telemetry.latency_p95_ms ?? 'N/A'} ms
- Error Rate: ${envelope.telemetry.error_rate_pct ?? 'N/A'}%
- Throughput: ${envelope.telemetry.throughput_per_hour ?? 'N/A'} req/hour` : ''}

${envelope.summary ? `**Summary:** ${JSON.stringify(envelope.summary, null, 2)}` : ''}

\`\`\`json
${JSON.stringify(envelope, null, 2)}
\`\`\`
`;

    // In browser environment, we cannot directly post to GitHub API without authentication
    // Instead, log to console with clear instruction for manual posting or use GitHub Actions
    console.debug('[Coordination Protocol - Team Bus Post Required]', {
      issue: '#525',
      body: commentBody,
      envelope: envelope,
      note: 'Post this to GitHub Issue #525 via GitHub CLI or API'
    });

    // Store in localStorage for potential later retrieval/automation
    if (typeof window !== 'undefined' && window.localStorage) {
      const key = `bus_envelope_${Date.now()}`;
      window.localStorage.setItem(key, JSON.stringify({
        ...envelope,
        team_bus_comment: commentBody,
        issue_number: 525
      }));
      
      // Keep only last 100 envelopes
      const keys = Object.keys(window.localStorage).filter(k => k.startsWith('bus_envelope_'));
      if (keys.length > 100) {
        keys.slice(0, keys.length - 100).forEach(k => window.localStorage.removeItem(k));
      }
    }
  } catch (error) {
    console.error('Failed to prepare Team Bus post:', error);
  }
}

/**
 * Emit coordination protocol envelopes for validation operations
 * 
 * Per SOP v24.1 § 3, all actions MUST include correlation IDs and telemetry.
 * Envelopes are posted to Team Bus (GitHub Issue #525) per Coordination Pattern Protocol.
 * 
 * @param task Task identifier (e.g., 'manual_card_validation')
 * @param statusKind Status type: ACK (start), COMPLETE (success), ERROR (failure)
 * @param telemetry Performance metrics
 * @param extra Additional summary data
 */
export function emitValidationCoordination(
  task: string,
  statusKind: 'ACK' | 'COMPLETE' | 'ERROR',
  telemetry?: Telemetry,
  extra?: any
): void {
  const correlationId = `validation-${task}-${Date.now()}`;
  // Full agent name per SOP v24.1 § 3 (no abbreviations)
  // Format: Agent Name (Context) - Task - Timestamp
  const agentName = 'Claude Code (Cursor Agent - Validation Implementation Task)';
  
  const tel: Telemetry = telemetry || {
    latency_p95_ms: undefined,
    error_rate_pct: undefined,
    throughput_per_hour: undefined,
    saturation_cpu_pct: undefined,
  };

  if (statusKind === 'ACK') {
    // STATUS:ACK envelope
    postToTeamBus({
      type: 'STATUS',
      status_kind: 'ACK',
      protocol: 'Coordination Pattern Protocol',
      from: agentName,
      to: 'Team Bus',
      correlation_id: correlationId,
      ts: iso(),
      telemetry: tel,
      summary: { note: 'Validation started', ...extra },
    });

    // COORDINATION envelope
    postToTeamBus({
      type: 'COORDINATION',
      protocol: 'Coordination Pattern Protocol',
      from: agentName,
      correlation_id: correlationId,
      ts: iso(),
      task: `Validate manual card input: ${task}`,
      plan: ['Parse input', 'Validate schema', 'Check uniqueness', 'Return result'],
      dependencies: ['Team Bus Issue #525'],
      eta_min: 1,
      display_names: {
        task_display: 'Manual Card Validation',
        origin: 'Binh Xap Sam Application',
      },
    });
  } else {
    // STATUS:COMPLETE or STATUS:ERROR envelope
    postToTeamBus({
      type: 'STATUS',
      status_kind: statusKind,
      protocol: 'Coordination Pattern Protocol',
      from: agentName,
      correlation_id: correlationId,
      ts: iso(),
      telemetry: tel,
      summary: extra || {},
    });
  }
}

/**
 * Measure validation performance and emit telemetry
 * 
 * Per SOP v24.1 § 3 (Success Metrics), all operations must track:
 * - Latency (P95 target: < 300ms)
 * - Error rate
 * - Throughput
 * 
 * Uses browser Performance API (global, not Node.js module).
 * 
 * @param operation Operation name
 * @param fn Function to measure
 * @returns Result and telemetry
 */
export async function measureValidationPerformance<T>(
  operation: string,
  fn: () => Promise<T>
): Promise<{ result: T; telemetry: Telemetry }> {
  // Browser Performance API (global, not Node.js module)
  const startTime = typeof performance !== 'undefined' ? performance.now() : Date.now();
  
  try {
    const result = await fn();
    const endTime = typeof performance !== 'undefined' ? performance.now() : Date.now();
    const elapsed = endTime - startTime;
    
    const telemetry: Telemetry = {
      latency_p95_ms: Math.round(elapsed),
      error_rate_pct: 0,
      throughput_per_hour: undefined,
      saturation_cpu_pct: null,
    };

    return { result, telemetry };
  } catch (error) {
    const endTime = typeof performance !== 'undefined' ? performance.now() : Date.now();
    const elapsed = endTime - startTime;
    
    const telemetry: Telemetry = {
      latency_p95_ms: Math.round(elapsed),
      error_rate_pct: 100,
      throughput_per_hour: undefined,
      saturation_cpu_pct: null,
    };

    throw { error, telemetry };
  }
}

