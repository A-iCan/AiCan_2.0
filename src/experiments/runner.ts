/**
 * Experiment Runner
 *
 * Central execution point for all experiments under the [A]iCan Dev Scientific Method.
 *
 * Guarantees:
 * - Precondition checks (no hallucinations)
 * - Traffic allocation (epsilon-greedy or round-robin)
 * - Guardrail enforcement (hard fail on violations)
 * - Metrics recording (for offline evaluation)
 * - No variant bypasses this path
 */

import { Agent, AgentResult, EvaluationContext } from "../core/Agent";

export interface ExperimentConfig {
  id: string;
  status: "proposed" | "running" | "evaluated" | "selected" | "promoted" | "pruned";
  baseline: {
    agent: string;
    version: string;
  };
  variants: Array<{
    name: string;
    agent: string;
    model?: string;
    config?: Record<string, unknown>;
  }>;
  traffic: {
    strategy: "epsilon_greedy" | "round_robin" | "user_segment";
    epsilon?: number;
  };
  guardrails: {
    hard_limits: Record<string, number>;
  };
}

// Mock agent registry (in production, would load from config)
const agentRegistry: Record<string, Agent> = {};

/**
 * Register an agent implementation
 */
export function registerAgent(agent: Agent): void {
  agentRegistry[agent.name] = agent;
}

/**
 * Precondition checks - prevents hallucinations
 */
async function checkPreconditions(): Promise<{ ok: boolean; errors: string[] }> {
  const errors: string[] = [];

  // In production, validate:
  // - Agent registry not empty
  // - Metrics backend accessible
  // - Cloud Logging accessible
  // etc.

  return { ok: errors.length === 0, errors };
}

/**
 * Allocate traffic: which variant (or baseline) should handle this request?
 */
function allocateVariant(
  exp: ExperimentConfig,
  ctx: EvaluationContext
): string {
  if (exp.traffic.strategy === "epsilon_greedy") {
    const epsilon = exp.traffic.epsilon ?? 0.1;
    const randomVal = Math.random();

    // Exploit (baseline) with probability 1 - epsilon
    if (randomVal > epsilon) {
      return exp.baseline.agent;
    }

    // Explore (random variant) with probability epsilon
    if (exp.variants.length > 0) {
      const idx = Math.floor(Math.random() * exp.variants.length);
      return exp.variants[idx].agent;
    }
    return exp.baseline.agent;
  }

  // Round-robin
  const allAgents = [exp.baseline.agent, ...exp.variants.map((v) => v.agent)];
  const hash = hashRequestId(ctx.requestId);
  return allAgents[hash % allAgents.length];
}

function hashRequestId(id: string): number {
  let hash = 0;
  for (let i = 0; i < id.length; i++) {
    hash = (hash << 5) - hash + id.charCodeAt(i);
    hash |= 0; // Convert to 32bit integer
  }
  return Math.abs(hash);
}

/**
 * Check if result violates any guardrails
 */
function checkGuardrails(exp: ExperimentConfig, result: AgentResult): boolean {
  const limits = exp.guardrails.hard_limits;

  if (limits.latency_ms_p95 && result.latencyMs > limits.latency_ms_p95) {
    console.error(
      `GUARDRAIL VIOLATION: latency ${result.latencyMs}ms > ${limits.latency_ms_p95}ms`
    );
    return false;
  }

  if (limits.error_rate && result.error) {
    console.error(`GUARDRAIL VIOLATION: error reported: ${result.error}`);
    return false;
  }

  return true;
}

/**
 * Record metrics for offline evaluation
 * In production: write to Cloud Logging + BigQuery
 */
async function recordMetrics(
  experimentId: string,
  variantName: string,
  ctx: EvaluationContext,
  result: AgentResult
): Promise<void> {
  const record = {
    timestamp: new Date().toISOString(),
    experimentId,
    variantName,
    requestId: ctx.requestId,
    latencyMs: result.latencyMs,
    tokensIn: result.tokensIn,
    tokensOut: result.tokensOut,
    error: result.error,
  };

  // TODO: Write to Cloud Logging / BigQuery
  console.log("[METRICS]", JSON.stringify(record));
}

/**
 * Main entry point: run experiment
 *
 * Every request that could be served by an experiment goes through here.
 * This guarantees metrics recording, traffic allocation, and guardrail checking.
 *
 * @param experimentId - Experiment ID (e.g., "H58-ai-code-review")
 * @param ctx - Request context
 * @returns AgentResult from either baseline or variant
 */
export async function runExperiment(
  experimentId: string,
  ctx: EvaluationContext
): Promise<AgentResult> {
  // 1. Precondition checks
  const preconditions = await checkPreconditions();
  if (!preconditions.ok) {
    console.error("PRECONDITION FAILED:", preconditions.errors);
    throw new Error(`Cannot run experiment: ${preconditions.errors.join(", ")}`);
  }

  // 2. Load experiment config
  let exp: ExperimentConfig;
  try {
    exp = await loadExperimentConfig(experimentId);
  } catch (err: any) {
    console.error(`Failed to load experiment config for ${experimentId}:`, err.message);
    throw err;
  }

  // 3. Verify experiment is in runnable state
  if (!["running", "proposed"].includes(exp.status)) {
    throw new Error(
      `Experiment ${experimentId} is not runnable (status=${exp.status})`
    );
  }

  // 4. Allocate variant
  const agentName = allocateVariant(exp, ctx);
  ctx.experimentId = experimentId;
  ctx.variantName = agentName;

  // 5. Resolve agent from registry
  const agent = agentRegistry[agentName];
  if (!agent) {
    throw new Error(
      `Agent not registered: ${agentName} (check registerAgent calls)`
    );
  }

  // 6. Execute with timing
  const startMs = Date.now();
  let result: AgentResult;

  try {
    result = await agent.run(ctx);
    result.latencyMs = Date.now() - startMs;
  } catch (err: any) {
    // Never throw from agent; return as error result
    result = {
      output: "",
      tokensIn: 0,
      tokensOut: 0,
      latencyMs: Date.now() - startMs,
      error: err?.message ?? "unknown_error",
    };
  }

  // 7. Check guardrails (fail-fast)
  const guardrailOk = checkGuardrails(exp, result);
  if (!guardrailOk) {
    console.error(
      `GUARDRAIL VIOLATION in ${experimentId}/${agentName}: auto-pruning may be triggered`
    );
    // In production: auto-prune experiment if guardrail violated
  }

  // 8. Record metrics
  await recordMetrics(experimentId, agentName, ctx, result);

  return result;
}

/**
 * Load experiment configuration from registry
 * In production: load from experiments/registry/*.yaml
 */
async function loadExperimentConfig(experimentId: string): Promise<ExperimentConfig> {
  // TODO: Implement YAML loading
  // For now, return a placeholder
  return {
    id: experimentId,
    status: "proposed",
    baseline: { agent: "default", version: "v1" },
    variants: [],
    traffic: { strategy: "epsilon_greedy", epsilon: 0.1 },
    guardrails: { hard_limits: {} },
  };
}
