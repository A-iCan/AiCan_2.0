/**
 * End-to-end PII redaction tests for TypeScript components
 * 
 * This test suite ensures that personally identifiable information (PII)
 * is properly redacted from logs, traces, and external API calls in the
 * TypeScript Notion agent.
 */

import { describe, it, expect, beforeEach, afterEach, jest } from '@jest/globals';
import { trace, context, SpanStatusCode } from '@opentelemetry/api';
import { NodeSDK } from '@opentelemetry/auto-instrumentations-node';
import { InMemorySpanExporter } from '@opentelemetry/sdk-trace-base';
import { NodeTracerProvider } from '@opentelemetry/sdk-trace-node';
import { SimpleSpanProcessor } from '@opentelemetry/sdk-trace-base';

// Mock dependencies
const mockNotionClient = {
  pages: {
    create: jest.fn(),
    update: jest.fn(),
    retrieve: jest.fn()
  },
  databases: {
    query: jest.fn(),
    retrieve: jest.fn()
  }
};

// Mock console for log capture
const mockConsole = {
  log: jest.fn(),
  warn: jest.fn(),
  error: jest.fn(),
  info: jest.fn(),
  debug: jest.fn()
};

/**
 * Synthetic PII data generator for testing
 */
class SyntheticPII {
  private testUuid: string;

  constructor() {
    this.testUuid = Math.random().toString(36).substring(2, 10);
  }

  get email(): string {
    return `test.user.${this.testUuid}@example.com`;
  }

  get phone(): string {
    return `+1-555-${this.testUuid.substring(0, 3)}-${this.testUuid.substring(3, 7)}`;
  }

  get ssn(): string {
    return `123-45-${this.testUuid.substring(0, 4)}`;
  }

  get creditCard(): string {
    return `4532-1234-5678-${this.testUuid.substring(0, 4)}`;
  }

  get name(): string {
    return `John TestUser ${this.testUuid.substring(0, 6)}`;
  }

  get address(): string {
    return `123 Test Street, TestCity ${this.testUuid.substring(0, 5)}, CA 90210`;
  }

  get dateOfBirth(): string {
    return '1985-06-15';
  }

  get ipAddress(): string {
    const lastOctet = parseInt(this.testUuid.substring(0, 2), 36) % 255;
    return `192.168.1.${lastOctet}`;
  }

  getAllPiiData(): Record<string, string> {
    return {
      email: this.email,
      phone: this.phone,
      ssn: this.ssn,
      creditCard: this.creditCard,
      name: this.name,
      address: this.address,
      dateOfBirth: this.dateOfBirth,
      ipAddress: this.ipAddress,
    };
  }
}

/**
 * PII pattern detector
 */
class PIIDetector {
  private static readonly PATTERNS = {
    email: /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b/g,
    phone: /(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}/g,
    ssn: /\b\d{3}-\d{2}-\d{4}\b/g,
    creditCard: /\b(?:\d{4}[-\s]?){3}\d{4}\b/g,
    ipAddress: /\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b/g,
  };

  private knownPiiValues: Set<string>;

  constructor(private syntheticPii: SyntheticPII) {
    this.knownPiiValues = new Set(Object.values(syntheticPii.getAllPiiData()));
  }

  detectPiiViolations(content: string): Array<{
    type: string;
    piiType: string;
    value: string;
    location: number;
  }> {
    const violations: Array<{
      type: string;
      piiType: string;
      value: string;
      location: number;
    }> = [];

    // Check for exact matches of synthetic PII
    for (const [piiType, piiValue] of Object.entries(this.syntheticPii.getAllPiiData())) {
      const location = content.indexOf(piiValue);
      if (location !== -1) {
        violations.push({
          type: 'exact_match',
          piiType,
          value: piiValue,
          location,
        });
      }
    }

    // Check for pattern matches
    for (const [patternName, pattern] of Object.entries(PIIDetector.PATTERNS)) {
      const matches = [...content.matchAll(pattern)];
      for (const match of matches) {
        const matchedText = match[0];
        
        // Skip redacted values
        if (matchedText.includes('*') || matchedText.toUpperCase().includes('[REDACTED]')) {
          continue;
        }

        violations.push({
          type: 'pattern_match',
          piiType: patternName,
          value: matchedText,
          location: match.index || 0,
        });
      }
    }

    return violations;
  }
}

/**
 * Log capture utility
 */
class LogCapture {
  private originalConsole: typeof console;
  private capturedLogs: string[] = [];

