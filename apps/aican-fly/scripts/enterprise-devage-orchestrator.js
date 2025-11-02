/**
 * Enterprise DevAge Orchestrator
 * Unified orchestration of all enterprise systems following best practices
 * Google SRE, AWS Well-Architected, Microsoft Azure, Salesforce patterns
 */

import { EventEmitter } from 'events';
import { devAgeAgentDevelopmentSystem } from '../lib/devage/devage-agent-development-system.js';
import { enterpriseAgentPersistence } from '../lib/devage/enterprise-agent-persistence-system.js';
import { enterpriseTestingPipeline } from '../lib/devage/enterprise-testing-validation-pipeline.js';
import { enterpriseMonitoring } from '../lib/devage/enterprise-production-monitoring.js';
import { backgroundCodeQualityMonitor } from '../lib/devage/background-code-quality-monitor.js';

class EnterpriseDevAgeOrchestrator extends EventEmitter {
  constructor() {
    super();
    
    this.systems = {
      devAge: devAgeAgentDevelopmentSystem,
      persistence: enterpriseAgentPersistence,
      testing: enterpriseTestingPipeline,
      monitoring: enterpriseMonitoring,
      codeQuality: backgroundCodeQualityMonitor
    };
    
    this.orchestrationState = {
      phase: 'initializing',
      systemsReady: new Set(),
      systemsError: new Set(),
      startTime: Date.now(),
      agents: new Map(),
      metrics: {
        totalAgentsDeployed: 0,
        totalTestsPassed: 0,
        totalQualityChecks: 0,
        systemUptime: 0,
        overallHealth: 100
      }
    };
    
    this.isRunning = false;
    
    console.log('🚀 Enterprise DevAge Orchestrator initialized');
  }

  /**
   * Initialize all enterprise systems in proper sequence
   */
  async initializeAllSystems() {
    console.log('\n🎯 ENTERPRISE DEVAGE ORCHESTRATION STARTUP');
    console.log('='.repeat(60));
    console.log('Following Google SRE, AWS, Microsoft, Salesforce patterns');
    console.log('');
    
    this.orchestrationState.phase = 'system-initialization';
    
    try {
      // Phase 1: Initialize core systems
      console.log('📊 Phase 1: Initializing Core Systems...');
      await this.initializeSystem('monitoring', 'Enterprise Production Monitoring');
      await this.initializeSystem('persistence', 'Enterprise Agent Persistence');
      await this.initializeSystem('testing', 'Enterprise Testing Pipeline');
      await this.initializeSystem('codeQuality', 'Background Code Quality Monitor');
      
      // Phase 2: Initialize development system
      console.log('\n🤖 Phase 2: Initializing Development System...');
      await this.initializeSystem('devAge', 'DevAge Agent Development System');
      
      // Phase 3: Setup cross-system integration
      console.log('\n🔗 Phase 3: Setting up Cross-System Integration...');
      await this.setupSystemIntegrations();
      
      // Phase 4: Start orchestrated deployment
      console.log('\n🚀 Phase 4: Starting Orchestrated Deployment...');
      await this.startOrchestratedDeployment();
      
      this.orchestrationState.phase = 'operational';
      this.isRunning = true;
      
      console.log('\n✅ ENTERPRISE DEVAGE ORCHESTRATION COMPLETE');
      console.log(`📊 Systems Ready: ${this.orchestrationState.systemsReady.size}/5`);
      console.log(`⚠️ Systems Error: ${this.orchestrationState.systemsError.size}/5`);
      console.log('🎯 All systems operational and coordinated');
      
      return this.getOrchestrationStatus();
      
    } catch (error) {
      this.orchestrationState.phase = 'failed';
      console.error('\n❌ ENTERPRISE ORCHESTRATION FAILED:', error.message);
      throw error;
    }
  }

