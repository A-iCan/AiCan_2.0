/**
 * Testing Agent - AWS Lambda Implementation  
 * Stateless serverless agent for automated testing and validation
 */

import { APIGatewayProxyHandler, Context, APIGatewayProxyEvent } from 'aws-lambda';
import { CloudEvent } from 'cloudevents';
import { DynamoDBClient, GetItemCommand, PutItemCommand } from '@aws-sdk/client-dynamodb';
import { EventBridgeClient, PutEventsCommand } from '@aws-sdk/client-eventbridge';
import { marshall, unmarshall } from '@aws-sdk/util-dynamodb';
import axios from 'axios';
import { execSync } from 'child_process';
import * as fs from 'fs';
import * as path from 'path';
import * as tmp from 'tmp';

interface TestTask {
  taskId: string;
  testType: 'unit' | 'integration' | 'e2e' | 'performance';
  codebase: {
    repository?: string;
    files?: Array<{ path: string; content: string }>;
    branch?: string;
  };
  testFramework: 'jest' | 'mocha' | 'cypress' | 'pytest' | 'go-test';
  testCommands: string[];
  timeout: number;
  sessionId: string;
  environment?: Record<string, string>;
}

interface TestResult {
  taskId: string;
  success: boolean;
  totalTests: number;
  passedTests: number;
  failedTests: number;
  skippedTests: number;
  executionTimeMs: number;
  coverage?: {
    lines: number;
    functions: number;
    branches: number;
    statements: number;
  };
  failures: Array<{
    testName: string;
    error: string;
    stackTrace?: string;
  }>;
  artifacts: Array<{
    type: 'screenshot' | 'log' | 'report';
    url: string;
    filename: string;
  }>;
}

class DynamoDBStateStore {
  private client: DynamoDBClient;
  private tableName: string;

  constructor() {
    this.client = new DynamoDBClient({ region: process.env.AWS_REGION });
    this.tableName = process.env.STATE_TABLE || 'aican-agent-state';
  }

  async get<T>(sessionId: string, key: string): Promise<T | null> {
    try {
      const result = await this.client.send(new GetItemCommand({
        TableName: this.tableName,
        Key: {
          agent_session_id: { S: sessionId },
          state_key: { S: key }
        }
      }));

      if (result.Item) {
        const unmarshalled = unmarshall(result.Item);
        return JSON.parse(unmarshalled.state_value) as T;
      }

      return null;
    } catch (error) {
      console.error('DynamoDB get error:', error);
      return null;
    }
  }

  async set<T>(sessionId: string, key: string, value: T, ttlSeconds: number = 3600): Promise<void> {
    try {
      const expiresAt = Math.floor(Date.now() / 1000) + ttlSeconds;
      
      await this.client.send(new PutItemCommand({
        TableName: this.tableName,
        Item: marshall({
          agent_session_id: sessionId,
          state_key: key,
          state_value: JSON.stringify(value),
          expires_at: expiresAt,
          updated_at: new Date().toISOString()
        })
      }));
    } catch (error) {
      console.error('DynamoDB put error:', error);
      throw error;
    }
  }
}

class EventBridgePublisher {
  private client: EventBridgeClient;
  private eventBusName: string;

  constructor() {
    this.client = new EventBridgeClient({ region: process.env.AWS_REGION });
    this.eventBusName = process.env.EVENT_BUS || 'aican-agent-events';
  }

  async publish(event: CloudEvent): Promise<void> {
    try {
      await this.client.send(new PutEventsCommand({
        Entries: [{
          Source: event.source,
          DetailType: event.type,
          Detail: JSON.stringify(event.data),
          EventBusName: this.eventBusName,
          Time: new Date(event.time),
          Resources: []
        }]
      }));
    } catch (error) {
      console.error('EventBridge publish error:', error);
      throw error;
    }
  }
}

class TestingAgent {
  constructor(
    private stateStore: DynamoDBStateStore,
    private eventBus: EventBridgePublisher
  ) {}

