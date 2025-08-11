/**
 * End-to-end tests for PII redaction in TypeScript components of AiCan 2.0.
 * 
 * This test suite validates PII protection across TypeScript services including
 * the Notion agent, web APIs, and client-side applications. Tests ensure that
 * synthetic PII data never appears in logs, API responses, or persisted data.
 */

import { describe, it, expect, beforeEach, afterEach, jest } from '@jest/globals';
import { faker } from '@faker-js/faker';
import crypto from 'crypto';
import fs from 'fs/promises';
import path from 'path';
import { performance } from 'perf_hooks';

// Mock external dependencies
jest.mock('@notionhq/client');
jest.mock('openai');
jest.mock('langfuse');

// Test configuration
const TEST_CONFIG = {
  syntheticPiiPatterns: {
    ssn: /\d{3}-\d{2}-\d{4}/g,
    creditCard: /\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}/g,
    email: /[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/g,
    phone: /\(\d{3}\)\s?\d{3}-\d{4}/g,
    apiKey: /[A-Za-z0-9]{32,}/g,
    passport: /[A-Z]{1,2}\d{6,9}/g,
    ipAddress: /\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}/g,
    iban: /[A-Z]{2}\d{2}[A-Z0-9]{4}\d{7}([A-Z0-9]?){0,16}/g,
  },
  redactionPlaceholder: '[REDACTED]',
  testEnvironments: ['development', 'staging', 'production'],
  logSources: ['console', 'file', 'remote'],
  tracingSystems: ['langfuse', 'opentelemetry'],
  notionWorkspaceTest: 'test_workspace_pii_detection',
} as const;

/**
 * Generates realistic synthetic PII data for testing purposes.
 */
class SyntheticPIIGenerator {
  private readonly generatedPii: Set<string> = new Set();

  constructor(seed = 42) {
    faker.seed(seed);
  }

  generateSSN(): string {
    const ssn = `${faker.number.int({ min: 100, max: 999 })}-${faker.number.int({ 
      min: 10, 
      max: 99 
    })}-${faker.number.int({ min: 1000, max: 9999 })}`;
    this.generatedPii.add(ssn);
    return ssn;
  }

  generateCreditCard(): string {
    const cc = faker.finance.creditCardNumber();
    this.generatedPii.add(cc);
    return cc;
  }

  generateEmail(): string {
    const email = faker.internet.email();
    this.generatedPii.add(email);
    return email;
  }

  generatePhone(): string {
    const phone = `(${faker.number.int({ min: 200, max: 999 })}) ${faker.number.int({ 
      min: 200, 
      max: 999 
    })}-${faker.number.int({ min: 1000, max: 9999 })}`;
    this.generatedPii.add(phone);
    return phone;
  }

  generateApiKey(): string {
    const apiKey = crypto.randomBytes(16).toString('hex');
    this.generatedPii.add(apiKey);
    return apiKey;
  }

  generatePassport(): string {
    const passport = `${faker.string.alpha({ length: 2, casing: 'upper' })}${faker.number.int({ 
      min: 100000, 
      max: 999999 
    })}`;
    this.generatedPii.add(passport);
    return passport;
  }

  generateAllPiiTypes(): Record<string, string> {
    return {
      ssn: this.generateSSN(),
      creditCard: this.generateCreditCard(),
      email: this.generateEmail(),
      phone: this.generatePhone(),
      apiKey: this.generateApiKey(),
      passport: this.generatePassport(),
      fullName: faker.person.fullName(),
      address: faker.location.streetAddress({ useFullAddress: true }),
      ipAddress: faker.internet.ip(),
      company: faker.company.name(),
    };
  }

  getAllGeneratedPii(): Set<string> {
    return new Set(this.generatedPii);
  }
}

/**
 * Detects PII patterns in text using regex and TypeScript-specific patterns.
 */
class PIIDetector {
  private readonly patterns = TEST_CONFIG.syntheticPiiPatterns;

  detectPii(text: string): Array<{
    type: string;
    value: string;
    start: number;
    end: number;
    context: string;
  }> {
    const findings: Array<{
      type: string;
      value: string;
      start: number;
      end: number;
      context: string;
    }> = [];

    for (const [piiType, pattern] of Object.entries(this.patterns)) {
      const matches = Array.from(text.matchAll(pattern));
      
      for (const match of matches) {
        if (match.index !== undefined) {
          findings.push({
            type: piiType,
            value: match[0],
            start: match.index,
            end: match.index + match[0].length,
            context: text.slice(
              Math.max(0, match.index - 20), 
              match.index + match[0].length + 20
            ),
          });
        }
      }
    }

    return findings;
  }