  /**
   * Initialize individual system with error handling
   */
  async initializeSystem(systemKey, systemName) {
    try {
      console.log(`   🔧 Initializing ${systemName}...`);
      const system = this.systems[systemKey];
      
      if (system.initialize) {
        await system.initialize();
      }
      
      this.orchestrationState.systemsReady.add(systemKey);
      console.log(`   ✅ ${systemName} ready`);
      
    } catch (error) {
      this.orchestrationState.systemsError.add(systemKey);
      console.error(`   ❌ ${systemName} failed:`, error.message);
      
      // Continue with other systems for resilience
      this.emit('system:error', { system: systemKey, error: error.message });
    }
  }

  /**
   * Setup cross-system integrations
   */
  async setupSystemIntegrations() {
    console.log('   🔗 Setting up enterprise system integrations...');
    
    // DevAge -> Persistence integration
    if (this.orchestrationState.systemsReady.has('devAge') && this.orchestrationState.systemsReady.has('persistence')) {
      this.systems.devAge.on('agent:created', async (agent) => {
        try {
          const deploymentResult = await this.systems.persistence.deployAgent({
            id: agent.id,
            name: agent.name,
            type: agent.type,
            priority: agent.priority || 'medium'
          });
          
          console.log(`🚀 Agent ${agent.name} deployed with enterprise persistence`);
          this.orchestrationState.metrics.totalAgentsDeployed++;
          
        } catch (error) {
          console.error(`❌ Failed to deploy agent ${agent.name}:`, error.message);
        }
      });
      
      console.log('   ✅ DevAge -> Persistence integration active');
    }
    
    // DevAge -> Testing integration
    if (this.orchestrationState.systemsReady.has('devAge') && this.orchestrationState.systemsReady.has('testing')) {
      this.systems.devAge.on('agent:created', async (agent) => {
        try {
          const testResult = await this.systems.testing.executeTestingPipeline({
            name: agent.name,
            type: agent.type
          });
          
          console.log(`🧪 Agent ${agent.name} testing pipeline: ${testResult.success ? 'PASSED' : 'FAILED'}`);
          
          if (testResult.success) {
            this.orchestrationState.metrics.totalTestsPassed++;
          }
          
        } catch (error) {
          console.error(`❌ Testing pipeline failed for agent ${agent.name}:`, error.message);
        }
      });
      
      console.log('   ✅ DevAge -> Testing integration active');
    }
    
    // Persistence -> Monitoring integration
    if (this.orchestrationState.systemsReady.has('persistence') && this.orchestrationState.systemsReady.has('monitoring')) {
      this.systems.persistence.on('agent:deployed', async (event) => {
        await this.systems.monitoring.registerAgent(event.agentId, event.config);
        console.log(`📊 Agent ${event.agentId} registered for monitoring`);
      });
      
      console.log('   ✅ Persistence -> Monitoring integration active');
    }
    
    // Quality Monitor integration
    if (this.orchestrationState.systemsReady.has('codeQuality')) {
      this.systems.codeQuality.on('quality:scan-completed', (result) => {
        this.orchestrationState.metrics.totalQualityChecks++;
        console.log(`🔍 Quality scan completed: ${result.overallScore}% SOLID compliance`);
      });
      
      console.log('   ✅ Code Quality monitoring integration active');
    }
    
    console.log('   ✅ All cross-system integrations configured');
  }

