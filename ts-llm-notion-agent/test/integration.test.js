import { describe, it, expect, jest } from '@jest/globals';
import { SessionLogger } from "../src/notionHub.js";
import { Tracer } from "../src/tracing/langfuse.js";
import fs from "fs";
import path from "path";

jest.unmock('fs');

describe('TypeScript Agent Integration Tests', () => {
    const testLogDir = ".agent_logs_test";

    afterEach(() => {
        if (fs.existsSync(testLogDir)) {
            fs.rmSync(testLogDir, { recursive: true, force: true });
        }
    });

    it('SessionLogger should work', () => {
        const logger = new SessionLogger(testLogDir);
        expect(fs.existsSync(testLogDir)).toBe(true);
        logger.start("test session", "test", "gpt-4");
        expect(logger.sessionDir).not.toBeNull();
        logger.log("user", "hello");
        logger.finalize("final text");
        const last = logger.lastSessionDir();
        expect(last).toBe(logger.sessionDir);
    });

    it('Tracer should initialize without API keys', () => {
        const tracer = new Tracer();
        expect(tracer.started).toBe(false);
    });

    it('Tracer URL generation should work', () => {
        const url = Tracer.traceUrl("123");
        expect(url).toBeNull(); // No prefix configured
    });

    it('File operations sanity check', () => {
        const testFile = ".test_file.txt";
        const content = "hello world";
        fs.writeFileSync(testFile, content, "utf-8");
        const readContent = fs.readFileSync(testFile, "utf-8");
        expect(readContent).toBe(content);
        fs.unlinkSync(testFile);
        expect(fs.existsSync(testFile)).toBe(false);
    });
});