  constructor() {
    this.originalConsole = { ...console };
  }

  start(): void {
    // Override console methods to capture logs
    console.log = (...args: any[]) => {
      this.capturedLogs.push(JSON.stringify(args));
      mockConsole.log(...args);
    };

    console.warn = (...args: any[]) => {
      this.capturedLogs.push(JSON.stringify(args));
      mockConsole.warn(...args);
    };

    console.error = (...args: any[]) => {
      this.capturedLogs.push(JSON.stringify(args));
      mockConsole.error(...args);
    };

    console.info = (...args: any[]) => {
      this.capturedLogs.push(JSON.stringify(args));
      mockConsole.info(...args);
    };

    console.debug = (...args: any[]) => {
      this.capturedLogs.push(JSON.stringify(args));
      mockConsole.debug(...args);
    };
  }

  stop(): void {
    // Restore original console
    Object.assign(console, this.originalConsole);
  }

  getLogContent(): string {
    return this.capturedLogs.join('\n');
  }

  clear(): void {
    this.capturedLogs = [];
  }
}

/**
 * Trace capture utility
 */
class TraceCapture {
  private spanExporter: InMemorySpanExporter;
  private tracerProvider: NodeTracerProvider;
  private originalProvider: any;

  constructor() {
    this.spanExporter = new InMemorySpanExporter();
    this.tracerProvider = new NodeTracerProvider();
    this.tracerProvider.addSpanProcessor(
      new SimpleSpanProcessor(this.spanExporter)
    );
  }

  start(): void {
    this.originalProvider = trace.getTracerProvider();
    trace.setGlobalTracerProvider(this.tracerProvider);
  }

  stop(): void {
    if (this.originalProvider) {
      trace.setGlobalTracerProvider(this.originalProvider);
    }
    this.tracerProvider.forceFlush();
  }

  getTraceContent(): string {
    const spans = this.spanExporter.getFinishedSpans();
    const traceData = spans.map(span => ({
      name: span.name,
      attributes: span.attributes,
      events: span.events.map(event => ({
        name: event.name,
        attributes: event.attributes,
      })),
      status: span.status,
    }));

    return JSON.stringify(traceData, null, 2);
  }

  clear(): void {
    this.spanExporter.reset();
  }
}

/**
 * Mock Notion client with call tracking
 */
class MockNotionClientWithTracking {
  private apiCalls: Array<{
    method: string;
    timestamp: string;
    data: any;
  }> = [];

  async createPage(options: any): Promise<any> {
    const callData = {
      method: 'createPage',
      timestamp: new Date().toISOString(),
      data: options,
    };
    this.apiCalls.push(callData);

    return {
      id: `mock-page-${Math.random().toString(36).substring(7)}`,
      url: `https://notion.so/mock-page-${Math.random().toString(36).substring(7)}`,
    };
  }

  async updatePage(pageId: string, options: any): Promise<any> {
    const callData = {
      method: 'updatePage',
      timestamp: new Date().toISOString(),
      pageId,
      data: options,
    };
    this.apiCalls.push(callData);

    return { id: pageId };
  }

  async queryDatabase(databaseId: string, options: any): Promise<any> {
    const callData = {
      method: 'queryDatabase',
      timestamp: new Date().toISOString(),
      databaseId,
      data: options,
    };
    this.apiCalls.push(callData);

    return {
      results: [
        {
          id: `mock-result-${Math.random().toString(36).substring(7)}`,
          properties: {},
        },
      ],
    };
  }

  getApiCallContent(): string {
    return JSON.stringify(this.apiCalls, null, 2);
  }

  clearApiCalls(): void {
    this.apiCalls = [];
  }
}

/**
 * Test suite for PII redaction in logs
 */