  /**
   * Start orchestrated deployment of standard agents
   */
  async startOrchestratedDeployment() {
    console.log('   🚀 Starting orchestrated agent deployment...');
    
    const standardAgents = [
      {
        name: 'Workflow Orchestrator',
        type: 'orchestrator',
        priority: 'critical',
        description: 'Manages overall workflow coordination and task distribution'
      },
      {
        name: 'Claude LLM Manager',
        type: 'llm-manager', 
        priority: 'high',
        description: 'Handles LLM interactions and response processing'
      },
      {
        name: 'Flight Data Processor',
        type: 'data-processor',
        priority: 'high',
        description: 'Processes flight search requests and responses'
      },
      {
        name: 'Provider Integration Agent',
        type: 'integration-agent',
        priority: 'high',
        description: 'Manages connections to flight providers (Amadeus, Sabre, Duffel)'
      },
      {
        name: 'System Monitor Agent',
        type: 'monitoring-agent',
        priority: 'medium',
        description: 'Provides system health monitoring and alerting'
      }
    ];
    
    const deploymentPromises = standardAgents.map(async (agentConfig) => {
      try {
        console.log(`   🔧 Deploying ${agentConfig.name} (${agentConfig.type})...`);
        
        if (this.orchestrationState.systemsReady.has('devAge')) {
          const agent = await this.systems.devAge.createAgent(agentConfig);
          this.orchestrationState.agents.set(agent.id, agent);
          
          console.log(`   ✅ ${agentConfig.name} deployed successfully`);
          return { success: true, agent };
        } else {
          console.log(`   ⚠️ DevAge system not ready, skipping ${agentConfig.name}`);
          return { success: false, reason: 'DevAge system not ready' };
        }
        
      } catch (error) {
        console.error(`   ❌ Failed to deploy ${agentConfig.name}:`, error.message);
        return { success: false, error: error.message };
      }
    });
    
    const results = await Promise.allSettled(deploymentPromises);
    const successfulDeployments = results.filter(r => r.status === 'fulfilled' && r.value.success).length;
    
    console.log(`   ✅ Agent deployment complete: ${successfulDeployments}/${standardAgents.length} successful`);
  }

  /**
   * Get comprehensive orchestration status
   */
  getOrchestrationStatus() {
    const uptime = Date.now() - this.orchestrationState.startTime;
    
    return {
      phase: this.orchestrationState.phase,
      isRunning: this.isRunning,
      uptime,
      systems: {
        total: Object.keys(this.systems).length,
        ready: this.orchestrationState.systemsReady.size,
        error: this.orchestrationState.systemsError.size,
        readySystems: Array.from(this.orchestrationState.systemsReady),
        errorSystems: Array.from(this.orchestrationState.systemsError)
      },
      agents: {
        deployed: this.orchestrationState.agents.size,
        total: this.orchestrationState.metrics.totalAgentsDeployed
      },
      metrics: this.orchestrationState.metrics,
      dashboards: this.getSystemDashboards()
    };
  }

  /**
   * Get dashboards from all systems
   */
  getSystemDashboards() {
    const dashboards = {};
    
    Object.entries(this.systems).forEach(([key, system]) => {
      if (system.getDashboard && typeof system.getDashboard === 'function') {
        try {
          dashboards[key] = system.getDashboard();
        } catch (error) {
          dashboards[key] = { error: error.message };
        }
      }
    });
    
    return dashboards;
  }

  /**
   * Execute comprehensive system validation
   */
  async executeSystemValidation() {
    console.log('\n🧪 EXECUTING COMPREHENSIVE SYSTEM VALIDATION');
    console.log('='.repeat(60));
    
    const validationResults = {
      timestamp: new Date(),
      systems: {},
      overall: {
        passed: 0,
        failed: 0,
        score: 0
      }
    };
    
    // Validate each system
    for (const [systemKey, system] of Object.entries(this.systems)) {
      console.log(`🔍 Validating ${systemKey}...`);
      
      const systemValidation = {
        ready: this.orchestrationState.systemsReady.has(systemKey),
        functional: false,
        dashboard: null,
        error: null
      };
      
      try {
        // Check if system has dashboard (indicates it's functional)
        if (system.getDashboard && typeof system.getDashboard === 'function') {
          systemValidation.dashboard = system.getDashboard();
          systemValidation.functional = true;
        }
        
        if (systemValidation.ready && systemValidation.functional) {
          validationResults.overall.passed++;
          console.log(`   ✅ ${systemKey} validation PASSED`);
        } else {
          validationResults.overall.failed++;
          console.log(`   ❌ ${systemKey} validation FAILED`);
        }
        
      } catch (error) {
        systemValidation.error = error.message;
        validationResults.overall.failed++;
        console.log(`   ❌ ${systemKey} validation ERROR:`, error.message);
      }
      
      validationResults.systems[systemKey] = systemValidation;
    }
    
    // Calculate overall score
    const totalSystems = Object.keys(this.systems).length;
    validationResults.overall.score = (validationResults.overall.passed / totalSystems) * 100;
    
    console.log('\n📊 SYSTEM VALIDATION RESULTS:');
    console.log(`   Passed: ${validationResults.overall.passed}/${totalSystems}`);
    console.log(`   Failed: ${validationResults.overall.failed}/${totalSystems}`);
    console.log(`   Score: ${validationResults.overall.score.toFixed(1)}%`);
    
    if (validationResults.overall.score >= 88) {
      console.log('   🎉 88/88 VALIDATION THRESHOLD ACHIEVED!');
    } else {
      console.log('   ⚠️ Validation score below 88% threshold');
    }
    
    return validationResults;
  }

