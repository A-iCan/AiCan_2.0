#!/usr/bin/env node

/**
 * DevApp CLI Integration for AiCan Fly
 * Enterprise-grade automation bridge between DevApp framework and Fly development
 * Implements Phase 1 of DevApp-Fly optimization
 */

const { execSync, spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

class DevAppFlyIntegrator {
  constructor() {
    this.rootDir = path.resolve(__dirname, '../..');
    this.flyDir = __dirname;
    this.devappScript = path.join(this.rootDir, 'scripts', 'devapp');
    this.port = process.env.FLY_PORT || 3007;
    
    // SRE Golden Signals monitoring
    this.goldenSignals = {
      latency: [],
      traffic: 0,
      errors: 0,
      saturation: 0
    };
    
    this.healthEndpoints = [
      `http://localhost:${this.port}/api/health`,
      `http://localhost:${this.port}/api/flights/health`,
      `http://localhost:${this.port}/api/bookings/health`
    ];
  }

  /**
   * Initialize DevApp CLI integration
   * Following SOLID principles with Single Responsibility
   */
  async initialize() {
    console.log('🎯 DevApp-Fly Integration: Initializing enterprise automation...');
    
    try {
      await this.verifyDevAppCLI();
      await this.setupFlyEnvironment();
      await this.configureDevAppForFly();
      await this.initializeMonitoring();
      
      console.log('✅ DevApp CLI integration initialized successfully');
      return { ok: true, message: 'Integration ready' };
    } catch (error) {
      console.error('❌ DevApp integration failed:', error.message);
      return { ok: false, error: error.message };
    }
  }

  /**
   * Verify DevApp CLI is available and functional
   * Interface Segregation: Focused verification interface
   */
  async verifyDevAppCLI() {
    console.log('🔍 Verifying DevApp CLI availability...');
    
    if (!fs.existsSync(this.devappScript)) {
      throw new Error(`DevApp CLI not found at ${this.devappScript}`);
    }

    try {
      // Test DevApp CLI functionality
      const result = execSync(`${this.devappScript} status`, { 
        encoding: 'utf8',
        cwd: this.rootDir,
        timeout: 10000
      });
      
      console.log('✅ DevApp CLI verified and operational');
      return result;
    } catch (error) {
      throw new Error(`DevApp CLI verification failed: ${error.message}`);
    }
  }

  /**
   * Setup Fly-specific environment for DevApp
   * Open/Closed Principle: Extensible for new environments
   */
  async setupFlyEnvironment() {
    console.log('⚙️  Setting up Fly environment for DevApp integration...');
    
    const envConfig = {
      FLY_PORT: this.port,
      FLY_DEV_MODE: 'true',
      DEVAPP_INTEGRATION: 'enabled',
      SRE_MONITORING: 'golden_signals',
      HEALTH_CHECK_INTERVAL: '30000',
      LOG_LEVEL: 'info'
    };

    // Create .env.devapp for integration-specific settings
    const envPath = path.join(this.flyDir, '.env.devapp');
    const envContent = Object.entries(envConfig)
      .map(([key, value]) => `${key}=${value}`)
      .join('\n');

    fs.writeFileSync(envPath, envContent);
    console.log(`✅ Environment configured: ${envPath}`);
  }

  /**
   * Configure DevApp to work optimally with Fly
   * Dependency Inversion: Depends on DevApp abstractions
   */
  async configureDevAppForFly() {
    console.log('🔧 Configuring DevApp for Fly optimization...');
    
    // Update package.json scripts for DevApp integration
    const packagePath = path.join(this.flyDir, 'package.json');
    const packageData = JSON.parse(fs.readFileSync(packagePath, 'utf8'));
    
    // Add DevApp-integrated scripts
    packageData.scripts = {
      ...packageData.scripts,
      'devapp:start': `cd ${this.rootDir} && ./scripts/devapp start`,
      'devapp:test': `cd ${this.rootDir} && ./scripts/devapp test`,
      'devapp:health': `cd ${this.rootDir} && ./scripts/devapp health`,
      'devapp:deploy': `cd ${this.rootDir} && ./scripts/devapp deploy`,
      'devapp:verify': `cd ${this.rootDir} && ./scripts/devapp verify`,
      'fly:devapp-mode': 'node devapp-integration.js start-integrated'
    };

    fs.writeFileSync(packagePath, JSON.stringify(packageData, null, 2));
    console.log('✅ Package.json updated with DevApp integration scripts');
  }

  /**
   * Initialize SRE monitoring with Golden Signals
   * Single Responsibility: Focused on monitoring setup
   */
  async initializeMonitoring() {
    console.log('📊 Initializing SRE Golden Signals monitoring...');
    
    // Create monitoring directory
    const monitoringDir = path.join(this.flyDir, '.monitoring');
    if (!fs.existsSync(monitoringDir)) {
      fs.mkdirSync(monitoringDir, { recursive: true });
    }

    // Setup Golden Signals configuration
    const goldenSignalsConfig = {
      latency: {
        target_p99: 1000, // 1 second
        target_p95: 500,  // 500ms
        alert_threshold: 2000
      },
      traffic: {
        baseline_rps: 10,
        alert_threshold_multiplier: 5
      },
      errors: {
        target_rate: 0.1, // 0.1% error rate
        alert_threshold: 1.0
      },
      saturation: {
        cpu_threshold: 80,
        memory_threshold: 85,
        disk_threshold: 90
      }
    };

    const configPath = path.join(monitoringDir, 'golden-signals.json');
    fs.writeFileSync(configPath, JSON.stringify(goldenSignalsConfig, null, 2));
    
    console.log('✅ SRE monitoring initialized with Golden Signals');
  }

  /**
   * Start integrated Fly development with DevApp automation
   * Liskov Substitution: Can replace standard dev start
   */
  async startIntegrated() {
    console.log('🚀 Starting Fly development with DevApp integration...');
    
    try {
      // Start health monitoring in background
      this.startHealthMonitoring();
      
      // Start Fly dev server with DevApp automation
      const devProcess = spawn(this.devappScript, ['start'], {
        cwd: this.rootDir,
        stdio: 'pipe',
        env: {
          ...process.env,
          PORT: this.port,
          FLY_INTEGRATION: 'true'
        }
      });

      devProcess.stdout.on('data', (data) => {
        const output = data.toString();
        console.log(`[DevApp] ${output.trim()}`);
        
        // Parse for health signals
        this.parseHealthSignals(output);
      });

      devProcess.stderr.on('data', (data) => {
        console.error(`[DevApp Error] ${data.toString().trim()}`);
        this.goldenSignals.errors++;
      });

      devProcess.on('exit', (code) => {
        console.log(`DevApp process exited with code ${code}`);
      });

      // Keep process alive
      process.on('SIGINT', () => {
        console.log('\n🛑 Shutting down DevApp-Fly integration...');
        devProcess.kill();
        process.exit(0);
      });

    } catch (error) {
      console.error('❌ Failed to start integrated development:', error.message);
      throw error;
    }
  }

  /**
   * Start health monitoring for Golden Signals
   * Single Responsibility: Health monitoring only
   */
  startHealthMonitoring() {
    console.log('🏥 Starting health monitoring with Golden Signals...');
    
    setInterval(async () => {
      try {
        await this.collectGoldenSignals();
        this.evaluateAlerts();
      } catch (error) {
        console.error('Health monitoring error:', error.message);
      }
    }, 30000); // Every 30 seconds
  }

  /**
   * Collect Golden Signals metrics
   * Interface Segregation: Specific to metrics collection
   */
  async collectGoldenSignals() {
    const startTime = Date.now();
    
    try {
      // Collect latency and availability
      for (const endpoint of this.healthEndpoints) {
        const response = await fetch(endpoint, { timeout: 5000 });
        const latency = Date.now() - startTime;
        
        this.goldenSignals.latency.push(latency);
        
        if (!response.ok) {
          this.goldenSignals.errors++;
        }
        
        this.goldenSignals.traffic++;
      }
      
      // Collect saturation metrics
      const memUsage = process.memoryUsage();
      this.goldenSignals.saturation = (memUsage.heapUsed / memUsage.heapTotal) * 100;
      
      // Keep only last 100 latency measurements
      if (this.goldenSignals.latency.length > 100) {
        this.goldenSignals.latency = this.goldenSignals.latency.slice(-100);
      }
      
    } catch (error) {
      this.goldenSignals.errors++;
      console.warn('Golden Signals collection warning:', error.message);
    }
  }

  /**
   * Evaluate alerts based on Golden Signals
   * Open/Closed: Extensible for new alert types
   */
  evaluateAlerts() {
    const latencies = this.goldenSignals.latency;
    if (latencies.length === 0) return;
    
    // Calculate P99 latency
    const sorted = [...latencies].sort((a, b) => a - b);
    const p99Index = Math.floor(sorted.length * 0.99);
    const p99Latency = sorted[p99Index] || 0;
    
    // Alert conditions
    if (p99Latency > 2000) {
      console.warn(`⚠️  HIGH LATENCY ALERT: P99 = ${p99Latency}ms (threshold: 2000ms)`);
    }
    
    const errorRate = (this.goldenSignals.errors / Math.max(this.goldenSignals.traffic, 1)) * 100;
    if (errorRate > 1.0) {
      console.warn(`⚠️  HIGH ERROR RATE ALERT: ${errorRate.toFixed(2)}% (threshold: 1.0%)`);
    }
    
    if (this.goldenSignals.saturation > 85) {
      console.warn(`⚠️  HIGH SATURATION ALERT: ${this.goldenSignals.saturation.toFixed(1)}% (threshold: 85%)`);
    }
  }

  /**
   * Parse health signals from DevApp output
   * Single Responsibility: Output parsing
   */
  parseHealthSignals(output) {
    // Extract useful signals from DevApp output
    if (output.includes('Health OK')) {
      // Reset error counter on successful health check
      this.goldenSignals.errors = Math.max(0, this.goldenSignals.errors - 1);
    }
    
    if (output.includes('Tests passed')) {
      console.log('✅ Automated tests passed via DevApp');
    }
  }

  /**
   * Run comprehensive verification using DevApp
   * Dependency Inversion: Depends on DevApp interface
   */
  async runVerification() {
    console.log('🔍 Running comprehensive verification via DevApp...');
    
    try {
      const result = execSync(`${this.devappScript} verify`, {
        encoding: 'utf8',
        cwd: this.rootDir,
        timeout: 60000
      });
      
      console.log('✅ DevApp verification completed successfully');
      console.log(result);
      return { ok: true, output: result };
    } catch (error) {
      console.error('❌ DevApp verification failed:', error.message);
      return { ok: false, error: error.message };
    }
  }

  /**
   * Generate integration status report
   * Single Responsibility: Status reporting
   */
  generateStatusReport() {
    const report = {
      integration: 'DevApp-Fly',
      status: 'active',
      port: this.port,
      monitoring: 'golden_signals',
      goldenSignals: {
        ...this.goldenSignals,
        latency_p99: this.calculateP99Latency(),
        error_rate: this.calculateErrorRate()
      },
      timestamp: new Date().toISOString()
    };

    const reportPath = path.join(this.flyDir, '.monitoring', 'status-report.json');
    fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));
    
    return report;
  }

  calculateP99Latency() {
    const latencies = this.goldenSignals.latency;
    if (latencies.length === 0) return 0;
    
    const sorted = [...latencies].sort((a, b) => a - b);
    const p99Index = Math.floor(sorted.length * 0.99);
    return sorted[p99Index] || 0;
  }

  calculateErrorRate() {
    return (this.goldenSignals.errors / Math.max(this.goldenSignals.traffic, 1)) * 100;
  }
}

// CLI Interface
if (require.main === module) {
  const integrator = new DevAppFlyIntegrator();
  const command = process.argv[2];

  switch (command) {
    case 'init':
      integrator.initialize().catch(console.error);
      break;
    case 'start-integrated':
      integrator.startIntegrated().catch(console.error);
      break;
    case 'verify':
      integrator.runVerification().catch(console.error);
      break;
    case 'status':
      console.log(JSON.stringify(integrator.generateStatusReport(), null, 2));
      break;
    default:
      console.log(`
DevApp-Fly Integration CLI

Usage:
  node devapp-integration.js init              Initialize integration
  node devapp-integration.js start-integrated Start with DevApp automation
  node devapp-integration.js verify           Run comprehensive verification
  node devapp-integration.js status           Show integration status

Examples:
  npm run fly:devapp-mode    Start integrated development mode
      `);
  }
}

module.exports = DevAppFlyIntegrator;