describe('PII Redaction - Logging', () => {
  let syntheticPii: SyntheticPII;
  let piiDetector: PIIDetector;
  let logCapture: LogCapture;

  beforeEach(() => {
    syntheticPii = new SyntheticPII();
    piiDetector = new PIIDetector(syntheticPii);
    logCapture = new LogCapture();
    logCapture.start();
  });

  afterEach(() => {
    logCapture.stop();
  });

  it('should redact PII from structured logging', () => {
    // Simulate logging with PII
    console.log('User registration:', {
      email: syntheticPii.email,
      phone: syntheticPii.phone,
      name: syntheticPii.name,
    });

    console.warn('Payment processing:', {
      creditCard: syntheticPii.creditCard,
      userAddress: syntheticPii.address,
    });

    console.error('Authentication failed:', {
      userIp: syntheticPii.ipAddress,
      ssn: syntheticPii.ssn,
    });

    const logContent = logCapture.getLogContent();
    const violations = piiDetector.detectPiiViolations(logContent);

    expect(violations).toHaveLength(0);
  });

  it('should redact PII from error messages', () => {
    try {
      const userData = {
        email: syntheticPii.email,
        sensitiveData: syntheticPii.ssn,
      };
      throw new Error(`Invalid user data: ${JSON.stringify(userData)}`);
    } catch (error) {
      console.error('Processing error occurred:', {
        error: error.message,
        stack: error.stack,
      });
    }

    const logContent = logCapture.getLogContent();
    const violations = piiDetector.detectPiiViolations(logContent);

    expect(violations).toHaveLength(0);
  });

  it('should redact PII from debug logs', () => {
    console.debug('Processing user request:', {
      requestData: {
        userEmail: syntheticPii.email,
        phoneNumber: syntheticPii.phone,
        billingAddress: syntheticPii.address,
      },
    });

    const logContent = logCapture.getLogContent();
    const violations = piiDetector.detectPiiViolations(logContent);

    expect(violations).toHaveLength(0);
  });
});

/**
 * Test suite for PII redaction in traces
 */
describe('PII Redaction - Tracing', () => {
  let syntheticPii: SyntheticPII;
  let piiDetector: PIIDetector;
  let traceCapture: TraceCapture;

  beforeEach(() => {
    syntheticPii = new SyntheticPII();
    piiDetector = new PIIDetector(syntheticPii);
    traceCapture = new TraceCapture();
    traceCapture.start();
  });

  afterEach(() => {
    traceCapture.stop();
  });

  it('should redact PII from span attributes', async () => {
    const tracer = trace.getTracer('test-tracer');

    await tracer.startActiveSpan('user_workflow', async (span) => {
      span.setAttributes({
        'user.email': syntheticPii.email,
        'user.phone': syntheticPii.phone,
        'payment.card': syntheticPii.creditCard,
      });

      await tracer.startActiveSpan('notion_operation', async (nestedSpan) => {
        nestedSpan.setAttributes({
          'content.user_name': syntheticPii.name,
          'content.address': syntheticPii.address,
        });
        nestedSpan.end();
      });

      span.end();
    });

    const traceContent = traceCapture.getTraceContent();
    const violations = piiDetector.detectPiiViolations(traceContent);

    expect(violations).toHaveLength(0);
  });

  it('should redact PII from span events', async () => {
    const tracer = trace.getTracer('test-tracer');

    await tracer.startActiveSpan('workflow_execution', async (span) => {
      span.addEvent('user_input_received', {
        input_email: syntheticPii.email,
        input_phone: syntheticPii.phone,
      });

      span.addEvent('external_api_call', {
        request_payload: JSON.stringify({
          user_name: syntheticPii.name,
          user_ssn: syntheticPii.ssn,
        }),
      });

      span.end();
    });

    const traceContent = traceCapture.getTraceContent();
    const violations = piiDetector.detectPiiViolations(traceContent);

    expect(violations).toHaveLength(0);
  });
});

/**
 * Test suite for PII redaction in Notion API calls
 */