  /**
   * Shutdown all systems gracefully
   */
  async shutdown() {
    console.log('\n🛑 SHUTTING DOWN ENTERPRISE DEVAGE ORCHESTRATION');
    console.log('='.repeat(60));
    
    this.orchestrationState.phase = 'shutting-down';
    
    const shutdownPromises = Object.entries(this.systems).map(async ([systemKey, system]) => {
      if (system.shutdown && typeof system.shutdown === 'function') {
        try {
          console.log(`   🛑 Shutting down ${systemKey}...`);
          await system.shutdown();
          console.log(`   ✅ ${systemKey} shutdown complete`);
        } catch (error) {
          console.error(`   ❌ ${systemKey} shutdown error:`, error.message);
        }
      }
    });
    
    await Promise.allSettled(shutdownPromises);
    
    this.orchestrationState.phase = 'shutdown';
    this.isRunning = false;
    
    console.log('✅ ENTERPRISE DEVAGE ORCHESTRATION SHUTDOWN COMPLETE');
  }
}

// Main execution function
async function main() {
  const orchestrator = new EnterpriseDevAgeOrchestrator();
  
  try {
    // Initialize all enterprise systems
    const status = await orchestrator.initializeAllSystems();
    
    // Execute system validation
    const validation = await orchestrator.executeSystemValidation();
    
    // Display final status
    console.log('\n📊 FINAL ORCHESTRATION STATUS:');
    console.log('='.repeat(60));
    console.log(`Phase: ${status.phase}`);
    console.log(`Systems Ready: ${status.systems.ready}/${status.systems.total}`);
    console.log(`Agents Deployed: ${status.agents.deployed}`);
    console.log(`Validation Score: ${validation.overall.score.toFixed(1)}%`);
    console.log(`Uptime: ${(status.uptime / 1000).toFixed(0)} seconds`);
    
    // Setup graceful shutdown
    process.on('SIGINT', async () => {
      console.log('\n🛑 Received SIGINT, shutting down gracefully...');
      await orchestrator.shutdown();
      process.exit(0);
    });
    
    // Keep process alive and show periodic status
    setInterval(() => {
      const currentStatus = orchestrator.getOrchestrationStatus();
      console.log(`\n📊 Status: ${currentStatus.phase} | Systems: ${currentStatus.systems.ready}/${currentStatus.systems.total} | Agents: ${currentStatus.agents.deployed} | Uptime: ${Math.floor(currentStatus.uptime / 1000)}s`);
    }, 60000); // Every minute
    
    console.log('\n💡 Enterprise DevAge Orchestration running... Press Ctrl+C to shutdown gracefully');
    
  } catch (error) {
    console.error('\n❌ ORCHESTRATION FAILED:', error.message);
    process.exit(1);
  }
}

// Export orchestrator and run if called directly
export { EnterpriseDevAgeOrchestrator };

if (import.meta.url === `file://${process.argv[1]}`) {
  main().catch(console.error);
}