  async processTask(task: TestTask, context: Context): Promise<TestResult> {
    const startTime = Date.now();
    const timeoutBuffer = 5000; // 5 second buffer
    const maxExecutionTime = context.getRemainingTimeInMillis() - timeoutBuffer;

    console.log(`Processing test task: ${task.taskId}`);
    console.log(`Test type: ${task.testType}, Framework: ${task.testFramework}`);

    try {
      // Check for cached results
      const cacheKey = this.generateCacheKey(task);
      const cachedResult = await this.stateStore.get<TestResult>(task.sessionId, cacheKey);
      
      if (cachedResult && this.isCacheValid(cachedResult, task)) {
        console.log('Returning cached test result');
        return { ...cachedResult, taskId: task.taskId };
      }

      // Set up temporary workspace
      const workspace = tmp.dirSync({ unsafeCleanup: true });
      console.log(`Created workspace: ${workspace.name}`);

      // Prepare codebase
      await this.prepareCodebase(task.codebase, workspace.name);

      // Execute tests with timeout protection
      const testPromise = this.executeTests(task, workspace.name);
      const timeoutPromise = new Promise<TestResult>((_, reject) => 
        setTimeout(() => reject(new Error('Lambda timeout approaching')), maxExecutionTime)
      );

      const result = await Promise.race([testPromise, timeoutPromise]);

      // Cache successful results for 1 hour
      if (result.success) {
        await this.stateStore.set(task.sessionId, cacheKey, result, 3600);
      }

      // Publish completion event
      await this.eventBus.publish(new CloudEvent({
        specversion: '1.0',
        type: 'com.aican.agent.test.completed',
        source: 'testing-agent',
        id: `${task.taskId}-${Date.now()}`,
        time: new Date().toISOString(),
        data: {
          taskId: task.taskId,
          agentType: 'testing',
          result,
          processingTimeMs: Date.now() - startTime
        }
      }));

      // Clean up
      workspace.removeCallback();

      return result;

    } catch (error) {
      console.error('Test execution error:', error);

      // Publish error event
      await this.eventBus.publish(new CloudEvent({
        specversion: '1.0',
        type: 'com.aican.agent.test.failed',
        source: 'testing-agent',
        id: `${task.taskId}-error-${Date.now()}`,
        time: new Date().toISOString(),
        data: {
          taskId: task.taskId,
          agentType: 'testing',
          error: error.message,
          processingTimeMs: Date.now() - startTime
        }
      }));

      // Return failed result instead of throwing
      return {
        taskId: task.taskId,
        success: false,
        totalTests: 0,
        passedTests: 0,
        failedTests: 0,
        skippedTests: 0,
        executionTimeMs: Date.now() - startTime,
        failures: [{
          testName: 'Test Setup',
          error: error.message,
          stackTrace: error.stack
        }],
        artifacts: []
      };
    }
  }

  private async prepareCodebase(codebase: TestTask['codebase'], workspace: string): Promise<void> {
    if (codebase.repository) {
      // Clone repository
      const branch = codebase.branch || 'main';
      console.log(`Cloning ${codebase.repository} (${branch})`);
      
      execSync(`git clone --depth 1 --branch ${branch} ${codebase.repository} ${workspace}/code`, {
        stdio: 'inherit',
        cwd: workspace
      });
    } else if (codebase.files) {
      // Write files directly
      console.log(`Writing ${codebase.files.length} files to workspace`);
      
      const codeDir = path.join(workspace, 'code');
      fs.mkdirSync(codeDir, { recursive: true });
      
      for (const file of codebase.files) {
        const filePath = path.join(codeDir, file.path);
        fs.mkdirSync(path.dirname(filePath), { recursive: true });
        fs.writeFileSync(filePath, file.content);
      }
    } else {
      throw new Error('Either repository or files must be provided');
    }
  }

