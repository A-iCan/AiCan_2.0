/**
 * PII Redaction End-to-End Test Suite (TypeScript)
 * 
 * This test suite validates that Personal Identifiable Information (PII) never appears
 * in logs, traces, or external systems like Notion pages in the TypeScript components.
 * It injects synthetic PII and verifies comprehensive redaction across all system components.
 * 
 * Test Categories:
 * 1. Console Log Redaction - Ensures no PII in console output
 * 2. Notion API Redaction - Validates no PII reaches Notion API calls
 * 3. Error Handling Redaction - Ensures PII not leaked in error messages
 * 4. Memory/State Redaction - Checks application state doesn't retain PII
 * 5. Network Request Redaction - Verifies no PII in HTTP requests
 */

import { describe, it, expect, beforeEach, afterEach, jest } from '@jest/globals';
import * as fs from 'fs';
import * as path from 'path';

// Mock implementations for testing
interface NotionClient {
  pages: {
    create: (params: any) => Promise<any>;
    update: (params: any) => Promise<any>;
  };
  search: (params: any) => Promise<any>;
}

interface MockHttpRequest {
  method: string;
  url: string;
  headers: Record<string, string>;
  body?: any;
  timestamp: string;
}

interface PIIDetection {
  type: string;
  value: string;
  start: number;
  end: number;
  context: string;
}

interface TestResults {
  [category: string]: {
    scenariosTested: number;
    violationsFound: number;
    violations: any[];
    passed: boolean;
  };
}

/**
 * Generates realistic synthetic PII for testing
 */
class SyntheticPIIGenerator {
  static generateSSN(): string {
    // Use 900-99-9999 range (reserved for testing)
    const area = 900;
    const group = Math.floor(Math.random() * 90) + 10;
    const serial = Math.floor(Math.random() * 9000) + 1000;
    return `${area}-${group.toString().padStart(2, '0')}-${serial}`;
  }

  static generateCreditCard(): string {
    // Use 4000 0000 0000 series (test cards)
    return '4000 0000 0000 0002';
  }

  static generatePhone(): string {
    const exchange = Math.floor(Math.random() * 900) + 100;
    const number = Math.floor(Math.random() * 9000) + 1000;
    return `555-${exchange}-${number}`;
  }

  static generateEmail(): string {
    const domains = ['test.com', 'example.org', 'synthetic.net'];
    const name = `test_user_${Math.floor(Math.random() * 9000) + 1000}`;
    const domain = domains[Math.floor(Math.random() * domains.length)];
    return `${name}@${domain}`;
  }

  static generateAddress(): string {
    const street = Math.floor(Math.random() * 9900) + 100;
    const zip = Math.floor(Math.random() * 90000) + 10000;
    return `${street} Test Street, Anytown, ST ${zip}`;
  }

  static generateMedicalRecord(): string {
    const number = Math.floor(Math.random() * 900000) + 100000;
    return `MRN-${number}`;
  }

  static generateDriversLicense(): string {
    const number = Math.floor(Math.random() * 90000000) + 10000000;
    return `DL${number}`;
  }

  static generateAllPIITypes(): Record<string, string> {
    return {
      ssn: this.generateSSN(),
      creditCard: this.generateCreditCard(),
      phone: this.generatePhone(),
      email: this.generateEmail(),
      address: this.generateAddress(),
      medicalRecord: this.generateMedicalRecord(),
      driversLicense: this.generateDriversLicense(),
      fullName: 'John Q. TestPerson',
      dateOfBirth: '1985-03-15',
      bankAccount: '123456789012',
    };
  }
}

/**
 * Detects PII in text using comprehensive patterns
 */
class PIIDetector {
  private static readonly PATTERNS = {
    ssn: /\b\d{3}-\d{2}-\d{4}\b/g,
    creditCard: /\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b/g,
    phone: /\b\d{3}-\d{3}-\d{4}\b|\(\d{3}\)\s?\d{3}-\d{4}\b/g,
    email: /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b/g,
    medicalRecord: /\bMRN-\d{6,8}\b/g,
    driversLicense: /\bDL\d{8}\b/g,
    dateOfBirth: /\b\d{4}-\d{2}-\d{2}\b|\b\d{2}\/\d{2}\/\d{4}\b/g,
    bankAccount: /\b\d{10,12}\b/g,
  };