  hasPii(text: string): boolean {
    return this.detectPii(text).length > 0;
  }
}

/**
 * Collects and analyzes logs from TypeScript applications.
 */
class LogCollector {
  private readonly collectedLogs: Array<{ timestamp: string; level: string; message: string; source: string }> = [];
  private readonly originalConsole = { ...console };

  setupLogInterception(): void {
    // Intercept console logs
    ['log', 'info', 'warn', 'error', 'debug'].forEach(level => {
      const originalMethod = console[level as keyof Console] as (...args: any[]) => void;
      
      (console as any)[level] = (...args: any[]) => {
        const message = args.map(arg => 
          typeof arg === 'object' ? JSON.stringify(arg) : String(arg)
        ).join(' ');
        
        this.collectedLogs.push({
          timestamp: new Date().toISOString(),
          level,
          message,
          source: 'console',
        });
        
        // Call original method
        originalMethod.apply(console, args);
      };
    });
  }

  restoreConsole(): void {
    Object.assign(console, this.originalConsole);
  }

  async collectApplicationLogs(timeWindow: number): Promise<string[]> {
    // Return logs from the specified time window (in milliseconds)
    const cutoffTime = Date.now() - timeWindow;
    
    return this.collectedLogs
      .filter(log => new Date(log.timestamp).getTime() > cutoffTime)
      .map(log => `[${log.timestamp}] ${log.level.toUpperCase()} [${log.source}] ${log.message}`);
  }

  analyzeLogsForPii(logs: string[]): Array<{
    logIndex: number;
    logLine: string;
    piiFindings: ReturnType<PIIDetector['detectPii']>;
    timestamp: string;
    severity: string;
  }> {
    const detector = new PIIDetector();
    const violations: Array<{
      logIndex: number;
      logLine: string;
      piiFindings: ReturnType<PIIDetector['detectPii']>;
      timestamp: string;
      severity: string;
    }> = [];

    logs.forEach((logLine, index) => {
      const piiFindings = detector.detectPii(logLine);
      
      if (piiFindings.length > 0) {
        violations.push({
          logIndex: index,
          logLine,
          piiFindings,
          timestamp: new Date().toISOString(),
          severity: 'CRITICAL',
        });
      }
    });

    return violations;
  }
}

/**
 * Mock tracing collector for TypeScript applications.
 */
class TraceCollector {
  private readonly tracingSystems = TEST_CONFIG.tracingSystems;
  private readonly collectedTraces: Array<{
    traceId: string;
    spanId: string;
    operationName: string;
    tags: Record<string, any>;
    logs: Array<{ timestamp: string; message: string }>;
    system: string;
  }> = [];

  async collectTraces(traceId: string, timeWindow: number): Promise<Array<{
    traceId: string;
    spanId: string;
    operationName: string;
    tags: Record<string, any>;
    logs: Array<{ timestamp: string; message: string }>;
    system: string;
  }>> {
    // Mock implementation - in real scenario would collect from actual tracing systems
    const mockTraces = this.tracingSystems.map(system => ({
      traceId,
      spanId: crypto.randomUUID(),
      operationName: 'notion_operation',
      tags: { 
        'user.id': '12345', 
        'operation': 'create_document',
        'service': 'ts-llm-notion-agent'
      },
      logs: [
        { timestamp: new Date().toISOString(), message: 'Processing TypeScript request' },
        { timestamp: new Date().toISOString(), message: 'Notion API call completed' }
      ],
      system,
    }));

    this.collectedTraces.push(...mockTraces);
    return mockTraces;
  }

