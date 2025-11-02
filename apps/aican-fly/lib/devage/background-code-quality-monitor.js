/**
 * Background Code Quality Monitor for DevAge Agent Development
 * Runs continuous code quality checks in background for all DevAge agents
 * Following enterprise patterns from Google, AWS, Microsoft, Salesforce
 */

import { EventEmitter } from 'events';
import fs from 'fs/promises';
import path from 'path';
import { spawn } from 'child_process';

class BackgroundCodeQualityMonitor extends EventEmitter {
  constructor(options = {}) {
    super();
    this.monitoringInterval = options.interval || 30000; // 30 seconds
    this.qualityThreshold = options.threshold || 85;
    this.isRunning = false;
    this.processId = null;
    this.metrics = {
      totalScans: 0,
      passedScans: 0,
      failedScans: 0,
      criticalIssues: 0,
      lastScan: null,
      overallScore: 100
    };
    
    this.qualityRules = {
      solid_principles: { weight: 25, enabled: true },
      code_complexity: { weight: 20, enabled: true },
      test_coverage: { weight: 20, enabled: true },
      documentation: { weight: 15, enabled: true },
      security_scan: { weight: 10, enabled: true },
      performance: { weight: 10, enabled: true }
    };

    console.log('🔍 Background Code Quality Monitor initialized');
  }

  /**
   * Start background monitoring for DevAge agents
   */
  async startBackgroundMonitoring() {
    if (this.isRunning) {
      console.log('⚠️  Code quality monitoring already running');
      return;
    }

    this.isRunning = true;
    this.processId = process.pid;
    
    console.log('🚀 Starting background code quality monitoring...');
    console.log(`📊 Process ID: ${this.processId}`);
    console.log(`⏱️  Scan interval: ${this.monitoringInterval / 1000}s`);
    console.log(`🎯 Quality threshold: ${this.qualityThreshold}%`);

    // Initial scan
    await this.performQualityScan();
    
    // Set up recurring scans
    this.monitoringTimer = setInterval(async () => {
      try {
        await this.performQualityScan();
      } catch (error) {
        console.error('❌ Background quality scan failed:', error.message);
        this.emit('scan:error', error);
      }
    }, this.monitoringInterval);

    console.log('✅ Background code quality monitoring started');
    this.emit('monitor:started', { pid: this.processId });
  }

  /**
   * Perform comprehensive code quality scan
   */
  async performQualityScan() {
    const scanStartTime = Date.now();
    console.log('\n🔍 Running background code quality scan...');

    try {
      const results = await this.executeQualityChecks();
      const overallScore = this.calculateOverallScore(results);
      
      this.metrics.totalScans++;
      this.metrics.lastScan = new Date();
      this.metrics.overallScore = overallScore;

      if (overallScore >= this.qualityThreshold) {
        this.metrics.passedScans++;
        console.log(`✅ Quality scan passed: ${overallScore}% (${Date.now() - scanStartTime}ms)`);
        this.emit('scan:passed', { score: overallScore, results });
      } else {
        this.metrics.failedScans++;
        const criticalIssues = this.identifyCriticalIssues(results);
        this.metrics.criticalIssues = criticalIssues.length;
        
        console.log(`❌ Quality scan failed: ${overallScore}% (${criticalIssues.length} critical issues)`);
        this.emit('scan:failed', { score: overallScore, issues: criticalIssues, results });
        
        // Auto-fix critical issues if possible
        await this.attemptAutoFix(criticalIssues);
      }

      // Log summary every 10 scans
      if (this.metrics.totalScans % 10 === 0) {
        this.logSummaryStats();
      }

    } catch (error) {
      this.metrics.failedScans++;
      console.error('❌ Quality scan execution failed:', error.message);
      throw error;
    }
  }

  /**
   * Execute all quality check rules
   */
  async executeQualityChecks() {
    const results = {};

    // SOLID Principles Check
    if (this.qualityRules.solid_principles.enabled) {
      results.solid_principles = await this.checkSOLIDPrinciples();
    }

    // Code Complexity Check
    if (this.qualityRules.code_complexity.enabled) {
      results.code_complexity = await this.checkCodeComplexity();
    }

    // Test Coverage Check
    if (this.qualityRules.test_coverage.enabled) {
      results.test_coverage = await this.checkTestCoverage();
    }

    // Documentation Check
    if (this.qualityRules.documentation.enabled) {
      results.documentation = await this.checkDocumentation();
    }

    // Security Scan
    if (this.qualityRules.security_scan.enabled) {
      results.security_scan = await this.checkSecurity();
    }

    // Performance Check
    if (this.qualityRules.performance.enabled) {
      results.performance = await this.checkPerformance();
    }

    return results;
  }