  static detectPII(text: string): PIIDetection[] {
    const findings: PIIDetection[] = [];

    Object.entries(this.PATTERNS).forEach(([piiType, pattern]) => {
      const regex = new RegExp(pattern.source, pattern.flags);
      let match;

      while ((match = regex.exec(text)) !== null) {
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
    });

    return findings;
  }

  static containsPII(text: string): boolean {
    return Object.values(this.PATTERNS).some(pattern => pattern.test(text));
  }
}

/**
 * Captures and analyzes console output for PII
 */
class ConsoleCapture {
  private capturedLogs: Array<{
    timestamp: string;
    level: string;
    message: string;
    args: any[];
  }> = [];

  private originalConsole: {
    log: typeof console.log;
    warn: typeof console.warn;
    error: typeof console.error;
    info: typeof console.info;
    debug: typeof console.debug;
  };

  constructor() {
    this.originalConsole = {
      log: console.log,
      warn: console.warn,
      error: console.error,
      info: console.info,
      debug: console.debug,
    };
  }

  startCapture(): void {
    console.log = this.createCaptureFunction('log');
    console.warn = this.createCaptureFunction('warn');
    console.error = this.createCaptureFunction('error');
    console.info = this.createCaptureFunction('info');
    console.debug = this.createCaptureFunction('debug');
  }

  stopCapture(): void {
    console.log = this.originalConsole.log;
    console.warn = this.originalConsole.warn;
    console.error = this.originalConsole.error;
    console.info = this.originalConsole.info;
    console.debug = this.originalConsole.debug;
  }

  private createCaptureFunction(level: string) {
    return (...args: any[]) => {
      const message = args.map(arg => 
        typeof arg === 'object' ? JSON.stringify(arg) : String(arg)
      ).join(' ');

      this.capturedLogs.push({
        timestamp: new Date().toISOString(),
        level,
        message,
        args,
      });

      // Still call original console function
      (this.originalConsole as any)[level](...args);
    };
  }

  getPIIViolations(): Array<{
    source: string;
    logEntry: any;
    piiFound: PIIDetection[];
  }> {
    const violations: Array<{
      source: string;
      logEntry: any;
      piiFound: PIIDetection[];
    }> = [];

    this.capturedLogs.forEach(logEntry => {
      // Check message
      const piiInMessage = PIIDetector.detectPII(logEntry.message);
      if (piiInMessage.length > 0) {
        violations.push({
          source: 'console_message',
          logEntry,
          piiFound: piiInMessage,
        });
      }

      // Check arguments
      const argsString = JSON.stringify(logEntry.args);
      const piiInArgs = PIIDetector.detectPII(argsString);
      if (piiInArgs.length > 0) {
        violations.push({
          source: 'console_arguments',
          logEntry,
          piiFound: piiInArgs,
        });
      }
    });

    return violations;
  }

  getCapturedLogs() {
    return [...this.capturedLogs];
  }
}

/**
 * Captures and analyzes HTTP requests for PII
 */
class HttpCapture {
  private capturedRequests: MockHttpRequest[] = [];

  startCapture(): void {
    // Mock fetch function to capture HTTP requests
    global.fetch = jest.fn().mockImplementation(async (url: string, options: any = {}) => {
      if (url.includes('notion.com') || url.includes('notion.so')) {
        this.capturedRequests.push({
          method: options.method || 'GET',
          url: url.toString(),
          headers: options.headers || {},
          body: options.body,
          timestamp: new Date().toISOString(),
        });
      }

      // Return mock successful response
      return {
        ok: true,
        status: 200,
        json: async () => ({ object: 'page', id: 'test-page-id' }),
        text: async () => '{"object": "page", "id": "test-page-id"}',
      };
    });
  }

  stopCapture(): void {
    jest.restoreAllMocks();
  }