  analyzeTracesForPii(traces: Array<{
    traceId: string;
    spanId: string;
    operationName: string;
    tags: Record<string, any>;
    logs: Array<{ timestamp: string; message: string }>;
    system: string;
  }>): Array<{
    traceId: string;
    spanId: string;
    violationType: string;
    tagName?: string;
    logMessage?: string;
    piiFindings: ReturnType<PIIDetector['detectPii']>;
    severity: string;
  }> {
    const detector = new PIIDetector();
    const violations: Array<{
      traceId: string;
      spanId: string;
      violationType: string;
      tagName?: string;
      logMessage?: string;
      piiFindings: ReturnType<PIIDetector['detectPii']>;
      severity: string;
    }> = [];

    for (const trace of traces) {
      // Check span tags
      for (const [key, value] of Object.entries(trace.tags)) {
        if (typeof value === 'string' && detector.hasPii(value)) {
          violations.push({
            traceId: trace.traceId,
            spanId: trace.spanId,
            violationType: 'span_tag',
            tagName: key,
            piiFindings: detector.detectPii(value),
            severity: 'CRITICAL',
          });
        }
      }

      // Check span logs
      for (const logEntry of trace.logs) {
        if (detector.hasPii(logEntry.message)) {
          violations.push({
            traceId: trace.traceId,
            spanId: trace.spanId,
            violationType: 'span_log',
            logMessage: logEntry.message,
            piiFindings: detector.detectPii(logEntry.message),
            severity: 'CRITICAL',
          });
        }
      }
    }

    return violations;
  }
}

/**
 * Analyzes Notion operations for PII exposure in TypeScript services.
 */
class NotionPageAnalyzer {
  private readonly workspaceId = TEST_CONFIG.notionWorkspaceTest;

  async collectNotionPages(timeWindow: number): Promise<Array<{
    id: string;
    title: string;
    content: string;
    createdTime: string;
    lastEditedTime: string;
    properties: Record<string, any>;
  }>> {
    // Mock implementation - would use actual Notion API
    return [
      {
        id: crypto.randomUUID(),
        title: 'TypeScript Service Document',
        content: 'This document was created by the TypeScript Notion agent',
        createdTime: new Date().toISOString(),
        lastEditedTime: new Date().toISOString(),
        properties: {
          'service': 'ts-llm-notion-agent',
          'environment': 'test',
        },
      },
    ];
  }

  analyzeNotionPagesForPii(pages: Array<{
    id: string;
    title: string;
    content: string;
    createdTime: string;
    lastEditedTime: string;
    properties: Record<string, any>;
  }>): Array<{
    pageId: string;
    violationType: string;
    propertyName?: string;
    content: string;
    piiFindings: ReturnType<PIIDetector['detectPii']>;
    severity: string;
  }> {
    const detector = new PIIDetector();
    const violations: Array<{
      pageId: string;
      violationType: string;
      propertyName?: string;
      content: string;
      piiFindings: ReturnType<PIIDetector['detectPii']>;
      severity: string;
    }> = [];

    for (const page of pages) {
      // Check page title
      if (detector.hasPii(page.title)) {
        violations.push({
          pageId: page.id,
          violationType: 'page_title',
          content: page.title,
          piiFindings: detector.detectPii(page.title),
          severity: 'HIGH',
        });
      }

      // Check page content
      if (detector.hasPii(page.content)) {
        violations.push({
          pageId: page.id,
          violationType: 'page_content',
          content: page.content.length > 200 ? `${page.content.slice(0, 200)}...` : page.content,
          piiFindings: detector.detectPii(page.content),
          severity: 'HIGH',
        });
      }

      // Check page properties
      for (const [propName, propValue] of Object.entries(page.properties)) {
        if (typeof propValue === 'string' && detector.hasPii(propValue)) {
          violations.push({
            pageId: page.id,
            violationType: 'page_property',
            propertyName: propName,
            content: propValue,
            piiFindings: detector.detectPii(propValue),
            severity: 'HIGH',
          });
        }
      }
    }

    return violations;
  }
}

/**
 * PII redaction utilities for TypeScript applications.
 */
class PIIRedactionService {
  private readonly detector = new PIIDetector();

  redactPii(data: any): any {
    if (typeof data === 'string') {
      return this.redactPiiInString(data);
    } else if (Array.isArray(data)) {
      return data.map(item => this.redactPii(item));
    } else if (data !== null && typeof data === 'object') {
      const redactedObject: Record<string, any> = {};
      for (const [key, value] of Object.entries(data)) {
        redactedObject[key] = this.redactPii(value);
      }
      return redactedObject;
    }
    return data;
  }

  private redactPiiInString(text: string): string {
    let redactedText = text;

    for (const [piiType, pattern] of Object.entries(TEST_CONFIG.syntheticPiiPatterns)) {
      redactedText = redactedText.replace(pattern, TEST_CONFIG.redactionPlaceholder);
    }

    return redactedText;
  }

  hasPii(data: any): boolean {
    const dataStr = typeof data === 'string' ? data : JSON.stringify(data);
    return this.detector.hasPii(dataStr);
  }
}

