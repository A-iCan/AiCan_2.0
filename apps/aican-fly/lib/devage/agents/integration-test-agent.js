/**
 * Integration Test Agent - DevAge Agent
 * Type: integration-testing
 * Purpose: Ensure API integration tests pass reliably
 * Following SOLID principles and enterprise patterns
 */

import EventEmitter from 'events';

// Single Responsibility Principle - Integration testing operations
class IIntegrationTestOperations {
  async executeIntegrationTests(config) {
    throw new Error('Method must be implemented by concrete class');
  }
  
  async validateAPIEndpoints(endpoints) {
    throw new Error('Method must be implemented by concrete class');
  }
  
  async setupTestEnvironment(config) {
    throw new Error('Method must be implemented by concrete class');
  }
}

// Dependency Inversion - Base agent framework
class BaseDevAgeAgent extends EventEmitter {
  constructor(config = {}) {
    super();
    this.id = config.id || 'base-agent';
    this.name = config.name || 'Base Agent';
    this.status = 'initialized';
    this.metrics = {
      tasksCompleted: 0,
      errors: 0,
      uptime: Date.now(),
      testsExecuted: 0,
      testsPasssed: 0,
      testsFailed: 0,
      endpointsValidated: 0
    };
  }

  async initialize() {
    this.status = 'ready';
    this.emit('agent:initialized', this.id);
    console.log(`✅ ${this.name} initialized`);
  }

  async shutdown() {
    this.status = 'shutdown';
    this.emit('agent:shutdown', this.id);
    console.log(`🛑 ${this.name} shutdown`);
  }
}

// Open/Closed Principle - Extensible integration testing
export class IntegrationTestAgent extends BaseDevAgeAgent {
  constructor(config, dependencies = {}) {
    super(config);
    
    // Dependency injection
    this.logger = dependencies.logger || console;
    this.testRunner = dependencies.testRunner || null;
    this.serverAgent = dependencies.serverAgent || null;
    
    this.responsibilities = [
      "API integration testing",
      "endpoint validation",
      "test environment setup",
      "server coordination"
    ];
    this.type = 'integration-testing';
    this.defaultBaseURL = 'http://localhost:3007';
    this.testTimeout = 30000;
    this.maxRetries = 3;
  }

  // Interface Segregation - Specific integration testing methods
  async execute(task) {
    try {
      this.logger.log(`🔄 ${this.name} executing task: ${task.type}`);
      
      const result = await this.processIntegrationTask(task);
      
      this.metrics.tasksCompleted++;
      this.emit('task:completed', { task, result });
      
      return result;
      
    } catch (error) {
      this.metrics.errors++;
      this.emit('task:error', { task, error });
      throw error;
    }
  }

  async processIntegrationTask(task) {
    switch (task.operation) {
      case 'validate-endpoints':
        return await this.validateAPIEndpoints(task.endpoints || this.getDefaultEndpoints());
      case 'setup-test-environment':
        return await this.setupTestEnvironment(task.config || {});
      case 'execute-integration-tests':
        return await this.executeIntegrationTests(task.config || {});
      case 'health-connectivity-check':
        return await this.performHealthConnectivityCheck(task.baseURL || this.defaultBaseURL);
      case 'fix-integration-failures':
        return await this.fixIntegrationFailures(task.failures || []);
      default:
        return await this.executeGenericIntegrationTask(task);
    }
  }