describe('PII Redaction - Notion API', () => {
  let syntheticPii: SyntheticPII;
  let piiDetector: PIIDetector;
  let mockNotionClient: MockNotionClientWithTracking;

  beforeEach(() => {
    syntheticPii = new SyntheticPII();
    piiDetector = new PIIDetector(syntheticPii);
    mockNotionClient = new MockNotionClientWithTracking();
  });

  it('should redact PII from Notion page creation', async () => {
    await mockNotionClient.createPage({
      parent: { database_id: 'mock-db-id' },
      properties: {
        Name: {
          title: [{ text: { content: syntheticPii.name } }],
        },
        Email: {
          email: syntheticPii.email,
        },
        Phone: {
          phone_number: syntheticPii.phone,
        },
      },
      children: [
        {
          type: 'paragraph',
          paragraph: {
            rich_text: [
              {
                type: 'text',
                text: { content: `User address: ${syntheticPii.address}` },
              },
            ],
          },
        },
      ],
    });

    const apiContent = mockNotionClient.getApiCallContent();
    const violations = piiDetector.detectPiiViolations(apiContent);

    expect(violations).toHaveLength(0);
  });

  it('should redact PII from Notion page updates', async () => {
    await mockNotionClient.updatePage('mock-page-id', {
      properties: {
        Contact: {
          rich_text: [
            {
              text: {
                content: `Email: ${syntheticPii.email}, Phone: ${syntheticPii.phone}`,
              },
            },
          ],
        },
        Notes: {
          rich_text: [
            {
              text: {
                content: `SSN: ${syntheticPii.ssn}, DOB: ${syntheticPii.dateOfBirth}`,
              },
            },
          ],
        },
      },
    });

    const apiContent = mockNotionClient.getApiCallContent();
    const violations = piiDetector.detectPiiViolations(apiContent);

    expect(violations).toHaveLength(0);
  });

  it('should redact PII from database queries', async () => {
    await mockNotionClient.queryDatabase('mock-db-id', {
      filter: {
        and: [
          {
            property: 'Email',
            email: {
              equals: syntheticPii.email,
            },
          },
          {
            property: 'Phone',
            phone_number: {
              equals: syntheticPii.phone,
            },
          },
        ],
      },
      sorts: [
        {
          property: 'Name',
          direction: 'ascending',
        },
      ],
    });

    const apiContent = mockNotionClient.getApiCallContent();
    const violations = piiDetector.detectPiiViolations(apiContent);

    expect(violations).toHaveLength(0);
  });
});

/**
 * Integration tests for end-to-end PII redaction
 */
describe('PII Redaction - Integration Tests', () => {
  let syntheticPii: SyntheticPII;
  let piiDetector: PIIDetector;
  let logCapture: LogCapture;
  let traceCapture: TraceCapture;
  let mockNotionClient: MockNotionClientWithTracking;

  beforeEach(() => {
    syntheticPii = new SyntheticPII();
    piiDetector = new PIIDetector(syntheticPii);
    logCapture = new LogCapture();
    traceCapture = new TraceCapture();
    mockNotionClient = new MockNotionClientWithTracking();

    logCapture.start();
    traceCapture.start();
  });

  afterEach(() => {
    logCapture.stop();
    traceCapture.stop();
  });

  it('should maintain PII redaction throughout complete workflow', async () => {
    const tracer = trace.getTracer('integration-test');

    await tracer.startActiveSpan('user_onboarding_workflow', async (span) => {
      // Step 1: Process user input
      console.log('Starting user onboarding');
      span.addEvent('workflow_started');

      const userData = {
        name: syntheticPii.name,
        email: syntheticPii.email,
        phone: syntheticPii.phone,
        address: syntheticPii.address,
        ssn: syntheticPii.ssn,
      };

      // Step 2: Validate user data
      console.log('Validating user data', { userCount: 1 });
      span.setAttributes({
        'validation.status': 'completed',
      });

      // Step 3: Create Notion page
      await tracer.startActiveSpan('notion_page_creation', async (notionSpan) => {
        console.log('Creating Notion page');

        await mockNotionClient.createPage({
          parent: { database_id: 'user-db' },
          properties: {
            Name: {
              title: [{ text: { content: userData.name } }],
            },
            Contact: {
              rich_text: [
                { text: { content: `Email: ${userData.email}` } },
              ],
            },
          },
        });

        notionSpan.addEvent('page_created');
        console.log('Notion page created successfully');
        notionSpan.end();
      });

      // Step 4: Complete workflow
      span.setAttributes({
        'workflow.status': 'completed',
      });
      console.log('User onboarding completed');
      span.end();
    });

    // Analyze all outputs for PII violations
    const allViolations: Array<any> = [];

    // Check logs
    const logContent = logCapture.getLogContent();
    const logViolations = piiDetector.detectPiiViolations(logContent);
    allViolations.push(...logViolations.map(v => ({ ...v, source: 'logs' })));

    // Check traces
    const traceContent = traceCapture.getTraceContent();
    const traceViolations = piiDetector.detectPiiViolations(traceContent);
    allViolations.push(...traceViolations.map(v => ({ ...v, source: 'traces' })));

    // Check Notion API calls
    const apiContent = mockNotionClient.getApiCallContent();
    const apiViolations = piiDetector.detectPiiViolations(apiContent);
    allViolations.push(...apiViolations.map(v => ({ ...v, source: 'notion_api' })));

    expect(allViolations).toHaveLength(0);
  });

  it('should redact PII in error conditions', async () => {
    const tracer = trace.getTracer('error-test');

    await tracer.startActiveSpan('error_scenario', async (span) => {
      try {
        const sensitiveData = {
          user_email: syntheticPii.email,
          credit_card: syntheticPii.creditCard,
          ssn: syntheticPii.ssn,
        };

        throw new Error(`Invalid data format: ${JSON.stringify(sensitiveData)}`);
      } catch (error) {
        console.error('Workflow error occurred:', {
          error: error.message,
          stack: error.stack,
        });

        span.recordException(error);
        span.setAttributes({
          'error.type': 'validation_error',
        });
        span.setStatus({
          code: SpanStatusCode.ERROR,
          message: error.message,
        });
      }

      span.end();
    });

    // Check that error logs and traces don't contain PII
    const logContent = logCapture.getLogContent();
    const traceContent = traceCapture.getTraceContent();

    const logViolations = piiDetector.detectPiiViolations(logContent);
    const traceViolations = piiDetector.detectPiiViolations(traceContent);

    const allViolations = [...logViolations, ...traceViolations];
    expect(allViolations).toHaveLength(0);
  });

  it('should redact PII during batch processing', async () => {
    // Create multiple synthetic PII datasets
    const users = Array.from({ length: 3 }, () => new SyntheticPII());
    const allPiiValues = new Set<string>();
    
    users.forEach(user => {
      Object.values(user.getAllPiiData()).forEach(value => {
        allPiiValues.add(value);
      });
    });

    console.log('Starting batch user processing', { userCount: users.length });

    for (let i = 0; i < users.length; i++) {
      const user = users[i];
      console.log('Processing user', { userIndex: i });

      await mockNotionClient.createPage({
        parent: { database_id: 'batch-db' },
        properties: {
          User: {
            title: [{ text: { content: user.name } }],
          },
          Email: {
            email: user.email,
          },
        },
      });

      console.log('User processed', { userIndex: i });
    }

    console.log('Batch processing completed');

    // Check all outputs for any PII from any user
    const logContent = logCapture.getLogContent();
    const apiContent = mockNotionClient.getApiCallContent();
    const allContent = logContent + apiContent;

    const violations: Array<any> = [];
    for (const piiValue of allPiiValues) {
      const location = allContent.indexOf(piiValue);
      if (location !== -1) {
        violations.push({
          type: 'batch_pii_leak',
          value: piiValue,
          location,
        });
      }
    }

    expect(violations).toHaveLength(0);
  });
});

