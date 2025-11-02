import { describe, it, expect, beforeEach } from 'vitest';
import fs from "node:fs";
import path from "node:path";
import { SessionLogger } from "../src/notionHub";
import { Tracer } from "../src/tracing/langfuse";

const testDir = "/tmp/ts-agent-test";

describe('TypeScript Agent Integration Tests', () => {
  beforeEach(() => {
    // Clean up test directory
    if (fs.existsSync(testDir)) {
      fs.rmSync(testDir, { recursive: true, force: true });
    }
  });

  it('should test SessionLogger functionality', () => {
    console.log("📝 Testing SessionLogger...");
    const logger = new SessionLogger(testDir);
    logger.start("Test Session", "Integration Test", "gpt-4o-mini", "/test/repo");
    logger.log("user", "Test user message");
    logger.log("assistant", "Test assistant response");
    logger.event("test_event", { test: "data" });
    logger.finalize("Test session completed");
    
    const lastDir = logger.lastSessionDir();
    expect(lastDir).toBeTruthy();
    expect(fs.existsSync(path.join(lastDir!, "transcript.md"))).toBe(true);
    
    console.log("✅ SessionLogger: PASS");
  });

  it('should test Tracer initialization', () => {
    console.log("🔍 Testing Tracer (without API keys)...");
    const tracer = new Tracer();
    expect(tracer).toBeDefined();
    console.log(`✅ Tracer initialized: ${tracer.started ? "started" : "not started"}`);
  });

  it('should test Trace URL generation', () => {
    const testTraceId = "test-trace-123";
    const traceUrl = Tracer.traceUrl(testTraceId);
    // Should not crash, may return null if no prefix configured
    expect(typeof traceUrl === 'string' || traceUrl === null).toBe(true);
    console.log(`✅ Trace URL generation: ${traceUrl ? "PASS" : "PASS (no prefix configured)"}`);
  });

  it('should test file operations', () => {
    console.log("📁 Testing file operations...");
    const testFile = path.join(testDir, "test.txt");
    const testContent = "Hello from TypeScript Agent Test!";
    
    // Create directory if it doesn't exist
    fs.mkdirSync(testDir, { recursive: true });
    fs.writeFileSync(testFile, testContent);
    
    expect(fs.existsSync(testFile)).toBe(true);
    expect(fs.readFileSync(testFile, "utf-8")).toBe(testContent);
    console.log("✅ File operations: PASS");
  });
});