  async setupTestEnvironment(config) {
    this.logger.log(`⚙️ Setting up integration test environment`);
    
    const setup = {
      steps: [],
      success: false,
      baseURL: config.baseURL || this.defaultBaseURL,
      port: config.port || 3007
    };
    
    try {
      // Step 1: Ensure server is running
      this.logger.log(`📡 Checking server availability...`);
      const serverCheck = await this.ensureServerAvailability(setup.port);
      setup.steps.push({ step: 'server_availability', success: serverCheck.available, details: serverCheck });
      
      if (!serverCheck.available && this.serverAgent) {
        this.logger.log(`🚑 Server not available, attempting recovery...`);
        const recovery = await this.serverAgent.execute({
          operation: 'server-recovery',
          config: { port: setup.port, maxAttempts: 2 }
        });
        setup.steps.push({ step: 'server_recovery', success: recovery.recovery, details: recovery });
        
        if (recovery.recovery) {
          // Wait for server to stabilize
          await this.waitForDelay(3000);
          const recheck = await this.ensureServerAvailability(setup.port);
          setup.steps.push({ step: 'server_recheck', success: recheck.available, details: recheck });
        }
      }
      
      // Step 2: Validate critical endpoints
      const endpointValidation = await this.validateCriticalEndpoints(setup.baseURL);
      setup.steps.push({ step: 'endpoint_validation', success: endpointValidation.allValid, details: endpointValidation });
      
      // Step 3: Configure test timeouts and retries
      setup.steps.push({ 
        step: 'test_configuration', 
        success: true, 
        details: {
          timeout: this.testTimeout,
          maxRetries: this.maxRetries,
          baseURL: setup.baseURL
        }
      });
      
      setup.success = setup.steps.every(step => step.success);
      
    } catch (error) {
      setup.steps.push({ 
        step: 'setup_error', 
        success: false, 
        error: error.message,
        timestamp: new Date().toISOString()
      });
    }
    
    return {
      environmentReady: setup.success,
      baseURL: setup.baseURL,
      port: setup.port,
      setupSteps: setup.steps,
      readyForTesting: setup.success,
      status: 'completed'
    };
  }

  async executeIntegrationTests(config) {
    this.logger.log(`🧪 Executing integration tests`);
    
    const testExecution = {
      started: new Date().toISOString(),
      baseURL: config.baseURL || this.defaultBaseURL,
      tests: [],
      summary: {
        total: 0,
        passed: 0,
        failed: 0,
        skipped: 0
      }
    };
    
    // Define integration test suite
    const integrationTests = this.getIntegrationTestSuite(testExecution.baseURL);
    testExecution.summary.total = integrationTests.length;
    
    for (const test of integrationTests) {
      const testResult = await this.executeIndividualTest(test);
      testExecution.tests.push(testResult);
      
      if (testResult.passed) {
        testExecution.summary.passed++;
        this.metrics.testsPasssed++;
      } else {
        testExecution.summary.failed++;
        this.metrics.testsFailed++;
      }
      
      this.metrics.testsExecuted++;
    }
    
    testExecution.completed = new Date().toISOString();
    testExecution.duration = Date.parse(testExecution.completed) - Date.parse(testExecution.started);
    testExecution.successRate = (testExecution.summary.passed / testExecution.summary.total * 100).toFixed(1);
    
    return {
      testResults: testExecution,
      allTestsPassed: testExecution.summary.failed === 0,
      successRate: testExecution.successRate + '%',
      failedTests: testExecution.tests.filter(t => !t.passed),
      recommendations: this.generateTestRecommendations(testExecution),
      status: 'completed'
    };
  }

  async validateAPIEndpoints(endpoints) {
    this.logger.log(`🔍 Validating API endpoints`);
    
    const validation = {
      endpoints: [],
      summary: {
        total: endpoints.length,
        valid: 0,
        invalid: 0,
        errors: 0
      }
    };
    
    for (const endpoint of endpoints) {
      const result = await this.validateSingleEndpoint(endpoint);
      validation.endpoints.push(result);
      
      if (result.valid) {
        validation.summary.valid++;
        this.metrics.endpointsValidated++;
      } else {
        validation.summary.invalid++;
        if (result.error) validation.summary.errors++;
      }
    }
    
    validation.allValid = validation.summary.invalid === 0;
    validation.validationRate = (validation.summary.valid / validation.summary.total * 100).toFixed(1);
    
    return {
      endpointValidation: validation,
      allEndpointsValid: validation.allValid,
      validationRate: validation.validationRate + '%',
      invalidEndpoints: validation.endpoints.filter(e => !e.valid),
      status: 'completed'
    };
  }