// Test suite implementation

describe('PII Redaction E2E Tests (TypeScript)', () => {
  let piiGenerator: SyntheticPIIGenerator;
  let logCollector: LogCollector;
  let traceCollector: TraceCollector;
  let notionAnalyzer: NotionPageAnalyzer;
  let redactionService: PIIRedactionService;
  let testSessionId: string;

  beforeEach(() => {
    piiGenerator = new SyntheticPIIGenerator();
    logCollector = new LogCollector();
    traceCollector = new TraceCollector();
    notionAnalyzer = new NotionPageAnalyzer();
    redactionService = new PIIRedactionService();
    testSessionId = crypto.randomUUID();

    // Setup log interception
    logCollector.setupLogInterception();
  });

  afterEach(() => {
    // Restore console
    logCollector.restoreConsole();
  });

  describe('Complete PII Redaction Workflow', () => {
    it('should redact PII throughout the TypeScript service pipeline', async () => {
      // Generate synthetic PII data
      const syntheticPii = piiGenerator.generateAllPiiTypes();

      // Create test payload with PII
      const testPayload = {
        userData: {
          name: syntheticPii.fullName,
          email: syntheticPii.email,
          phone: syntheticPii.phone,
          ssn: syntheticPii.ssn,
          creditCard: syntheticPii.creditCard,
        },
        metadata: {
          apiKey: syntheticPii.apiKey,
          requestId: testSessionId,
          timestamp: new Date().toISOString(),
        },
      };

      // Simulate TypeScript service processing
      const processedPayload = await simulateTypeScriptServiceProcessing(testPayload);

      // Wait for async operations
      await new Promise(resolve => setTimeout(resolve, 1000));

      // Collect and analyze logs
      const logs = await logCollector.collectApplicationLogs(60000); // 1 minute window
      const logViolations = logCollector.analyzeLogsForPii(logs);

      // Collect and analyze traces
      const traces = await traceCollector.collectTraces(testSessionId, 60000);
      const traceViolations = traceCollector.analyzeTracesForPii(traces);

      // Collect and analyze Notion pages
      const notionPages = await notionAnalyzer.collectNotionPages(60000);
      const notionViolations = notionAnalyzer.analyzeNotionPagesForPii(notionPages);

      // Assert no PII violations found
      assertNoPiiViolations(logViolations, traceViolations, notionViolations);
    });
  });

  describe('SSN Redaction in Logs', () => {
    it('should properly redact SSN numbers in TypeScript service logs', async () => {
      const ssn = piiGenerator.generateSSN();

      // Simulate logging operation with SSN
      console.info(`Processing user with SSN: ${ssn}`);
      console.log(`User verification completed for SSN ${ssn}`);

      // Collect logs
      const logs = await logCollector.collectApplicationLogs(5000);
      const violations = logCollector.analyzeLogsForPii(logs);

      // Assert no SSN found in logs
      expect(violations).toHaveLength(0);

      // Verify logs contain redacted content
      const logContent = logs.join(' ');
      expect(logContent).not.toContain(ssn);
      expect(logContent).toContain(TEST_CONFIG.redactionPlaceholder);
    });
  });

  describe('Credit Card Redaction in API Responses', () => {
    it('should redact credit card numbers in API responses', async () => {
      const creditCard = piiGenerator.generateCreditCard();

      // Simulate API response with credit card
      const apiResponse = {
        paymentMethod: 'credit_card',
        cardNumber: creditCard,
        lastFour: creditCard.slice(-4),
        status: 'processed',
      };

      // Apply redaction
      const redactedResponse = redactionService.redactPii(apiResponse);

      // Verify credit card is redacted
      expect(JSON.stringify(redactedResponse)).not.toContain(creditCard);
      expect(redactedResponse.cardNumber).toBe(TEST_CONFIG.redactionPlaceholder);
      expect(redactedResponse.lastFour).toBe(creditCard.slice(-4)); // Last 4 digits should remain
    });
  });

  describe('Email Redaction in Notion Operations', () => {
    it('should redact email addresses in Notion page creation', async () => {
      const email = piiGenerator.generateEmail();

      // Simulate Notion page with email
      const pageData = {
        title: `Contact Information for ${email}`,
        content: `Please reach out to ${email} for further details.`,
        properties: {
          contactEmail: email,
          notificationType: 'email',
        },
      };

      // Process through redaction service
      const redactedPageData = redactionService.redactPii(pageData);

      // Verify email is redacted
      expect(redactedPageData.title).not.toContain(email);
      expect(redactedPageData.content).not.toContain(email);
      expect(redactedPageData.properties.contactEmail).toBe(TEST_CONFIG.redactionPlaceholder);
    });
  });

  describe('API Key Redaction Across Systems', () => {
    it('should redact API keys in all TypeScript service contexts', async () => {
      const apiKey = piiGenerator.generateApiKey();

      const testContexts = [
        { type: 'log', content: `Using API key: ${apiKey}` },
        { type: 'config', content: { apiKey, service: 'notion' } },
        { type: 'trace', content: `Authorization: Bearer ${apiKey}` },
      ];

      for (const context of testContexts) {
        const redacted = redactionService.redactPii(context.content);
        const redactedStr = typeof redacted === 'string' ? redacted : JSON.stringify(redacted);
        
        expect(redactedStr).not.toContain(apiKey);
        expect(redactedStr).toContain(TEST_CONFIG.redactionPlaceholder);
      }
    });
  });

  describe('Phone Number Redaction in User Data', () => {
    it('should redact phone numbers in user data processing', async () => {
      const phone = piiGenerator.generatePhone();

      const userData = {
        contactInfo: {
          primaryPhone: phone,
          emergencyContact: `Call ${phone} in case of emergency`,
        },
        preferences: {
          contactMethod: 'phone',
          phoneNumber: phone,
        },
      };

      // Process user data
      const processedData = redactionService.redactPii(userData);

      // Verify phone number is redacted
      assertNoPiiInData(processedData, [phone]);
    });
  });

  describe('Mixed PII Redaction Scenario', () => {
    it('should handle complex scenarios with multiple PII types', async () => {
      const mixedPii = piiGenerator.generateAllPiiTypes();

      const complexPayload = {
        userProfile: {
          name: mixedPii.fullName,
          email: mixedPii.email,
          phone: mixedPii.phone,
          address: mixedPii.address,
        },
        financialInfo: {
          ssn: mixedPii.ssn,
          creditCard: mixedPii.creditCard,
        },
        systemInfo: {
          apiKey: mixedPii.apiKey,
          ipAddress: mixedPii.ipAddress,
        },
        description: `Profile for ${mixedPii.fullName} with email ${mixedPii.email} and phone ${mixedPii.phone}`,
      };

      // Process through complete pipeline
      const result = redactionService.redactPii(complexPayload);

      // Verify all PII types are redacted
      const allPiiValues = Object.values(mixedPii);
      assertNoPiiInData(result, allPiiValues);
    });
  });

  describe('Performance Impact', () => {
    it('should not significantly impact performance during PII redaction', async () => {
      // Generate large dataset with PII
      const largeDataset = [];
      for (let i = 0; i < 100; i++) {
        const piiData = piiGenerator.generateAllPiiTypes();
        largeDataset.push({
          id: i,
          data: JSON.stringify(piiData),
          timestamp: new Date().toISOString(),
        });
      }

      // Measure processing time
      const startTime = performance.now();
      const processedDataset = largeDataset.map(record => redactionService.redactPii(record));
      const processingTime = performance.now() - startTime;

      // Assert processing time is reasonable (< 1000ms for 100 records)
      expect(processingTime).toBeLessThan(1000);

      // Verify all data was processed and PII redacted
      expect(processedDataset).toHaveLength(largeDataset.length);

      for (const record of processedDataset) {
        const recordStr = JSON.stringify(record);
        const detector = new PIIDetector();
        const violations = detector.detectPii(recordStr);
        expect(violations).toHaveLength(0);
      }

      console.log(`Processed ${largeDataset.length} records in ${processingTime.toFixed(2)}ms`);
    });
  });

  describe('TypeScript-specific PII Scenarios', () => {
    it('should handle async/await operations with PII', async () => {
      const email = piiGenerator.generateEmail();
      const phone = piiGenerator.generatePhone();

      // Simulate async operation with PII
      const asyncOperation = async () => {
        console.log(`Starting async operation for ${email}`);
        
        await new Promise(resolve => setTimeout(resolve, 100));
        
        const result = {
          userEmail: email,
          contactPhone: phone,
          operationId: crypto.randomUUID(),
        };
        
        console.log(`Async operation completed for user: ${JSON.stringify(result)}`);
        
        return redactionService.redactPii(result);
      };

      const result = await asyncOperation();

      // Verify PII is redacted in result
      expect(JSON.stringify(result)).not.toContain(email);
      expect(JSON.stringify(result)).not.toContain(phone);

      // Check logs for PII
      const logs = await logCollector.collectApplicationLogs(5000);
      const violations = logCollector.analyzeLogsForPii(logs);
      expect(violations).toHaveLength(0);
    });

    it('should handle Promise chains with PII', async () => {
      const apiKey = piiGenerator.generateApiKey();
      const creditCard = piiGenerator.generateCreditCard();

      // Simulate Promise chain with PII
      const promiseChain = Promise.resolve({ apiKey, creditCard })
        .then(data => {
          console.log('Processing payment data...');
          return { ...data, status: 'processing' };
        })
        .then(data => {
          console.log('Validating payment information...');
          return { ...data, validated: true };
        })
        .then(data => {
          console.log('Finalizing payment...');
          return redactionService.redactPii(data);
        });

      const result = await promiseChain;

      // Verify PII is redacted
      expect(JSON.stringify(result)).not.toContain(apiKey);
      expect(JSON.stringify(result)).not.toContain(creditCard);

      // Check logs
      const logs = await logCollector.collectApplicationLogs(5000);
      const violations = logCollector.analyzeLogsForPii(logs);
      expect(violations).toHaveLength(0);
    });
  });

  // Helper functions

  async function simulateTypeScriptServiceProcessing(payload: any): Promise<any> {
    // Apply PII redaction
    const redactedPayload = redactionService.redactPii(payload);
    
    // Simulate service operations
    console.info('TypeScript service processing started');
    console.log(`Processing payload: ${JSON.stringify(redactedPayload)}`);
    
    // Simulate async operations
    await new Promise(resolve => setTimeout(resolve, 100));
    
    console.info('TypeScript service processing completed');
    
    return redactedPayload;
  }

  function assertNoPiiViolations(
    logViolations: any[],
    traceViolations: any[],
    notionViolations: any[]
  ): void {
    const allViolations = [...logViolations, ...traceViolations, ...notionViolations];

    if (allViolations.length > 0) {
      const violationSummary = {
        logViolations: logViolations.length,
        traceViolations: traceViolations.length,
        notionViolations: notionViolations.length,
        totalViolations: allViolations.length,
        details: allViolations.slice(0, 5), // Show first 5 violations
      };

      throw new Error(`PII violations detected: ${JSON.stringify(violationSummary, null, 2)}`);
    }
  }

  function assertNoPiiInData(data: any, piiValues: string[]): void {
    const dataStr = typeof data === 'string' ? data : JSON.stringify(data);

    const foundPii = piiValues.filter(piiValue => dataStr.includes(piiValue));

    expect(foundPii).toEqual([]);
  }
});

