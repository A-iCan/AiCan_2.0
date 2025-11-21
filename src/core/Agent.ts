/**
 * Core Agent Interface for [A]iCan Experiment Framework
 *
 * Every agent implementation (code review, summarization, retrieval, etc.)
 * must conform to this interface to be compatible with the experiment runner.
 */

export interface EvaluationContext {
  /** Unique identifier for this request */
  requestId: string;

  /** Experiment ID if running under experiment framework */
  experimentId?: string;

  /** Variant name if running a variant */
  variantName?: string;

  /** Input data for the agent */
  inputs: Record<string, unknown>;

  /** Additional metadata (user ID, request source, etc.) */
  metadata: Record<string, unknown>;
}

export interface AgentResult {
  /** Main output from the agent */
  output: string;

  /** Tokens consumed from input model */
  tokensIn: number;

  /** Tokens generated in output */
  tokensOut: number;

  /** Time to complete in milliseconds */
  latencyMs: number;

  /** Error message if execution failed */
  error?: string;
}

/**
 * Base interface all agents must implement.
 *
 * Example implementation:
 *
 * ```ts
 * class AiCodeReviewAgent implements Agent {
 *   name = "aiCodeReview";
 *
 *   async run(ctx: EvaluationContext): Promise<AgentResult> {
 *     const startMs = Date.now();
 *     try {
 *       const result = await this.callClaudeAPI(ctx.inputs);
 *       return {
 *         output: result.text,
 *         tokensIn: result.tokensIn,
 *         tokensOut: result.tokensOut,
 *         latencyMs: Date.now() - startMs,
 *       };
 *     } catch (err) {
 *       return {
 *         output: "",
 *         tokensIn: 0,
 *         tokensOut: 0,
 *         latencyMs: Date.now() - startMs,
 *         error: err?.message,
 *       };
 *     }
 *   }
 * }
 * ```
 */
export interface Agent {
  /** Human-readable name of this agent */
  name: string;

  /**
   * Execute the agent with given context.
   *
   * Must:
   * - Complete within configured timeout
   * - Return AgentResult with all metrics filled
   * - Never throw; return error in result.error instead
   */
  run(ctx: EvaluationContext): Promise<AgentResult>;
}