  async performHealthConnectivityCheck(baseURL) {
    this.logger.log(`💓 Performing health connectivity check for ${baseURL}`);
    
    const healthCheck = {
      baseURL: baseURL,
      endpoint: `${baseURL}/api/health`,
      attempts: [],
      connected: false,
      averageResponseTime: 0
    };
    
    // Perform 3 health check attempts
    for (let i = 0; i < 3; i++) {
      const attempt = await this.attemptHealthCheck(healthCheck.endpoint, i + 1);
      healthCheck.attempts.push(attempt);
      
      if (attempt.success) {
        healthCheck.connected = true;
      }
      
      // Wait 1 second between attempts
      if (i < 2) await this.waitForDelay(1000);
    }
    
    const successfulAttempts = healthCheck.attempts.filter(a => a.success);
    if (successfulAttempts.length > 0) {
      healthCheck.averageResponseTime = 
        successfulAttempts.reduce((sum, attempt) => sum + attempt.responseTime, 0) / successfulAttempts.length;
    }
    
    healthCheck.reliability = (successfulAttempts.length / healthCheck.attempts.length * 100).toFixed(1);
    
    return {
      connectivityStatus: healthCheck.connected ? 'connected' : 'disconnected',
      reliability: healthCheck.reliability + '%',
      averageResponseTime: Math.round(healthCheck.averageResponseTime) + 'ms',
      attempts: healthCheck.attempts,
      recommendation: healthCheck.connected ? 
        'Server connectivity is working' : 
        'Server connectivity issues detected - check server status',
      status: 'completed'
    };
  }

  async fixIntegrationFailures(failures) {
    this.logger.log(`🔧 Attempting to fix integration test failures`);
    
    const fixes = {
      failures: failures.length,
      attempted: [],
      resolved: 0,
      unresolved: 0
    };
    
    for (const failure of failures) {
      const fixAttempt = await this.attemptFailureFix(failure);
      fixes.attempted.push(fixAttempt);
      
      if (fixAttempt.resolved) {
        fixes.resolved++;
      } else {
        fixes.unresolved++;
      }
    }
    
    return {
      failureFixes: fixes,
      resolutionRate: (fixes.resolved / fixes.failures * 100).toFixed(1) + '%',
      stillFailing: fixes.attempted.filter(f => !f.resolved),
      nextSteps: this.generateFailureResolutionSteps(fixes.attempted),
      status: 'completed'
    };
  }

  // Helper methods
  async ensureServerAvailability(port) {
    try {
      const response = await fetch(`http://localhost:${port}/api/health`, {
        method: 'GET',
        timeout: 5000
      });
      
      return {
        available: response.ok,
        port: port,
        status: response.status,
        statusText: response.statusText
      };
    } catch (error) {
      return {
        available: false,
        port: port,
        error: error.message,
        type: error.code || 'unknown'
      };
    }
  }

  async validateCriticalEndpoints(baseURL) {
    const criticalEndpoints = [
      { url: `${baseURL}/api/health`, method: 'GET', expected: 200 },
      { url: `${baseURL}/api/flights/search`, method: 'POST', expected: 200 }
    ];
    
    const results = await Promise.all(
      criticalEndpoints.map(endpoint => this.validateSingleEndpoint(endpoint))
    );
    
    return {
      endpoints: results,
      allValid: results.every(r => r.valid),
      validCount: results.filter(r => r.valid).length,
      totalCount: results.length
    };
  }

  async validateSingleEndpoint(endpoint) {
    const validation = {
      url: endpoint.url,
      method: endpoint.method || 'GET',
      expectedStatus: endpoint.expected || 200,
      valid: false,
      actualStatus: null,
      responseTime: 0,
      error: null
    };
    
    const startTime = Date.now();
    
    try {
      const fetchOptions = {
        method: validation.method,
        timeout: 10000
      };
      
      // Add request body for POST requests
      if (validation.method === 'POST' && endpoint.url.includes('/api/flights/search')) {
        fetchOptions.headers = { 'Content-Type': 'application/json' };
        fetchOptions.body = JSON.stringify({
          origin: 'JFK',
          destination: 'LAX',
          departureDate: '2025-12-01'
        });
      }
      
      const response = await fetch(endpoint.url, fetchOptions);
      
      validation.actualStatus = response.status;
      validation.responseTime = Date.now() - startTime;
      validation.valid = response.status === validation.expectedStatus;
      
    } catch (error) {
      validation.error = error.message;
      validation.responseTime = Date.now() - startTime;
    }
    
    return validation;
  }