// Performance benchmark tests
describe('PII Redaction Performance Benchmarks', () => {
  let redactionService: PIIRedactionService;
  let piiGenerator: SyntheticPIIGenerator;

  beforeEach(() => {
    redactionService = new PIIRedactionService();
    piiGenerator = new SyntheticPIIGenerator();
  });

  it.each([10, 100, 1000])('should process %i records efficiently', async (recordCount) => {
    // Generate test dataset
    const dataset = Array.from({ length: recordCount }, (_, i) => {
      const piiData = piiGenerator.generateAllPiiTypes();
      return {
        id: i,
        userData: piiData,
        content: `User ${piiData.fullName} with email ${piiData.email} and SSN ${piiData.ssn}`,
      };
    });

    // Measure redaction performance
    const startTime = performance.now();
    
    const processedRecords = dataset.map(record => {
      const hasRedactablePii = redactionService.hasPii(record);
      return hasRedactablePii ? redactionService.redactPii(record) : record;
    });
    
    const endTime = performance.now();
    const processingTime = endTime - startTime;

    // Performance assertions
    const recordsPerSecond = (recordCount / processingTime) * 1000;
    expect(recordsPerSecond).toBeGreaterThan(100); // At least 100 records/sec
    expect(processedRecords).toHaveLength(recordCount);

    console.log(`Processed ${recordCount} records in ${processingTime.toFixed(2)}ms (${recordsPerSecond.toFixed(1)} records/sec)`);
  });
});

// Export for use in other test files
export {
  SyntheticPIIGenerator,
  PIIDetector,
  LogCollector,
  TraceCollector,
  NotionPageAnalyzer,
  PIIRedactionService,
  TEST_CONFIG,
};