  /**
   * Check SOLID principles compliance
   */
  async checkSOLIDPrinciples() {
    try {
      const files = await this.getCodeFiles();
      let violations = 0;
      let totalChecks = 0;

      for (const file of files) {
        const content = await fs.readFile(file, 'utf-8');
        
        // Single Responsibility Principle
        const classCount = (content.match(/class\s+\w+/g) || []).length;
        const methodCount = (content.match(/\s+\w+\s*\([^)]*\)\s*{/g) || []).length;
        if (classCount > 0 && methodCount / classCount > 10) {
          violations++;
        }
        totalChecks++;

        // Open/Closed Principle (check for extension patterns)
        const hasInterfaces = content.includes('interface') || content.includes('abstract');
        const hasInheritance = content.includes('extends') || content.includes('implements');
        if (!hasInterfaces && content.includes('class')) {
          violations++;
        }
        totalChecks++;

        // Dependency Inversion (check for constructor injection)
        const constructorInjection = content.match(/constructor\s*\([^)]+\)/g);
        const directInstantiation = content.match(/new\s+\w+\s*\(/g);
        if (directInstantiation && directInstantiation.length > (constructorInjection?.length || 0)) {
          violations++;
        }
        totalChecks++;
      }

      const score = totalChecks > 0 ? Math.max(0, ((totalChecks - violations) / totalChecks) * 100) : 100;
      
      return {
        score,
        violations,
        totalChecks,
        status: score >= 80 ? 'pass' : 'fail',
        details: `${violations} SOLID violations found in ${files.length} files`
      };
    } catch (error) {
      return { score: 0, status: 'error', details: error.message };
    }
  }