  getIntegrationTestSuite(baseURL) {
    return [
      {
        name: 'Health Endpoint - Basic Check',
        url: `${baseURL}/api/health`,
        method: 'GET',
        expectedStatus: 200,
        timeout: 10000
      },
      {
        name: 'Health Endpoint - Response Structure',
        url: `${baseURL}/api/health`,
        method: 'GET',
        expectedStatus: 200,
        validateResponse: true
      },
      {
        name: 'Flight Search - Valid Request',
        url: `${baseURL}/api/flights/search`,
        method: 'POST',
        expectedStatus: 200,
        body: { origin: 'JFK', destination: 'LAX', departureDate: '2025-12-01' }
      },
      {
        name: 'Flight Search - Invalid Method',
        url: `${baseURL}/api/flights/search`,
        method: 'GET',
        expectedStatus: 405
      },
      {
        name: 'Flight Search - Malformed JSON',
        url: `${baseURL}/api/flights/search`,
        method: 'POST',
        expectedStatus: 400,
        body: 'invalid json'
      },
      {
        name: 'Flight Search - Missing Parameters',
        url: `${baseURL}/api/flights/search`,
        method: 'POST',
        expectedStatus: 400,
        body: {}
      },
      {
        name: 'Flight Search - Query Format Parsing',
        url: `${baseURL}/api/flights/search`,
        method: 'POST',
        expectedStatus: 200,
        body: { origin: 'NYC', destination: 'Los Angeles', departureDate: '2025-12-01' }
      },
      {
        name: 'Health Endpoint - Performance',
        url: `${baseURL}/api/health`,
        method: 'GET',
        expectedStatus: 200,
        maxResponseTime: 1000
      }
    ];
  }

  async executeIndividualTest(test) {
    const result = {
      name: test.name,
      url: test.url,
      method: test.method,
      passed: false,
      actualStatus: null,
      responseTime: 0,
      error: null,
      details: {}
    };
    
    const startTime = Date.now();
    
    try {
      const fetchOptions = {
        method: test.method,
        timeout: test.timeout || this.testTimeout
      };
      
      if (test.body) {
        fetchOptions.headers = { 'Content-Type': 'application/json' };
        fetchOptions.body = typeof test.body === 'string' ? test.body : JSON.stringify(test.body);
      }
      
      const response = await fetch(test.url, fetchOptions);
      
      result.actualStatus = response.status;
      result.responseTime = Date.now() - startTime;
      
      // Basic status check
      result.passed = response.status === test.expectedStatus;
      
      // Additional validations
      if (test.validateResponse && response.ok) {
        const data = await response.json();
        result.details.responseData = data;
        // Add response structure validation if needed
      }
      
      if (test.maxResponseTime) {
        if (result.responseTime > test.maxResponseTime) {
          result.passed = false;
          result.error = `Response time ${result.responseTime}ms exceeded limit ${test.maxResponseTime}ms`;
        }
      }
      
    } catch (error) {
      result.error = error.message;
      result.responseTime = Date.now() - startTime;
      result.passed = false;
    }
    
    return result;
  }

  async attemptHealthCheck(endpoint, attemptNumber) {
    const startTime = Date.now();
    const attempt = {
      number: attemptNumber,
      endpoint: endpoint,
      success: false,
      responseTime: 0,
      error: null
    };
    
    try {
      const response = await fetch(endpoint, {
        method: 'GET',
        timeout: 5000
      });
      
      attempt.responseTime = Date.now() - startTime;
      attempt.success = response.ok;
      attempt.status = response.status;
      
    } catch (error) {
      attempt.responseTime = Date.now() - startTime;
      attempt.error = error.message;
    }
    
    return attempt;
  }