  private async executeTests(task: TestTask, workspace: string): Promise<TestResult> {
    const codeDir = path.join(workspace, 'code');
    const startTime = Date.now();

    // Set up environment variables
    const env = {
      ...process.env,
      NODE_ENV: 'test',
      CI: 'true',
      ...task.environment
    };

    console.log(`Executing tests in ${codeDir}`);
    console.log(`Test framework: ${task.testFramework}`);
    console.log(`Commands: ${task.testCommands.join(', ')}`);

    let result: TestResult = {
      taskId: task.taskId,
      success: false,
      totalTests: 0,
      passedTests: 0,
      failedTests: 0,
      skippedTests: 0,
      executionTimeMs: 0,
      failures: [],
      artifacts: []
    };

    try {
      // Install dependencies first
      await this.installDependencies(task.testFramework, codeDir);

      // Execute each test command
      for (const command of task.testCommands) {
        console.log(`Running: ${command}`);
        
        const commandResult = execSync(command, {
          cwd: codeDir,
          env,
          encoding: 'utf8',
          timeout: task.timeout || 300000, // 5 minutes default
          maxBuffer: 1024 * 1024 // 1MB buffer
        });

        console.log('Command output:', commandResult);

        // Parse test results based on framework
        const parsed = this.parseTestResults(task.testFramework, commandResult);
        
        result.totalTests += parsed.totalTests;
        result.passedTests += parsed.passedTests;
        result.failedTests += parsed.failedTests;
        result.skippedTests += parsed.skippedTests;
        result.failures.push(...parsed.failures);
        
        if (parsed.coverage) {
          result.coverage = parsed.coverage;
        }
      }

      result.success = result.failedTests === 0;
      result.executionTimeMs = Date.now() - startTime;

      console.log(`Test execution completed: ${result.passedTests}/${result.totalTests} passed`);

    } catch (error) {
      console.error('Test execution failed:', error);
      
      result.success = false;
      result.executionTimeMs = Date.now() - startTime;
      result.failures.push({
        testName: 'Test Execution',
        error: error.message,
        stackTrace: error.stack
      });
    }

    return result;
  }

  private async installDependencies(framework: string, codeDir: string): Promise<void> {
    console.log(`Installing dependencies for ${framework}`);

    const packageJsonPath = path.join(codeDir, 'package.json');
    const requirementsPath = path.join(codeDir, 'requirements.txt');
    const goModPath = path.join(codeDir, 'go.mod');

    try {
      if (fs.existsSync(packageJsonPath)) {
        execSync('npm ci --production=false', { cwd: codeDir, stdio: 'inherit' });
      } else if (fs.existsSync(requirementsPath)) {
        execSync('pip install -r requirements.txt', { cwd: codeDir, stdio: 'inherit' });
      } else if (fs.existsSync(goModPath)) {
        execSync('go mod download', { cwd: codeDir, stdio: 'inherit' });
      }
    } catch (error) {
      console.warn('Dependency installation failed:', error.message);
      // Continue anyway - some tests may not need dependencies
    }
  }

  private parseTestResults(framework: string, output: string): Partial<TestResult> {
    const result: Partial<TestResult> = {
      totalTests: 0,
      passedTests: 0,
      failedTests: 0,
      skippedTests: 0,
      failures: []
    };

    switch (framework) {
      case 'jest':
        return this.parseJestResults(output);
      case 'mocha':
        return this.parseMochaResults(output);
      case 'cypress':
        return this.parseCypressResults(output);
      case 'pytest':
        return this.parsePyTestResults(output);
      case 'go-test':
        return this.parseGoTestResults(output);
      default:
        console.warn(`Unknown test framework: ${framework}`);
        return result;
    }
  }

  private parseJestResults(output: string): Partial<TestResult> {
    const result: Partial<TestResult> = { failures: [] };

    // Parse Jest summary
    const summaryMatch = output.match(/Tests:\s+(\d+)\s+failed,\s+(\d+)\s+passed,\s+(\d+)\s+total/);
    if (summaryMatch) {
      result.failedTests = parseInt(summaryMatch[1]);
      result.passedTests = parseInt(summaryMatch[2]);
      result.totalTests = parseInt(summaryMatch[3]);
      result.skippedTests = result.totalTests - result.passedTests - result.failedTests;
    }

    // Parse coverage if present
    const coverageMatch = output.match(/All files\s+\|\s+(\d+\.?\d*)\s+\|\s+(\d+\.?\d*)\s+\|\s+(\d+\.?\d*)\s+\|\s+(\d+\.?\d*)/);
    if (coverageMatch) {
      result.coverage = {
        statements: parseFloat(coverageMatch[1]),
        branches: parseFloat(coverageMatch[2]),
        functions: parseFloat(coverageMatch[3]),
        lines: parseFloat(coverageMatch[4])
      };
    }

    return result;
  }

  private parseMochaResults(output: string): Partial<TestResult> {
    const result: Partial<TestResult> = { failures: [] };

    const summaryMatch = output.match(/(\d+)\s+passing.*?(\d+)\s+failing/);
    if (summaryMatch) {
      result.passedTests = parseInt(summaryMatch[1]);
      result.failedTests = parseInt(summaryMatch[2]);
      result.totalTests = result.passedTests + result.failedTests;
    }

    return result;
  }

