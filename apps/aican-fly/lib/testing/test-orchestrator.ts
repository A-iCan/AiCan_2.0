/**
 * Enterprise Test Orchestrator
 * Based on Google SRE, AWS CodeBuild, Microsoft Azure DevOps patterns
 * Runs comprehensive testing in background without interfering with development
 */

import { Worker } from 'worker_threads';
import { EventEmitter } from 'events';

export type TestSuite = {
  id: string;
  name: string;
  category: 'unit' | 'integration' | 'e2e' | 'performance' | 'security' | 'regression';
  priority: 'critical' | 'high' | 'medium' | 'low';
  timeout: number;
  dependencies?: string[];
  parallel: boolean;
}

export type TestResult = {
  suiteId: string;
  status: 'passed' | 'failed' | 'skipped' | 'timeout';
  duration: number;
  coverage?: number;
  memory: number;
  cpu: number;
  errors: string[];
  metrics: Record<string, number>;
}

export class EnterpriseTestOrchestrator extends EventEmitter {
  private runningTests = new Map<string, Worker>();
  private testQueue: TestSuite[] = [];
  private results = new Map<string, TestResult>();
  private maxConcurrency: number;
  private systemResources: { cpu: number; memory: number } = { cpu: 0, memory: 0 };

  constructor(maxConcurrency = 4) {
    super();
    this.maxConcurrency = maxConcurrency;
    this.startResourceMonitoring();
  }

  /**
   * Schedule tests for background execution
   * Uses priority queuing and dependency resolution
   */
  async scheduleTestSuite(suite: TestSuite): Promise<void> {
    // Validate dependencies
    if (suite.dependencies?.length) {
      const unmetDeps = suite.dependencies.filter(dep => 
        !this.results.has(dep) || this.results.get(dep)?.status !== 'passed'
      );
      if (unmetDeps.length > 0) {
        throw new Error(`Unmet dependencies: ${unmetDeps.join(', ')}`);
      }
    }

    // Priority insertion (critical tests first)
    const priorityOrder = { critical: 0, high: 1, medium: 2, low: 3 };
    const insertIndex = this.testQueue.findIndex(t => 
      priorityOrder[t.priority] > priorityOrder[suite.priority]
    );
    
    if (insertIndex === -1) {
      this.testQueue.push(suite);
    } else {
      this.testQueue.splice(insertIndex, 0, suite);
    }

    this.emit('testScheduled', suite);
    await this.processQueue();
  }

  /**
   * Intelligent test execution with resource management
   * Follows Google SRE patterns for reliability
   */
  private async processQueue(): Promise<void> {
    while (this.testQueue.length > 0 && this.canRunMoreTests()) {
      const suite = this.testQueue.shift()!;
      
      // Resource check - pause if system under pressure
      if (this.systemResources.cpu > 85 || this.systemResources.memory > 80) {
        console.log(`⏸️  Pausing tests - System resources: CPU ${this.systemResources.cpu}%, Memory ${this.systemResources.memory}%`);
        this.testQueue.unshift(suite); // Put back at front
        await new Promise(resolve => setTimeout(resolve, 5000)); // Wait 5s
        continue;
      }

      await this.executeTest(suite);
    }
  }

  private async executeTest(suite: TestSuite): Promise<void> {
    const startTime = Date.now();
    
    try {
      // Create isolated worker thread for test execution
      const worker = new Worker('./lib/testing/test-worker.js', {
        workerData: { suite }
      });

      this.runningTests.set(suite.id, worker);

      // Set up timeout
      const timeout = setTimeout(() => {
        worker.terminate();
        this.handleTestResult(suite.id, {
          suiteId: suite.id,
          status: 'timeout',
          duration: Date.now() - startTime,
          memory: 0,
          cpu: 0,
          errors: [`Test timed out after ${suite.timeout}ms`],
          metrics: {}
        });
      }, suite.timeout);

      // Handle test completion
      worker.on('message', (result: TestResult) => {
        clearTimeout(timeout);
        this.runningTests.delete(suite.id);
        this.handleTestResult(suite.id, result);
      });

      worker.on('error', (error) => {
        clearTimeout(timeout);
        this.runningTests.delete(suite.id);
        this.handleTestResult(suite.id, {
          suiteId: suite.id,
          status: 'failed',
          duration: Date.now() - startTime,
          memory: 0,
          cpu: 0,
          errors: [error.message],
          metrics: {}
        });
      });

    } catch (error) {
      this.handleTestResult(suite.id, {
        suiteId: suite.id,
        status: 'failed',
        duration: Date.now() - startTime,
        memory: 0,
        cpu: 0,
        errors: [error instanceof Error ? error.message : 'Unknown error'],
        metrics: {}
      });
    }
  }