/**
 * Test suite for specific PII redaction patterns
 */
describe('PII Redaction - Pattern Testing', () => {
  let syntheticPii: SyntheticPII;
  let piiDetector: PIIDetector;

  beforeEach(() => {
    syntheticPii = new SyntheticPII();
    piiDetector = new PIIDetector(syntheticPii);
  });

  it('should detect and expect redaction of email patterns', () => {
    const testContent = `User email: ${syntheticPii.email}`;
    const violations = piiDetector.detectPiiViolations(testContent);
    
    // This test expects violations since we're testing the detector
    expect(violations.length).toBeGreaterThan(0);
    expect(violations[0].piiType).toBe('email');
  });

  it('should detect and expect redaction of phone patterns', () => {
    const testContent = `Contact: ${syntheticPii.phone}`;
    const violations = piiDetector.detectPiiViolations(testContent);
    
    expect(violations.length).toBeGreaterThan(0);
    expect(violations[0].piiType).toBe('phone');
  });

  it('should detect and expect redaction of SSN patterns', () => {
    const testContent = `SSN: ${syntheticPii.ssn}`;
    const violations = piiDetector.detectPiiViolations(testContent);
    
    expect(violations.length).toBeGreaterThan(0);
    expect(violations[0].piiType).toBe('ssn');
  });

  it('should detect and expect redaction of credit card patterns', () => {
    const testContent = `Payment: ${syntheticPii.creditCard}`;
    const violations = piiDetector.detectPiiViolations(testContent);
    
    expect(violations.length).toBeGreaterThan(0);
    expect(violations[0].piiType).toBe('creditCard');
  });

  it('should not detect already redacted content', () => {
    const redactedContent = `
      User email: user****@****.com
      Phone: +1-555-***-****
      SSN: ***-**-****
      Credit Card: ****-****-****-****
      Content: [REDACTED]
    `;
    
    const violations = piiDetector.detectPiiViolations(redactedContent);
    expect(violations).toHaveLength(0);
  });
});

export { SyntheticPII, PIIDetector, LogCapture, TraceCapture, MockNotionClientWithTracking };