  private parseCypressResults(output: string): Partial<TestResult> {
    const result: Partial<TestResult> = { failures: [] };

    const summaryMatch = output.match(/(\d+)\s+of\s+(\d+)\s+passed/);
    if (summaryMatch) {
      result.passedTests = parseInt(summaryMatch[1]);
      result.totalTests = parseInt(summaryMatch[2]);
      result.failedTests = result.totalTests - result.passedTests;
    }

    return result;
  }

  private parsePyTestResults(output: string): Partial<TestResult> {
    const result: Partial<TestResult> = { failures: [] };

    const summaryMatch = output.match(/(\d+)\s+passed.*?(\d+)\s+failed.*?(\d+)\s+skipped/);
    if (summaryMatch) {
      result.passedTests = parseInt(summaryMatch[1]);
      result.failedTests = parseInt(summaryMatch[2]);
      result.skippedTests = parseInt(summaryMatch[3]);
      result.totalTests = result.passedTests + result.failedTests + result.skippedTests;
    }

    return result;
  }

  private parseGoTestResults(output: string): Partial<TestResult> {
    const result: Partial<TestResult> = { failures: [] };

    const passedCount = (output.match(/PASS/g) || []).length;
    const failedCount = (output.match(/FAIL/g) || []).length;

    result.passedTests = passedCount;
    result.failedTests = failedCount;
    result.totalTests = passedCount + failedCount;

    return result;
  }

  private generateCacheKey(task: TestTask): string {
    const key = {
      testType: task.testType,
      testFramework: task.testFramework,
      commands: task.testCommands,
      repository: task.codebase.repository,
      branch: task.codebase.branch
    };
    
    return `test_cache:${Buffer.from(JSON.stringify(key)).toString('base64')}`;
  }

  private isCacheValid(cachedResult: TestResult, task: TestTask): boolean {
    // Cache is valid for 1 hour for successful tests, 5 minutes for failures
    const maxAge = cachedResult.success ? 3600000 : 300000; // milliseconds
    const age = Date.now() - (cachedResult.executionTimeMs || 0);
    return age < maxAge;
  }
}

// Lambda handler
const stateStore = new DynamoDBStateStore();
const eventBus = new EventBridgePublisher();
const agent = new TestingAgent(stateStore, eventBus);

export const handler: APIGatewayProxyHandler = async (event: APIGatewayProxyEvent, context: Context) => {
  console.log('Lambda invocation:', { 
    requestId: context.awsRequestId,
    remainingTimeMs: context.getRemainingTimeInMillis()
  });

  // Warm-up check
  if (event.source === 'serverless-plugin-warmup') {
    console.log('Warm-up ping received');
    return { statusCode: 200, body: JSON.stringify({ status: 'warmed' }) };
  }

  // Health check
  if (event.httpMethod === 'GET' && event.path === '/health') {
    return {
      statusCode: 200,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        status: 'healthy',
        agent: 'testing-agent',
        version: '2.0.0',
        timestamp: new Date().toISOString(),
        remainingTimeMs: context.getRemainingTimeInMillis()
      })
    };
  }

  try {
    const cloudEvent = new CloudEvent(JSON.parse(event.body || '{}'));
    const task: TestTask = cloudEvent.data;

    // Validate task
    if (!task.taskId || !task.testType || !task.testFramework) {
      return {
        statusCode: 400,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          error: 'Invalid task format',
          required: ['taskId', 'testType', 'testFramework']
        })
      };
    }

    console.log(`Processing test task: ${task.taskId}`);

    const result = await agent.processTask(task, context);

    return {
      statusCode: 200,
      headers: { 
        'Content-Type': 'application/json',
        'X-Correlation-ID': cloudEvent.extensions?.correlationid || 'unknown'
      },
      body: JSON.stringify({
        success: true,
        taskId: task.taskId,
        result,
        executionTime: context.getRemainingTimeInMillis(),
        timestamp: new Date().toISOString()
      })
    };

  } catch (error) {
    console.error('Lambda execution error:', error);

    return {
      statusCode: 500,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        success: false,
        error: error.message,
        requestId: context.awsRequestId,
        timestamp: new Date().toISOString()
      })
    };
  }
};

export { TestingAgent, DynamoDBStateStore, EventBridgePublisher };