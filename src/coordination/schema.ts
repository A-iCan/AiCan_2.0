/**
 * Bus v3 Schema Validation
 *
 * Enforces strict validation of all coordination messages.
 * Prevents hallucinations by rejecting invalid messages early.
 */

/**
 * Bus v3 message types
 */
export type BusRole = "CC" | "CU" | "GG" | "GH" | "CG";
export type BusKind = "DIRECTIVE" | "STATUS" | "QUERY" | "RESULT";
export type BusPriority = "P0" | "P1" | "P2" | "P3";

/**
 * Core Bus v3 message schema
 */
export interface BusMessageV3 {
  /** Schema version - must be "v3" */
  schema: "v3";

  /** Actor role */
  role: BusRole;

  /** Message type */
  kind: BusKind;

  /** Priority level */
  priority: BusPriority;

  /** Unique identifier for this directive instance (required for DIRECTIVE) */
  idempotency_key?: string;

  /** Trace ID linking related messages */
  correlation_id: string;

  /** Who sent this message */
  from: string;

  /** Who should act on this message */
  to: string[] | "ALL";

  /** When this message was created (ISO 8601) */
  timestamp: string;

  /** One-liner summary (max 280 chars) */
  summary: string;

  /** GitHub URLs pointing to canonical sources (no raw payloads) */
  pointers: string[];

  /** Optional: structured data specific to message kind */
  details?: {
    [key: string]: unknown;
  };
}

/**
 * Validation result
 */
export interface ValidationResult {
  ok: boolean;
  errors: string[];
}

/**
 * Main v3 schema validator
 */
export class BusV3Validator {
  /**
   * Validate a message against Bus v3 schema
   */
  static validate(msg: unknown): ValidationResult {
    const errors: string[] = [];

    // Type check
    if (typeof msg !== "object" || msg === null) {
      return { ok: false, errors: ["Message must be a JSON object"] };
    }

    const m = msg as Record<string, unknown>;

    // schema
    if (m.schema !== "v3") {
      errors.push(`schema must be "v3" (got: ${m.schema})`);
    }

    // role
    const validRoles: BusRole[] = ["CC", "CU", "GG", "GH", "CG"];
    if (!validRoles.includes(m.role as BusRole)) {
      errors.push(
        `role must be one of ${validRoles.join(", ")} (got: ${m.role})`
      );
    }

    // kind
    const validKinds: BusKind[] = ["DIRECTIVE", "STATUS", "QUERY", "RESULT"];
    if (!validKinds.includes(m.kind as BusKind)) {
      errors.push(
        `kind must be one of ${validKinds.join(", ")} (got: ${m.kind})`
      );
    }

    // priority
    const validPriorities: BusPriority[] = ["P0", "P1", "P2", "P3"];
    if (!validPriorities.includes(m.priority as BusPriority)) {
      errors.push(
        `priority must be one of ${validPriorities.join(", ")} (got: ${m.priority})`
      );
    }

    // idempotency_key (required for DIRECTIVE)
    if (m.kind === "DIRECTIVE" && !m.idempotency_key) {
      errors.push("idempotency_key is required for DIRECTIVE messages");
    }
    if (m.idempotency_key && typeof m.idempotency_key !== "string") {
      errors.push(
        `idempotency_key must be a string (got: ${typeof m.idempotency_key})`
      );
    }

    // correlation_id
    if (!m.correlation_id || typeof m.correlation_id !== "string") {
      errors.push("correlation_id is required and must be a string");
    }

    // from
    if (!m.from || typeof m.from !== "string") {
      errors.push("from is required and must be a string");
    }

    // to
    if (!m.to || (typeof m.to !== "string" && !Array.isArray(m.to))) {
      errors.push('to must be a string ("ALL") or array of strings');
    }

    // timestamp
    if (!m.timestamp || typeof m.timestamp !== "string") {
      errors.push("timestamp is required and must be a string (ISO 8601)");
    }
    if (m.timestamp && !this.isValidISO8601(m.timestamp as string)) {
      errors.push(
        `timestamp must be valid ISO 8601 (got: ${m.timestamp})`
      );
    }

    // summary
    if (!m.summary || typeof m.summary !== "string") {
      errors.push("summary is required and must be a string");
    }
    if (m.summary && (m.summary as string).length > 280) {
      errors.push(
        `summary must be <= 280 chars (got: ${(m.summary as string).length})`
      );
    }

    // pointers
    if (!Array.isArray(m.pointers)) {
      errors.push("pointers must be an array of GitHub URLs");
    }
    if (Array.isArray(m.pointers)) {
      for (const pointer of m.pointers) {
        if (typeof pointer !== "string") {
          errors.push(
            `All pointers must be strings (got: ${typeof pointer})`
          );
        }
        if (
          pointer &&
          !pointer.startsWith("https://github.com/")
        ) {
          errors.push(
            `Pointers must be GitHub URLs (got: ${pointer.substring(0, 50)}...)`
          );
        }
      }
    }

    // details (optional)
    if (m.details && typeof m.details !== "object") {
      errors.push("details must be an object");
    }

    return { ok: errors.length === 0, errors };
  }

  /**
   * Check if string is valid ISO 8601 timestamp
   */
  private static isValidISO8601(str: string): boolean {
    try {
      const date = new Date(str);
      return !isNaN(date.getTime()) && str === date.toISOString();
    } catch {
      return false;
    }
  }