  /**
   * Check code complexity
   */
  async checkCodeComplexity() {
    try {
      const files = await this.getCodeFiles();
      let totalComplexity = 0;
      let highComplexityFunctions = 0;
      let totalFunctions = 0;

      for (const file of files) {
        const content = await fs.readFile(file, 'utf-8');
        const functions = content.match(/function\s+\w+|=>\s*{|\w+\s*\([^)]*\)\s*{/g) || [];
        
        for (const func of functions) {
          totalFunctions++;
          // Simple cyclomatic complexity estimation
          const conditions = (content.match(/if\s*\(|while\s*\(|for\s*\(|\?\s*:|catch\s*\(/g) || []).length;
          const complexity = Math.min(conditions + 1, 20); // Cap at 20
          totalComplexity += complexity;
          
          if (complexity > 10) {
            highComplexityFunctions++;
          }
        }
      }

      const avgComplexity = totalFunctions > 0 ? totalComplexity / totalFunctions : 0;
      const score = Math.max(0, 100 - (avgComplexity * 5) - (highComplexityFunctions * 10));

      return {
        score: Math.round(score),
        avgComplexity: Math.round(avgComplexity * 10) / 10,
        highComplexityFunctions,
        totalFunctions,
        status: score >= 70 ? 'pass' : 'fail',
        details: `Average complexity: ${avgComplexity.toFixed(1)}, ${highComplexityFunctions} high-complexity functions`
      };
    } catch (error) {
      return { score: 0, status: 'error', details: error.message };
    }
  }

  /**
   * Check test coverage
   */
  async checkTestCoverage() {
    try {
      const testFiles = await this.getTestFiles();
      const codeFiles = await this.getCodeFiles();
      
      const testCoverage = testFiles.length > 0 ? Math.min((testFiles.length / codeFiles.length) * 100, 100) : 0;
      const score = testCoverage;

      return {
        score: Math.round(score),
        testFiles: testFiles.length,
        codeFiles: codeFiles.length,
        coverage: `${Math.round(testCoverage)}%`,
        status: score >= 60 ? 'pass' : 'fail',
        details: `${testFiles.length} test files for ${codeFiles.length} code files`
      };
    } catch (error) {
      return { score: 0, status: 'error', details: error.message };
    }
  }

  /**
   * Check documentation coverage
   */
  async checkDocumentation() {
    try {
      const files = await this.getCodeFiles();
      let documentedFunctions = 0;
      let totalFunctions = 0;

      for (const file of files) {
        const content = await fs.readFile(file, 'utf-8');
        const functions = content.match(/function\s+\w+|\w+\s*\([^)]*\)\s*{/g) || [];
        const comments = content.match(/\/\*\*[\s\S]*?\*\/|\/\/.*$/gm) || [];
        
        totalFunctions += functions.length;
        
        // Estimate documented functions (simplified)
        documentedFunctions += Math.min(comments.length, functions.length);
      }

      const coverage = totalFunctions > 0 ? (documentedFunctions / totalFunctions) * 100 : 100;
      const score = coverage;

      return {
        score: Math.round(score),
        documentedFunctions,
        totalFunctions,
        coverage: `${Math.round(coverage)}%`,
        status: score >= 50 ? 'pass' : 'fail',
        details: `${documentedFunctions}/${totalFunctions} functions documented`
      };
    } catch (error) {
      return { score: 0, status: 'error', details: error.message };
    }
  }

  /**
   * Check security issues
   */
  async checkSecurity() {
    try {
      const files = await this.getCodeFiles();
      let securityIssues = 0;
      const issues = [];

      for (const file of files) {
        const content = await fs.readFile(file, 'utf-8');
        
        // Check for common security issues
        if (content.includes('eval(')) {
          securityIssues++;
          issues.push(`${file}: Uses eval() function`);
        }
        
        if (content.match(/process\.env\.\w+/g) && !content.includes('// security: approved')) {
          securityIssues++;
          issues.push(`${file}: Direct environment variable access`);
        }
        
        if (content.includes('innerHTML') && !content.includes('sanitize')) {
          securityIssues++;
          issues.push(`${file}: Potential XSS via innerHTML`);
        }
      }

      const score = Math.max(0, 100 - (securityIssues * 20));

      return {
        score,
        issues,
        securityIssues,
        status: securityIssues === 0 ? 'pass' : 'fail',
        details: `${securityIssues} potential security issues found`
      };
    } catch (error) {
      return { score: 0, status: 'error', details: error.message };
    }
  }

  /**
   * Check performance issues
   */
  async checkPerformance() {
    try {
      const files = await this.getCodeFiles();
      let performanceIssues = 0;
      const issues = [];

      for (const file of files) {
        const content = await fs.readFile(file, 'utf-8');
        
        // Check for performance anti-patterns
        if (content.includes('while(true)') && !content.includes('break')) {
          performanceIssues++;
          issues.push(`${file}: Potential infinite loop`);
        }
        
        const nestedLoops = (content.match(/for\s*\([^}]+for\s*\(/g) || []).length;
        if (nestedLoops > 0) {
          performanceIssues += nestedLoops;
          issues.push(`${file}: ${nestedLoops} nested loops detected`);
        }
        
        if (content.includes('JSON.parse(JSON.stringify(')) {
          performanceIssues++;
          issues.push(`${file}: Inefficient deep copy pattern`);
        }
      }

      const score = Math.max(0, 100 - (performanceIssues * 15));

      return {
        score,
        issues,
        performanceIssues,
        status: performanceIssues < 3 ? 'pass' : 'fail',
        details: `${performanceIssues} performance issues found`
      };
    } catch (error) {
      return { score: 0, status: 'error', details: error.message };
    }
  }

  /**
   * Calculate overall quality score
   */
  calculateOverallScore(results) {
    let totalWeight = 0;
    let weightedScore = 0;

    for (const [ruleKey, ruleData] of Object.entries(this.qualityRules)) {
      if (ruleData.enabled && results[ruleKey]) {
        const weight = ruleData.weight;
        const score = results[ruleKey].score || 0;
        
        totalWeight += weight;
        weightedScore += (score * weight / 100);
      }
    }

    return totalWeight > 0 ? Math.round(weightedScore / totalWeight * 100) : 0;
  }

  /**
   * Identify critical issues requiring immediate attention
   */
  identifyCriticalIssues(results) {
    const criticalIssues = [];

    for (const [ruleKey, result] of Object.entries(results)) {
      if (result.status === 'fail') {
        const rule = this.qualityRules[ruleKey];
        if (rule && rule.weight >= 20) { // High-weight rules
          criticalIssues.push({
            rule: ruleKey,
            score: result.score,
            details: result.details,
            weight: rule.weight,
            severity: result.score < 30 ? 'critical' : 'high'
          });
        }
      }
    }

    return criticalIssues.sort((a, b) => b.weight - a.weight);
  }

  /**
   * Attempt automatic fixes for critical issues
   */
  async attemptAutoFix(criticalIssues) {
    console.log(`🔧 Attempting auto-fix for ${criticalIssues.length} critical issues...`);

    let fixedCount = 0;
    for (const issue of criticalIssues) {
      try {
        const fixed = await this.autoFixIssue(issue);
        if (fixed) {
          fixedCount++;
          console.log(`✅ Auto-fixed: ${issue.rule}`);
        }
      } catch (error) {
        console.warn(`⚠️  Could not auto-fix ${issue.rule}: ${error.message}`);
      }
    }

    if (fixedCount > 0) {
      console.log(`🔧 Auto-fixed ${fixedCount}/${criticalIssues.length} critical issues`);
      this.emit('autofix:completed', { fixed: fixedCount, total: criticalIssues.length });
    }
  }

  /**
   * Auto-fix specific issue types
   */
  async autoFixIssue(issue) {
    switch (issue.rule) {
      case 'documentation':
        return await this.autoFixDocumentation();
      case 'code_complexity':
        return await this.suggestRefactoring();
      default:
        return false;
    }
  }

  /**
   * Auto-fix documentation issues
   */
  async autoFixDocumentation() {
    // This would implement automatic JSDoc generation
    console.log('📝 Suggesting documentation improvements...');
    return false; // Placeholder - would need actual implementation
  }

  /**
   * Suggest refactoring for complexity issues
   */
  async suggestRefactoring() {
    console.log('🔄 Suggesting refactoring for complex functions...');
    return false; // Placeholder - would need actual implementation
  }

  /**
   * Get all code files for analysis
   */
  async getCodeFiles() {
    const extensions = ['.js', '.ts', '.jsx', '.tsx'];
    const files = [];

    try {
      await this.scanDirectory('.', files, extensions);
      return files.filter(file => 
        !file.includes('node_modules') && 
        !file.includes('.git') &&
        !file.includes('test') &&
        !file.includes('spec')
      );
    } catch (error) {
      return [];
    }
  }

  /**
   * Get all test files
   */
  async getTestFiles() {
    const extensions = ['.test.js', '.spec.js', '.test.ts', '.spec.ts'];
    const files = [];

    try {
      await this.scanDirectory('.', files, extensions);
      return files;
    } catch (error) {
      return [];
    }
  }

  /**
   * Recursively scan directory for files
   */
  async scanDirectory(dir, files, extensions) {
    try {
      const entries = await fs.readdir(dir, { withFileTypes: true });
      
      for (const entry of entries) {
        const fullPath = path.join(dir, entry.name);
        
        if (entry.isDirectory() && !entry.name.startsWith('.') && entry.name !== 'node_modules') {
          await this.scanDirectory(fullPath, files, extensions);
        } else if (entry.isFile()) {
          const hasValidExtension = extensions.some(ext => entry.name.endsWith(ext));
          if (hasValidExtension) {
            files.push(fullPath);
          }
        }
      }
    } catch (error) {
      // Directory not accessible, skip
    }
  }

  /**
   * Log summary statistics
   */
  logSummaryStats() {
    console.log('\n📊 CODE QUALITY MONITORING SUMMARY');
    console.log('=' .repeat(50));
    console.log(`Total scans: ${this.metrics.totalScans}`);
    console.log(`Passed: ${this.metrics.passedScans}`);
    console.log(`Failed: ${this.metrics.failedScans}`);
    console.log(`Success rate: ${Math.round((this.metrics.passedScans / this.metrics.totalScans) * 100)}%`);
    console.log(`Current score: ${this.metrics.overallScore}%`);
    console.log(`Critical issues: ${this.metrics.criticalIssues}`);
    console.log(`Last scan: ${this.metrics.lastScan?.toLocaleTimeString()}`);
    console.log('');
  }

  /**
   * Get current monitoring status
   */
  getStatus() {
    return {
      isRunning: this.isRunning,
      processId: this.processId,
      metrics: { ...this.metrics },
      qualityRules: { ...this.qualityRules }
    };
  }

  /**
   * Stop background monitoring
   */
  stopBackgroundMonitoring() {
    if (!this.isRunning) {
      console.log('⚠️  Code quality monitoring not running');
      return;
    }

    console.log('🛑 Stopping background code quality monitoring...');
    
    if (this.monitoringTimer) {
      clearInterval(this.monitoringTimer);
      this.monitoringTimer = null;
    }

    this.isRunning = false;
    this.processId = null;
    
    console.log('✅ Background code quality monitoring stopped');
    this.emit('monitor:stopped');
  }
}

// Create and export singleton instance
const backgroundCodeQualityMonitor = new BackgroundCodeQualityMonitor();

export {
  BackgroundCodeQualityMonitor,
  backgroundCodeQualityMonitor
};

// Auto-start if running directly
if (import.meta.url === `file://${process.argv[1]}`) {
  console.log('🚀 Starting Background Code Quality Monitor for DevAge...');
  backgroundCodeQualityMonitor.startBackgroundMonitoring().catch(console.error);
  
  // Graceful shutdown
  process.on('SIGINT', () => {
    console.log('\n🛑 Received SIGINT, shutting down gracefully...');
    backgroundCodeQualityMonitor.stopBackgroundMonitoring();
    process.exit(0);
  });
}