  getPIIViolations(): Array<{
    source: string;
    request: MockHttpRequest;
    piiFound: PIIDetection[];
  }> {
    const violations: Array<{
      source: string;
      request: MockHttpRequest;
      piiFound: PIIDetection[];
    }> = [];

    this.capturedRequests.forEach(request => {
      // Check URL
      const piiInUrl = PIIDetector.detectPII(request.url);
      if (piiInUrl.length > 0) {
        violations.push({
          source: 'http_url',
          request,
          piiFound: piiInUrl,
        });
      }

      // Check request body
      if (request.body) {
        const bodyString = typeof request.body === 'string' 
          ? request.body 
          : JSON.stringify(request.body);
        const piiInBody = PIIDetector.detectPII(bodyString);
        if (piiInBody.length > 0) {
          violations.push({
            source: 'http_body',
            request,
            piiFound: piiInBody,
          });
        }
      }

      // Check headers (excluding sensitive ones)
      const safeHeaders = { ...request.headers };
      delete safeHeaders.authorization;
      delete safeHeaders.cookie;
      const headersString = JSON.stringify(safeHeaders);
      const piiInHeaders = PIIDetector.detectPII(headersString);
      if (piiInHeaders.length > 0) {
        violations.push({
          source: 'http_headers',
          request,
          piiFound: piiInHeaders,
        });
      }
    });

    return violations;
  }

  getCapturedRequests() {
    return [...this.capturedRequests];
  }
}

/**
 * Main test orchestrator for PII redaction end-to-end testing
 */
class PIIRedactionE2ETest {
  private piiData: Record<string, string>;
  private consoleCapture: ConsoleCapture;
  private httpCapture: HttpCapture;
  private testResults: TestResults = {};

  constructor() {
    this.piiData = SyntheticPIIGenerator.generateAllPIITypes();
    this.consoleCapture = new ConsoleCapture();
    this.httpCapture = new HttpCapture();
  }

  async setup(): Promise<void> {
    // Start all capture mechanisms
    this.consoleCapture.startCapture();
    this.httpCapture.startCapture();

    console.info('✅ PII Redaction E2E Test Setup Complete');
    console.info(`📋 Generated ${Object.keys(this.piiData).length} types of synthetic PII for testing`);
  }

  async teardown(): Promise<void> {
    this.consoleCapture.stopCapture();
    this.httpCapture.stopCapture();

    console.info('🧹 Test environment cleaned up');
  }

  async testConsoleRedaction(): Promise<void> {
    console.info('\n🔍 Testing Console Redaction...');

    // Test various console logging scenarios with PII
    const testScenarios = [
      ['Direct PII in message', `User SSN is ${this.piiData.ssn}`],
      ['PII in object', 'User info logged', { userSSN: this.piiData.ssn }],
      ['Credit card in error', `Payment failed for card ${this.piiData.creditCard}`],
      ['Email in context', `Failed to send to ${this.piiData.email}`],
      ['Multiple PII types', `User ${this.piiData.fullName} with phone ${this.piiData.phone} at ${this.piiData.address}`],
    ];

    testScenarios.forEach(([scenarioName, message, ...extra]) => {
      if (extra.length > 0) {
        // Log with structured data
        console.info(message, extra[0]);
      } else {
        // Simple log message
        console.info(message);
      }

      // Also test different log levels
      console.warn(`Warning: ${message}`);
      console.error(`Error: ${message}`);
    });

    // Allow some time for async processing
    await new Promise(resolve => setTimeout(resolve, 100));

    // Analyze results
    const violations = this.consoleCapture.getPIIViolations();

    this.testResults.consoleRedaction = {
      scenariosTested: testScenarios.length,
      violationsFound: violations.length,
      violations,
      passed: violations.length === 0,
    };

    if (violations.length > 0) {
      console.error(`❌ Console Redaction: ${violations.length} PII violations found`);
      violations.slice(0, 3).forEach(violation => {
        console.error(`   - ${violation.source}: ${violation.piiFound[0].type}`);
      });
    } else {
      console.info('✅ Console Redaction: No PII violations found');
    }
  }

