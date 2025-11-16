import { readFileSync } from 'fs';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';
import { getGemini } from './gemini.js';
import { logger } from '../logger.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// Load prompt template at startup
const PROMPT_TEMPLATE_PATH = join(__dirname, '../../../prompts/h58-codereview-v1.txt');
let PROMPT_TEMPLATE: string;

try {
  PROMPT_TEMPLATE = readFileSync(PROMPT_TEMPLATE_PATH, 'utf-8');
  logger.info({ path: PROMPT_TEMPLATE_PATH }, 'Loaded H58 code review prompt template');
} catch (err) {
  logger.error({ err, path: PROMPT_TEMPLATE_PATH }, 'Failed to load prompt template');
  PROMPT_TEMPLATE = '';
}

export interface CodeReviewInput {
  codeDiff: string;
  metadata?: {
    prNumber?: number;
    repository?: string;
    author?: string;
  };
}

export interface CodeReviewMetrics {
  latencyMs: number;
  tokenCount?: number;
  estimatedCostUsd?: number;
}

export interface CodeReviewResult {
  summary: string;
  criticalIssues: string[];
  majorIssues: string[];
  minorIssues: string[];
  strengths: string[];
  recommendation: 'APPROVE' | 'APPROVE_WITH_COMMENTS' | 'REQUEST_CHANGES';
  rawResponse: string;
  metrics: CodeReviewMetrics;
}

/**
 * CodeReviewAgent: H58 Experiment Implementation
 *
 * Uses GEMINI_PRO to provide AI-powered code review feedback.
 * Tracks metrics: latency_ms_p95, token_cost_usd, manual_review_time_savings_min
 *
 * Guardrails (from h58-ai-code-review.yaml):
 * - latency_ms_p95 < 5000ms
 * - token_cost_usd_per_review < $0.05
 * - regression_rate_p95 < 0.01
 */
export class CodeReviewAgent {
  private model: string = 'gemini-1.5-pro'; // GEMINI_PRO as specified in H58

  /**
   * Reviews code changes and returns structured feedback
   */
  async review(input: CodeReviewInput): Promise<CodeReviewResult> {
    const startTime = Date.now();

    if (!PROMPT_TEMPLATE) {
      throw new Error('Code review prompt template not loaded');
    }

    const gemini = getGemini();
    if (!gemini) {
      throw new Error('Gemini client not initialized - GEMINI_API_KEY missing');
    }

    try {
      // Substitute code diff into prompt template
      const prompt = PROMPT_TEMPLATE.replace('{{CODE_DIFF}}', input.codeDiff);

      // Call Gemini API
      const model = gemini.getGenerativeModel({ model: this.model });
      const result = await model.generateContent(prompt);
      const response = result.response.text();

      const latencyMs = Date.now() - startTime;

      // Parse the structured response
      const parsed = this.parseResponse(response);

      // Estimate token cost (approximate: Gemini Pro is ~$0.00025/1K tokens)
      // For a typical code review, assume ~2000 tokens input + 1000 tokens output = 3000 tokens
      const estimatedTokens = Math.ceil((prompt.length + response.length) / 4); // rough estimate: 1 token ≈ 4 chars
      const estimatedCostUsd = (estimatedTokens / 1000) * 0.00025;

      logger.info({
        latencyMs,
        estimatedTokens,
        estimatedCostUsd,
        prNumber: input.metadata?.prNumber,
        recommendation: parsed.recommendation
      }, 'Code review completed');

      // Validate against H58 guardrails
      if (latencyMs > 5000) {
        logger.warn({ latencyMs }, 'H58 guardrail violation: latency_ms_p95 exceeded');
      }
      if (estimatedCostUsd > 0.05) {
        logger.warn({ estimatedCostUsd }, 'H58 guardrail violation: token_cost_usd exceeded');
      }

      return {
        ...parsed,
        rawResponse: response,
        metrics: {
          latencyMs,
          tokenCount: estimatedTokens,
          estimatedCostUsd
        }
      };
    } catch (err) {
      const latencyMs = Date.now() - startTime;
      logger.error({ err, latencyMs, prNumber: input.metadata?.prNumber }, 'Code review failed');
      throw new Error(`Code review failed: ${err instanceof Error ? err.message : 'Unknown error'}`);
    }
  }

  /**
   * Parses the Gemini response into structured format
   */
  private parseResponse(response: string): Omit<CodeReviewResult, 'rawResponse' | 'metrics'> {
    const result: Omit<CodeReviewResult, 'rawResponse' | 'metrics'> = {
      summary: '',
      criticalIssues: [],
      majorIssues: [],
      minorIssues: [],
      strengths: [],
      recommendation: 'APPROVE_WITH_COMMENTS'
    };

    // Parse sections using regex
    const summaryMatch = response.match(/### Summary\s*\n([\s\S]*?)(?=###|$)/i);
    if (summaryMatch) {
      result.summary = summaryMatch[1].trim();
    }

    const criticalMatch = response.match(/### Critical Issues.*?\n([\s\S]*?)(?=###|$)/i);
    if (criticalMatch) {
      result.criticalIssues = this.extractIssues(criticalMatch[1]);
    }

    const majorMatch = response.match(/### Major Issues.*?\n([\s\S]*?)(?=###|$)/i);
    if (majorMatch) {
      result.majorIssues = this.extractIssues(majorMatch[1]);
    }

    const minorMatch = response.match(/### Minor Issues.*?\n([\s\S]*?)(?=###|$)/i);
    if (minorMatch) {
      result.minorIssues = this.extractIssues(minorMatch[1]);
    }

    const strengthsMatch = response.match(/### Strengths\s*\n([\s\S]*?)(?=###|$)/i);
    if (strengthsMatch) {
      result.strengths = this.extractIssues(strengthsMatch[1]);
    }

    const recommendationMatch = response.match(/### Recommendation\s*\n(APPROVE|APPROVE_WITH_COMMENTS|REQUEST_CHANGES)/i);
    if (recommendationMatch) {
      result.recommendation = recommendationMatch[1] as CodeReviewResult['recommendation'];
    }

    return result;
  }

  /**
   * Extracts bullet points from a section
   */
  private extractIssues(section: string): string[] {
    return section
      .split('\n')
      .map(line => line.trim())
      .filter(line => line.startsWith('-') || line.startsWith('*'))
      .map(line => line.replace(/^[-*]\s*/, '').trim())
      .filter(line => line.length > 0);
  }
}
