#!/usr/bin/env ts-node
/**
 * 88/88 Test Suite Execution Script
 * Enterprise-grade background testing without work interference
 * Based on Google SRE, AWS CodePipeline, Microsoft Azure DevOps patterns
 */

import { EnterpriseTestRunner } from '../lib/testing/enterprise-test-runner';
import { spawn } from 'child_process';

class BackgroundTestManager {
  private testRunner: EnterpriseTestRunner;
  private progressInterval: NodeJS.Timeout | null = null;

  constructor() {
    this.testRunner = new EnterpriseTestRunner();
    this.setupEventHandlers();
  }

  private setupEventHandlers(): void {
    // Non-blocking progress updates
    this.testRunner.on('testProgress', ({ result, progress }) => {
      // Only show critical failures immediately
      if (result.status === 'failed' && result.errors.some((e: string) => e.includes('SECURITY'))) {
        console.error(`🚨 CRITICAL: Security test failed - ${result.suiteId}`);
      }
    });

    this.testRunner.on('reportGenerated', ({ status, artifacts }) => {
      console.log(`\n🎯 88/88 Test Suite Complete: ${status}`);
      console.log(`📊 Report: ${artifacts.reportPath}`);
      
      if (status === '88/88') {
        console.log('✅ All tests passed - Ready for production deployment');
      } else {
        console.log('⚠️  Some tests failed - Review required before deployment');
      }
    });
  }

  async run(): Promise<void> {
    console.log('🚀 Starting Enterprise Test Suite (88/88 tests)');
    console.log('📋 Tests run in background - development work can continue');
    console.log('🔍 Resource monitoring active - tests pause if system under pressure\n');

    // Start background test execution
    await this.testRunner.executeBackground();

    // Start non-intrusive progress monitoring
    this.startProgressMonitoring();

    // Keep process alive until tests complete
    await this.waitForCompletion();
  }

  private startProgressMonitoring(): void {
    this.progressInterval = setInterval(() => {
      const progress = this.testRunner.getProgress();
      
      // Only show updates every 10% completion to avoid spam
      if (progress.progress.percentage % 10 < 1) {
        console.log(`📊 Progress: ${progress.progress.completed}/${progress.progress.total} (${progress.progress.percentage.toFixed(1)}%) - ${progress.summary.passed} passed, ${progress.summary.failed} failed`);
      }
    }, 5000); // Check every 5 seconds
  }

  private async waitForCompletion(): Promise<void> {
    return new Promise((resolve) => {
      const checkCompletion = () => {
        const progress = this.testRunner.getProgress();
        
        if (progress.status === 'completed') {
          if (this.progressInterval) {
            clearInterval(this.progressInterval);
          }
          
          // Generate final report
          this.testRunner.generateFinalReport().then(() => {
            resolve();
          });
        } else {
          setTimeout(checkCompletion, 2000); // Check every 2 seconds
        }
      };
      
      checkCompletion();
    });
  }

  /**
   * Get current progress status
   */
  getProgress(): any {
    return this.testRunner.getProgress();
  }

  async shutdown(): Promise<void> {
    if (this.progressInterval) {
      clearInterval(this.progressInterval);
    }
    await this.testRunner.shutdown();
  }
}

// Enterprise-grade test execution patterns
class TestExecutionStrategies {
  /**
   * Strategy 1: Fully Background (Google SRE Pattern)
   * Tests run completely in background, minimal output
   */
  static async runFullyBackground(): Promise<void> {
    console.log('🎯 Running in fully background mode (Google SRE pattern)');
    
    const manager = new BackgroundTestManager();
    
    // Suppress most output, only show critical issues
    process.env.TEST_OUTPUT_LEVEL = 'critical';
    
    await manager.run();
    await manager.shutdown();
  }

  /**
   * Strategy 2: Continuous Integration (AWS CodePipeline Pattern)  
   * Tests run with periodic status updates
   */
  static async runContinuousIntegration(): Promise<void> {
    console.log('🔄 Running in CI mode (AWS CodePipeline pattern)');
    
    const manager = new BackgroundTestManager();
    
    // Regular status updates for CI/CD pipeline visibility
    process.env.TEST_OUTPUT_LEVEL = 'ci';
    
    await manager.run();
    await manager.shutdown();
  }

  /**
   * Strategy 3: Development Mode (Microsoft Azure DevOps Pattern)
   * Tests run with developer-friendly feedback
   */
  static async runDevelopmentMode(): Promise<void> {
    console.log('💻 Running in development mode (Azure DevOps pattern)');
    
    const manager = new BackgroundTestManager();
    
    // Developer-friendly output with real-time feedback
    process.env.TEST_OUTPUT_LEVEL = 'development';
    
    await manager.run();
    await manager.shutdown();
  }

  /**
   * Strategy 4: Production Validation (Salesforce Release Pattern)
   * Comprehensive testing before production deployment
   */
  static async runProductionValidation(): Promise<void> {
    console.log('🏭 Running production validation (Salesforce release pattern)');
    
    const manager = new BackgroundTestManager();
    
    // Comprehensive validation with detailed reporting
    process.env.TEST_OUTPUT_LEVEL = 'production';
    
    await manager.run();
    
    const progress = manager.getProgress();
    if (progress.summary.failed > 0) {
      console.error('❌ Production validation FAILED - deployment blocked');
      process.exit(1);
    } else {
      console.log('✅ Production validation PASSED - deployment authorized');
    }
    
    await manager.shutdown();
  }
}

// Main execution
async function main() {
  const strategy = process.argv[2] || 'development';
  
  console.log('🧪 Enterprise Test Suite - Following Industry Best Practices');
  console.log('📊 Google SRE + AWS CodePipeline + Microsoft Azure DevOps + Salesforce patterns\n');

  try {
    switch (strategy) {
      case 'background':
        await TestExecutionStrategies.runFullyBackground();
        break;
      case 'ci':
        await TestExecutionStrategies.runContinuousIntegration();
        break;
      case 'development':
      case 'dev':
        await TestExecutionStrategies.runDevelopmentMode();
        break;
      case 'production':
      case 'prod':
        await TestExecutionStrategies.runProductionValidation();
        break;
      default:
        console.error(`Unknown strategy: ${strategy}`);
        console.log('Available strategies: background, ci, development, production');
        process.exit(1);
    }
  } catch (error) {
    console.error('❌ Test execution failed:', error);
    process.exit(1);
  }
}

// Handle graceful shutdown
process.on('SIGINT', async () => {
  console.log('\n🛑 Graceful shutdown initiated...');
  process.exit(0);
});

process.on('SIGTERM', async () => {
  console.log('\n🛑 Graceful shutdown initiated...');
  process.exit(0);
});

if (require.main === module) {
  main().catch(console.error);
}