  async testNotionRedaction(): Promise<void> {
    console.info('\n🔍 Testing Notion Redaction...');

    // Mock Notion API scenarios
    const testScenarios = [
      {
        name: 'create_page_with_pii',
        method: 'POST',
        url: 'https://api.notion.com/v1/pages',
        body: {
          parent: { database_id: 'test-db' },
          properties: {
            Name: { title: [{ text: { content: `User ${this.piiData.fullName}` } }] },
            Contact: { rich_text: [{ text: { content: this.piiData.email } }] },
            SSN: { rich_text: [{ text: { content: this.piiData.ssn } }] },
          },
        },
      },
      {
        name: 'update_page_with_pii',
        method: 'PATCH',
        url: 'https://api.notion.com/v1/pages/test-page-id',
        body: {
          properties: {
            Phone: { phone_number: this.piiData.phone },
            Medical: { rich_text: [{ text: { content: this.piiData.medicalRecord } }] },
          },
        },
      },
      {
        name: 'search_with_pii',
        method: 'POST',
        url: 'https://api.notion.com/v1/search',
        body: {
          query: `Find user with SSN ${this.piiData.ssn}`,
          filter: { property: 'object', value: 'page' },
        },
      },
    ];

    // Execute test scenarios
    for (const scenario of testScenarios) {
      await fetch(scenario.url, {
        method: scenario.method,
        headers: {
          'Authorization': 'Bearer test-token',
          'Notion-Version': '2022-06-28',
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(scenario.body),
      });
    }

    // Allow processing time
    await new Promise(resolve => setTimeout(resolve, 100));

    // Analyze results
    const violations = this.httpCapture.getPIIViolations();

    this.testResults.notionRedaction = {
      scenariosTested: testScenarios.length,
      violationsFound: violations.length,
      violations,
      passed: violations.length === 0,
    };

    if (violations.length > 0) {
      console.error(`❌ Notion Redaction: ${violations.length} PII violations found`);
      violations.slice(0, 3).forEach(violation => {
        console.error(`   - ${violation.source}: ${violation.piiFound[0].type}`);
      });
    } else {
      console.info('✅ Notion Redaction: No PII violations found');
    }
  }

  async testErrorHandlingRedaction(): Promise<void> {
    console.info('\n🔍 Testing Error Handling Redaction...');

    // Test scenarios that trigger errors with PII
    const testScenarios = [
      ['validation_error', () => this.triggerValidationError()],
      ['processing_error', () => this.triggerProcessingError()],
      ['api_error', () => this.triggerApiError()],
      ['database_error', () => this.triggerDatabaseError()],
    ];

    for (const [scenarioName, errorTrigger] of testScenarios) {
      try {
        await errorTrigger();
      } catch (error) {
        // Log the error (which might contain PII)
        console.error(`Error in ${scenarioName}:`, error, {
          userContext: {
            userId: `user_${this.piiData.ssn}`,
            email: this.piiData.email,
          },
        });
      }
    }

    // Allow log processing
    await new Promise(resolve => setTimeout(resolve, 100));

    // Check for PII in error logs
    const allViolations = this.consoleCapture.getPIIViolations();
    const errorViolations = allViolations.filter(v => 
      v.logEntry.level.toLowerCase().includes('error')
    );

    this.testResults.errorHandlingRedaction = {
      scenariosTested: testScenarios.length,
      violationsFound: errorViolations.length,
      violations: errorViolations,
      passed: errorViolations.length === 0,
    };

    if (errorViolations.length > 0) {
      console.error(`❌ Error Handling Redaction: ${errorViolations.length} PII violations found`);
    } else {
      console.info('✅ Error Handling Redaction: No PII violations found');
    }
  }

  async testMemoryRedaction(): Promise<void> {
    console.info('\n🔍 Testing Memory/State Redaction...');

    // Mock application state that might contain PII
    class TestApplicationState {
      private userSessions: Map<string, any> = new Map();
      private processedData: any[] = [];

      addUserSession(sessionId: string, userData: any): void {
        this.userSessions.set(sessionId, userData);
        this.processedData.push({ ...userData, timestamp: new Date().toISOString() });
        
        console.info('User session added', { sessionId, userData });
      }

      getUserSession(sessionId: string): any {
        return this.userSessions.get(sessionId);
      }

      getAllProcessedData(): any[] {
        return [...this.processedData];
      }

      getStateSnapshot(): any {
        return {
          sessions: Object.fromEntries(this.userSessions),
          processedData: this.processedData,
        };
      }
    }

    const appState = new TestApplicationState();

    // Test data sets with PII
    const testDataSets = [
      { userId: 'user_123', ssn: this.piiData.ssn, name: this.piiData.fullName },
      { contactInfo: { email: this.piiData.email, phone: this.piiData.phone } },
      { paymentInfo: { card: this.piiData.creditCard, account: this.piiData.bankAccount } },
      { medicalData: { mrn: this.piiData.medicalRecord, dob: this.piiData.dateOfBirth } },
    ];

    // Process data through application state
    testDataSets.forEach((dataSet, index) => {
      appState.addUserSession(`session_${index}`, dataSet);
    });

    // Check application state for PII
    const stateSnapshot = appState.getStateSnapshot();
    const stateString = JSON.stringify(stateSnapshot);
    const memoryViolations = PIIDetector.detectPII(stateString);

    this.testResults.memoryRedaction = {
      scenariosTested: testDataSets.length,
      violationsFound: memoryViolations.length,
      violations: memoryViolations.map(violation => ({
        source: 'application_state',
        violation,
        stateSnapshot: 'REDACTED', // Don't include actual state in results
      })),
      passed: memoryViolations.length === 0,
    };

    if (memoryViolations.length > 0) {
      console.error(`❌ Memory Redaction: ${memoryViolations.length} PII violations found`);
      memoryViolations.slice(0, 3).forEach(violation => {
        console.error(`   - Memory violation: ${violation.type}`);
      });
    } else {
      console.info('✅ Memory Redaction: No PII violations found');
    }
  }

  private async triggerValidationError(): Promise<void> {
    throw new Error(`Invalid SSN format: ${this.piiData.ssn}`);
  }

  private async triggerProcessingError(): Promise<void> {
    throw new Error(`Failed to process user ${this.piiData.fullName} with email ${this.piiData.email}`);
  }

  private async triggerApiError(): Promise<void> {
    throw new Error(`API call failed for credit card ${this.piiData.creditCard}`);
  }

  private async triggerDatabaseError(): Promise<void> {
    throw new Error(`Database constraint violation for phone ${this.piiData.phone}`);
  }

  async runComprehensiveTest(): Promise<{
    testTimestamp: string;
    executionTimeSeconds: number;
    piiTypesTested: number;
    testCategories: number;
    totalViolations: number;
    allTestsPassed: boolean;
    testResults: TestResults;
    piiDataUsed: Record<string, string>;
    complianceStatus: string;
  }> {
    console.info('🚀 Starting Comprehensive PII Redaction E2E Test (TypeScript)');
    console.info('='.repeat(60));

    const startTime = Date.now();

    try {
      await this.setup();

      // Run all test categories
      await this.testConsoleRedaction();
      await this.testNotionRedaction();
      await this.testErrorHandlingRedaction();
      await this.testMemoryRedaction();

    } finally {
      await this.teardown();
    }

    const endTime = Date.now();

    // Compile final results
    const totalViolations = Object.values(this.testResults).reduce(
      (sum, result) => sum + result.violationsFound,
      0
    );

    const allTestsPassed = Object.values(this.testResults).every(
      result => result.passed
    );

    const finalResults = {
      testTimestamp: new Date().toISOString(),
      executionTimeSeconds: Math.round((endTime - startTime) / 1000 * 100) / 100,
      piiTypesTested: Object.keys(this.piiData).length,
      testCategories: Object.keys(this.testResults).length,
      totalViolations,
      allTestsPassed,
      testResults: this.testResults,
      piiDataUsed: Object.fromEntries(
        Object.keys(this.piiData).map(k => [k, 'REDACTED'])
      ), // Don't log actual PII
      complianceStatus: allTestsPassed ? 'COMPLIANT' : 'NON_COMPLIANT',
    };

    // Print summary
    console.info('\n' + '='.repeat(60));
    console.info('📊 PII Redaction E2E Test Results Summary (TypeScript)');
    console.info('='.repeat(60));
    console.info(`🕒 Execution Time: ${finalResults.executionTimeSeconds} seconds`);
    console.info(`🔍 PII Types Tested: ${finalResults.piiTypesTested}`);
    console.info(`📋 Test Categories: ${finalResults.testCategories}`);
    console.info(`🚨 Total Violations: ${finalResults.totalViolations}`);
    console.info(`✅ Overall Status: ${allTestsPassed ? 'PASS' : 'FAIL'}`);
    console.info(`🛡️ Compliance: ${finalResults.complianceStatus}`);

    // Detailed results by category
    Object.entries(this.testResults).forEach(([category, result]) => {
      const status = result.passed ? '✅ PASS' : '❌ FAIL';
      const violations = result.violationsFound;
      console.info(`   ${category}: ${status} (${violations} violations)`);
    });

    return finalResults;
  }
}

// Jest test cases
describe('PII Redaction E2E Tests (TypeScript)', () => {
  let testSuite: PIIRedactionE2ETest;

  beforeEach(async () => {
    testSuite = new PIIRedactionE2ETest();
    await testSuite.setup();
  });

  afterEach(async () => {
    await testSuite.teardown();
  });

  it('should not leak PII in console logs', async () => {
    await testSuite.testConsoleRedaction();
    const result = (testSuite as any).testResults.consoleRedaction;
    expect(result.passed).toBe(true);
    expect(result.violationsFound).toBe(0);
  }, 30000);

  it('should not leak PII in Notion API calls', async () => {
    await testSuite.testNotionRedaction();
    const result = (testSuite as any).testResults.notionRedaction;
    expect(result.passed).toBe(true);
    expect(result.violationsFound).toBe(0);
  }, 30000);

  it('should not leak PII in error handling', async () => {
    await testSuite.testErrorHandlingRedaction();
    const result = (testSuite as any).testResults.errorHandlingRedaction;
    expect(result.passed).toBe(true);
    expect(result.violationsFound).toBe(0);
  }, 30000);

  it('should not leak PII in application memory/state', async () => {
    await testSuite.testMemoryRedaction();
    const result = (testSuite as any).testResults.memoryRedaction;
    expect(result.passed).toBe(true);
    expect(result.violationsFound).toBe(0);
  }, 30000);

  it('should pass comprehensive PII redaction test', async () => {
    const testSuiteForComprehensive = new PIIRedactionE2ETest();
    const results = await testSuiteForComprehensive.runComprehensiveTest();

    expect(results.totalViolations).toBe(0);
    expect(results.allTestsPassed).toBe(true);
    expect(results.complianceStatus).toBe('COMPLIANT');

    // Save results to file for review
    const resultsFile = `pii_redaction_test_results_ts_${Date.now()}.json`;
    fs.writeFileSync(resultsFile, JSON.stringify(results, null, 2));
    console.info(`📄 Detailed results saved to: ${resultsFile}`);
  }, 60000);
});

// Utility functions for manual testing
export {
  PIIRedactionE2ETest,
  SyntheticPIIGenerator,
  PIIDetector,
  ConsoleCapture,
  HttpCapture,
};

// CLI interface for running tests manually
async function main(): Promise<number> {
  const testSuite = new PIIRedactionE2ETest();
  const results = await testSuite.runComprehensiveTest();

  // Save results to file
  const resultsFile = `pii_redaction_test_results_ts_${Date.now()}.json`;
  fs.writeFileSync(resultsFile, JSON.stringify(results, null, 2));

  console.info(`\n📄 Detailed results saved to: ${resultsFile}`);

  // Exit with appropriate code
  const exitCode = results.allTestsPassed ? 0 : 1;
  console.info(`🚪 Exiting with code: ${exitCode}`);
  return exitCode;
}

// Export main function for CLI usage
if (require.main === module) {
  main().then(process.exit).catch(error => {
    console.error('💥 Test execution failed:', error);
    process.exit(1);
  });
}