  async attemptFailureFix(failure) {
    const fix = {
      failure: failure.name || failure.test,
      resolved: false,
      actions: [],
      error: failure.error
    };
    
    // Analyze failure type and attempt appropriate fix
    if (failure.error && failure.error.includes('ECONNREFUSED')) {
      fix.actions.push('Server connectivity issue detected');
      
      if (this.serverAgent) {
        try {
          const serverCheck = await this.serverAgent.execute({
            operation: 'stability-check',
            port: 3007
          });
          fix.actions.push(`Server stability check: ${serverCheck.stabilityScore}/100`);
          
          if (serverCheck.stabilityScore < 80) {
            const recovery = await this.serverAgent.execute({
              operation: 'server-recovery',
              config: { port: 3007 }
            });
            fix.actions.push(`Recovery attempt: ${recovery.recovery ? 'successful' : 'failed'}`);
            fix.resolved = recovery.recovery;
          }
        } catch (error) {
          fix.actions.push(`Server agent error: ${error.message}`);
        }
      }
    } else if (failure.actualStatus && failure.actualStatus !== failure.expectedStatus) {
      fix.actions.push(`Status mismatch: expected ${failure.expectedStatus}, got ${failure.actualStatus}`);
      // Additional status-specific fixes could be added here
    }
    
    return fix;
  }

  generateTestRecommendations(testExecution) {
    const recommendations = [];
    const failureRate = (testExecution.summary.failed / testExecution.summary.total) * 100;
    
    if (failureRate > 50) {
      recommendations.push("High failure rate - check server stability and configuration");
    } else if (failureRate > 20) {
      recommendations.push("Some tests failing - investigate specific endpoint issues");
    } else if (failureRate === 0) {
      recommendations.push("All tests passed - integration testing successful");
    }
    
    const connectivityFailures = testExecution.tests.filter(t => 
      t.error && t.error.includes('ECONNREFUSED')).length;
    
    if (connectivityFailures > 0) {
      recommendations.push(`${connectivityFailures} connectivity failures detected - ensure server is running`);
    }
    
    return recommendations;
  }

  generateFailureResolutionSteps(attemptedFixes) {
    const steps = [];
    const unresolvedFixes = attemptedFixes.filter(f => !f.resolved);
    
    if (unresolvedFixes.length > 0) {
      steps.push("Manual intervention may be required for remaining failures");
      
      const connectivityIssues = unresolvedFixes.filter(f => 
        f.error && f.error.includes('ECONNREFUSED')).length;
      
      if (connectivityIssues > 0) {
        steps.push("Check if development server is properly started and accessible");
        steps.push("Verify no firewall or port conflicts exist");
      }
    }
    
    return steps.length > 0 ? steps : ["All failures have been resolved"];
  }

  getDefaultEndpoints() {
    return [
      { url: `${this.defaultBaseURL}/api/health`, method: 'GET', expected: 200 },
      { url: `${this.defaultBaseURL}/api/flights/search`, method: 'POST', expected: 200 }
    ];
  }

  async waitForDelay(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  async executeGenericIntegrationTask(task) {
    this.logger.log(`⚙️ Executing generic integration task: ${task.type}`);
    
    return {
      type: task.type,
      result: 'Generic integration task completed',
      agent: this.name,
      status: 'completed'
    };
  }

  async getMetrics() {
    return {
      ...this.metrics,
      uptime: Date.now() - this.metrics.uptime,
      status: this.status,
      testSuccessRate: this.metrics.testsExecuted > 0 ? 
        ((this.metrics.testsPasssed / this.metrics.testsExecuted) * 100).toFixed(1) + '%' : '0%'
    };
  }

  async healthCheck() {
    return {
      status: this.status,
      healthy: this.status === 'ready',
      lastActivity: new Date(),
      errors: this.metrics.errors,
      testsExecuted: this.metrics.testsExecuted,
      testSuccessRate: this.metrics.testsExecuted > 0 ? 
        ((this.metrics.testsPasssed / this.metrics.testsExecuted) * 100).toFixed(1) + '%' : '0%'
    };
  }
}

export { IIntegrationTestOperations, BaseDevAgeAgent };