  private handleTestResult(suiteId: string, result: TestResult): void {
    this.results.set(suiteId, result);
    this.emit('testCompleted', result);

    // Continuous feedback (non-blocking)
    if (result.status === 'failed') {
      this.emit('testFailed', result);
    }

    // Continue processing queue
    this.processQueue();
  }

  private canRunMoreTests(): boolean {
    return this.runningTests.size < this.maxConcurrency;
  }

  /**
   * Real-time system resource monitoring
   * Prevents test execution from impacting development work
   */
  private startResourceMonitoring(): void {
    setInterval(async () => {
      try {
        const { execSync } = require('child_process');
        
        // CPU usage (macOS/Linux compatible)
        const cpuCmd = process.platform === 'darwin' 
          ? `top -l 1 -n 0 | grep "CPU usage" | awk '{print $3}' | sed 's/%//'`
          : `top -bn1 | grep "Cpu(s)" | awk '{print $2}' | sed 's/%us,//'`;
        
        const cpuOutput = execSync(cpuCmd, { encoding: 'utf8' }).trim();
        this.systemResources.cpu = parseFloat(cpuOutput) || 0;

        // Memory usage
        const memCmd = process.platform === 'darwin'
          ? `memory_pressure | grep "System-wide memory free percentage" | awk '{print 100-$5}' | sed 's/%//'`
          : `free | grep Mem | awk '{printf("%.2f", ($3/$2)*100)}'`;
        
        const memOutput = execSync(memCmd, { encoding: 'utf8' }).trim();
        this.systemResources.memory = parseFloat(memOutput) || 0;

        // Emit resource status for monitoring
        this.emit('resourceUpdate', this.systemResources);

      } catch (error) {
        // Fallback to process.memoryUsage() if system commands fail
        const usage = process.memoryUsage();
        this.systemResources.memory = (usage.heapUsed / usage.heapTotal) * 100;
        this.systemResources.cpu = process.cpuUsage().user / 1000000; // Convert to %
      }
    }, 2000); // Every 2 seconds
  }

  /**
   * Generate comprehensive test report
   * Follows AWS CodeBuild and Azure DevOps reporting patterns
   */
  generateReport(): {
    summary: {
      total: number;
      passed: number;
      failed: number;
      coverage: number;
      duration: number;
    };
    details: TestResult[];
    recommendations: string[];
  } {
    const results = Array.from(this.results.values());
    const passed = results.filter(r => r.status === 'passed').length;
    const failed = results.filter(r => r.status === 'failed').length;
    const totalDuration = results.reduce((sum, r) => sum + r.duration, 0);
    const avgCoverage = results.reduce((sum, r) => sum + (r.coverage || 0), 0) / results.length;

    const recommendations = [];
    if (failed > 0) {
      recommendations.push(`${failed} tests failed - requires immediate attention`);
    }
    if (avgCoverage < 80) {
      recommendations.push(`Code coverage at ${avgCoverage.toFixed(1)}% - target 80%+`);
    }
    if (totalDuration > 300000) { // 5 minutes
      recommendations.push(`Test suite duration ${(totalDuration/1000).toFixed(1)}s - consider parallelization`);
    }

    return {
      summary: {
        total: results.length,
        passed,
        failed,
        coverage: avgCoverage,
        duration: totalDuration
      },
      details: results,
      recommendations
    };
  }

  /**
   * Clean shutdown - terminate all running tests gracefully
   */
  async shutdown(): Promise<void> {
    const workers = Array.from(this.runningTests.values());
    await Promise.all(workers.map(worker => worker.terminate()));
    this.runningTests.clear();
    this.testQueue.length = 0;
    this.emit('shutdown');
  }
}