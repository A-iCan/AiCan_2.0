import fs from "node:fs";
import path from "node:path";
import { SessionLogger } from "../src/notionHub.js";
import { Tracer } from "../src/tracing/langfuse.js";
import { describe, it, expect } from "@jest/globals";

const testDir = "/tmp/ts-agent-test";

describe("Integration Tests", () => {
  it("should run integration tests successfully", () => {
    // Test 1: SessionLogger
    const logger = new SessionLogger(testDir);
    logger.start("Test Session", "Integration Test", "gpt-4o-mini", "/test/repo");
    logger.log("user", "Test user message");
    logger.log("assistant", "Test assistant response");
    logger.event("test_event", { test: "data" });
    logger.finalize("Test session completed");

    const lastDir = logger.lastSessionDir();
    expect(lastDir).not.toBeNull();
    expect(fs.existsSync(path.join(lastDir, "transcript.md"))).toBe(true);

    // Test 2: Tracer (without API keys)
    const tracer = new Tracer();
    expect(tracer.started).toBe(false);

    // Test 3: Trace URL generation
    const testTraceId = "test-trace-123";
    const traceUrl = Tracer.traceUrl(testTraceId);
    expect(traceUrl).toBeNull(); // No prefix configured

    // Test 4: File operations
    const testFile = path.join(testDir, "test.txt");
    const testContent = "Hello from TypeScript Agent Test!";
    fs.writeFileSync(testFile, testContent);

    expect(fs.existsSync(testFile)).toBe(true);
    expect(fs.readFileSync(testFile, "utf-8")).toBe(testContent);
  });
});