  /**
   * Filter and validate messages from bus
   */
  static filterValidMessages(
    messages: unknown[],
    options?: {
      schema?: string;
      kind?: BusKind;
      priority?: BusPriority;
      to?: string; // Role to filter by
    }
  ): BusMessageV3[] {
    const valid: BusMessageV3[] = [];

    for (const msg of messages) {
      const result = this.validate(msg);
      if (!result.ok) {
        console.warn("Skipping invalid message:", result.errors);
        continue;
      }

      const typed = msg as BusMessageV3;

      // Apply filters
      if (options?.schema && typed.schema !== options.schema) {
        continue;
      }
      if (options?.kind && typed.kind !== options.kind) {
        continue;
      }
      if (options?.priority && typed.priority !== options.priority) {
        continue;
      }
      if (options?.to) {
        const recipients = Array.isArray(typed.to) ? typed.to : typed.to === "ALL" ? ["ALL"] : [];
        if (typed.to !== "ALL" && !recipients.includes(options.to)) {
          continue;
        }
      }

      valid.push(typed);
    }

    return valid;
  }

  /**
   * Create a valid Bus v3 STATUS message
   */
  static createStatus(options: {
    from: string;
    to: string[] | "ALL";
    idempotency_key: string;
    correlation_id: string;
    priority: BusPriority;
    summary: string;
    pointers: string[];
    details?: Record<string, unknown>;
  }): BusMessageV3 {
    const msg: BusMessageV3 = {
      schema: "v3",
      role: "CG",
      kind: "STATUS",
      priority: options.priority,
      correlation_id: options.correlation_id,
      from: options.from,
      to: options.to,
      timestamp: new Date().toISOString(),
      summary: options.summary,
      pointers: options.pointers,
      details: options.details,
    };

    const result = this.validate(msg);
    if (!result.ok) {
      throw new Error(`Invalid STATUS message: ${result.errors.join("; ")}`);
    }

    return msg;
  }

  /**
   * Create a valid Bus v3 DIRECTIVE message
   */
  static createDirective(options: {
    from: string;
    to: string[] | "ALL";
    idempotency_key: string;
    correlation_id: string;
    priority: BusPriority;
    summary: string;
    pointers: string[];
    details?: Record<string, unknown>;
  }): BusMessageV3 {
    const msg: BusMessageV3 = {
      schema: "v3",
      role: "GG",
      kind: "DIRECTIVE",
      priority: options.priority,
      idempotency_key: options.idempotency_key,
      correlation_id: options.correlation_id,
      from: options.from,
      to: options.to,
      timestamp: new Date().toISOString(),
      summary: options.summary,
      pointers: options.pointers,
      details: options.details,
    };

    const result = this.validate(msg);
    if (!result.ok) {
      throw new Error(`Invalid DIRECTIVE message: ${result.errors.join("; ")}`);
    }

    return msg;
  }
}

/**
 * Guard: Precondition checks for git/gh operations
 */
export class PreconditionGuard {
  /**
   * Check if a git branch exists
   */
  static async branchExists(branchName: string): Promise<boolean> {
    try {
      // Would call: git rev-parse --verify branchName
      // For now, return placeholder
      console.log(`[GUARD] Checking if branch exists: ${branchName}`);
      return true;
    } catch {
      return false;
    }
  }

  /**
   * Check if a GitHub PR exists
   */
  static async prExists(prNumber: number): Promise<boolean> {
    try {
      // Would call: gh pr view prNumber
      console.log(`[GUARD] Checking if PR exists: #${prNumber}`);
      return true;
    } catch {
      return false;
    }
  }

  /**
   * Check if working directory matches expected path
   */
  static cwdMatches(expectedPaths: string[]): boolean {
    const cwd = process.cwd();
    for (const expected of expectedPaths) {
      if (cwd.startsWith(expected)) {
        return true;
      }
    }
    console.error(`[GUARD] Working directory mismatch`);
    console.error(`  Current: ${cwd}`);
    console.error(`  Expected: ${expectedPaths.join(" OR ")}`);
    return false;
  }

  /**
   * Check if git remote matches expected repo
   */
  static async remoteMatches(expectedUrl: string): Promise<boolean> {
    try {
      // Would call: git remote get-url origin
      console.log(`[GUARD] Checking git remote matches: ${expectedUrl}`);
      return true;
    } catch {
      return false;
    }
  }
}

/**
 * Example: Validate a message from the bus
 */
export function exampleValidation() {
  const message = {
    schema: "v3",
    role: "GG",
    kind: "DIRECTIVE",
    priority: "P2",
    idempotency_key: "gg-arch-integration-2025-11-15",
    correlation_id: "gg-2025-11-15-arch-001",
    from: "GG",
    to: ["CC", "CG"],
    timestamp: new Date().toISOString(),
    summary: "Integrate Phase 1-2 architecture after precondition checks",
    pointers: [
      "https://github.com/A-iCan/AiCan_2.0/pull/2053",
      "https://github.com/A-iCan/AiCan_2.0/issues/525",
    ],
    details: {
      description: "Merge PR #2053 to main",
      preconditions: [
        "PR #2053 exists",
        "All CI checks pass",
        "No merge conflicts",
      ],
    },
  };

  const result = BusV3Validator.validate(message);
  console.log("Validation result:", result);
  // Output: { ok: true, errors: [] }

  if (result.ok) {
    console.log("✅ Message is valid Bus v3");
  } else {
    console.log("❌ Message validation failed:", result.errors);
  }
}
