/**
 * AI GRIND - 80% AI AUTOMATION SYSTEM
 * Entry point for the autonomous development system
 * Following enterprise patterns from Google, AWS, Microsoft, Salesforce
 */

import { createRequire } from 'module';
const require = createRequire(import.meta.url);

export { 
  AIGrindOrchestrator 
} from './orchestrator/ai-grind-orchestrator.js';

export { 
  AIGrindAgentManager,
  type IAgentManager,
  type AgentDeploymentConfig,
  type AgentStatus 
} from './agents/agent-manager.js';

export { 
  AIGrindSystemHealthMonitor,
  type ISystemHealthMonitor,
  type SystemHealthReport,
  type SLAReport 
} from './monitoring/system-health.js';

export { 
  type AIGrindConfig,
  type AutonomousAgent,
  type AgentType,
  type AIModel,
  type TaskOrchestration,
  type AIGrindMetrics,
  type EnterpriseIntegration,
  AgentCapability
} from './core/architecture.js';

import { AIGrindOrchestrator } from './orchestrator/ai-grind-orchestrator.js';
import { AIGrindAgentManager } from './agents/agent-manager.js';
import { AIGrindSystemHealthMonitor } from './monitoring/system-health.js';
import type { AIGrindConfig } from './core/architecture.js';

/**
 * Main AI Grind System - Coordinates all autonomous agents
 */
export class AIGrindSystem {
  private orchestrator: AIGrindOrchestrator;
  private agentManager: AIGrindAgentManager;
  private healthMonitor: AIGrindSystemHealthMonitor;
  private config: AIGrindConfig;
  private initialized: boolean = false;

  constructor(config?: Partial<AIGrindConfig>) {
    this.config = this.createDefaultConfig(config);
    this.orchestrator = new AIGrindOrchestrator(this.config);
    this.agentManager = new AIGrindAgentManager(this.config);
    this.healthMonitor = new AIGrindSystemHealthMonitor(this.config);
  }

  private createDefaultConfig(override?: Partial<AIGrindConfig>): AIGrindConfig {
    const defaultConfig: AIGrindConfig = {
      targetAutomation: 0.8, // 80% AI automation target
      models: {
        reasoning: 'gpt-5-pro',
        coding: 'claude-code-cli', 
        research: 'gemini-2.5-pro',
        coordination: 'gpt-5-orchestrator'
      },
      enterprise: {
        slaTarget: 0.999, // 99.9% uptime
        errorBudget: 0.001,
        maxLatency: 2000, // 2s response time
        throughput: 100 // tasks per minute
      },
      security: {
        encryptionAtRest: true,
        zeroTrustAccess: true,
        auditLogging: true,
        secretRotation: true
      }
    };

    return { ...defaultConfig, ...override };
  }

  /**
   * Initialize the complete AI Grind system
   */
  public async initialize(): Promise<void> {
    if (this.initialized) {
      console.log('⚠️ AI Grind System already initialized');
      return;
    }

    console.log('🚀 Initializing AI Grind System - 80% Automation Target');
    console.log(`🎯 Target: ${this.config.targetAutomation * 100}% automation`);
    console.log(`📊 SLA Target: ${this.config.enterprise.slaTarget * 100}% uptime`);

    try {
      // Initialize core components in order
      await this.healthMonitor.initialize();
      console.log('✅ Health monitoring initialized');

      await this.orchestrator.initialize();
      console.log('✅ Orchestrator initialized');

      await this.agentManager.initialize();
      console.log('✅ Agent manager initialized');

      this.initialized = true;
      console.log('🎉 AI Grind System fully operational');

      // Start system health reporting
      this.startSystemReporting();

    } catch (error) {
      console.error('❌ Failed to initialize AI Grind System:', error);
      throw error;
    }
  }

  private startSystemReporting(): void {
    // Report system status every 5 minutes
    setInterval(async () => {
      try {
        const metrics = await this.healthMonitor.getSystemMetrics();
        const agents = await this.agentManager.getAllAgents();
        
        console.log('\n📊 AI GRIND SYSTEM REPORT:');
        console.log(`🤖 Active Agents: ${agents.length}`);
        console.log(`🎯 Automation Level: ${metrics.overall.automationPercentage.toFixed(1)}%`);
        console.log(`⚡ Task Throughput: ${metrics.overall.taskThroughput}/min`);
        console.log(`✅ System Reliability: ${(metrics.enterprise.slaCompliance * 100).toFixed(2)}%`);
        console.log(`💰 Cost Efficiency: ${metrics.overall.costEfficiency.toFixed(1)}%`);

        if (metrics.overall.automationPercentage >= 80) {
          console.log('🎯 80% AI GRIND TARGET ACHIEVED! ✨');
        }

      } catch (error) {
        console.error('❌ System reporting error:', error);
      }
    }, 300000); // 5 minutes
  }

  /**
   * Get current system status
   */
  public async getSystemStatus(): Promise<{
    initialized: boolean;
    metrics: any;
    agents: any[];
    health: any;
  }> {
    if (!this.initialized) {
      return {
        initialized: false,
        metrics: null,
        agents: [],
        health: null
      };
    }

    const [metrics, agents, health] = await Promise.all([
      this.healthMonitor.getSystemMetrics(),
      this.agentManager.getAllAgents(),
      this.healthMonitor.checkSystemHealth()
    ]);

    return {
      initialized: true,
      metrics,
      agents,
      health
    };
  }

  /**
   * Deploy additional agents dynamically
   */
  public async scaleSystem(targetAgentCount: number): Promise<void> {
    if (!this.initialized) {
      throw new Error('System must be initialized before scaling');
    }

    await this.agentManager.scaleAgents(targetAgentCount);
    console.log(`📈 System scaled to ${targetAgentCount} agents`);
  }

  /**
   * Graceful system shutdown
   */
  public async shutdown(): Promise<void> {
    if (!this.initialized) {
      console.log('System not initialized, nothing to shutdown');
      return;
    }

    console.log('🔄 Shutting down AI Grind System...');

    try {
      await this.agentManager.shutdown();
      console.log('✅ Agent manager shutdown');

      await this.orchestrator.shutdown();
      console.log('✅ Orchestrator shutdown');

      await this.healthMonitor.shutdown();
      console.log('✅ Health monitor shutdown');

      this.initialized = false;
      console.log('🔴 AI Grind System shutdown complete');

    } catch (error) {
      console.error('❌ Error during shutdown:', error);
      throw error;
    }
  }

  /**
   * Check if system has achieved 80% automation target
   */
  public async hasAchievedTarget(): Promise<boolean> {
    if (!this.initialized) return false;
    
    const metrics = await this.healthMonitor.getSystemMetrics();
    return metrics.overall.automationPercentage >= 80;
  }
}

/**
 * Quick start function for CLI usage
 */
export async function startAIGrind(config?: Partial<AIGrindConfig>): Promise<AIGrindSystem> {
  const system = new AIGrindSystem(config);
  await system.initialize();
  return system;
}

// CLI execution support
export async function main(): Promise<void> {
  console.log('🚀 Starting AI Grind - 80% Automation System');
  
  try {
    const system = await startAIGrind();
    
    // Keep system running
    process.on('SIGTERM', async () => {
      console.log('📡 Received SIGTERM, shutting down gracefully...');
      await system.shutdown();
      process.exit(0);
    });

    process.on('SIGINT', async () => {
      console.log('📡 Received SIGINT, shutting down gracefully...');
      await system.shutdown();
      process.exit(0);
    });

    // Check if target achieved
    const targetAchieved = await system.hasAchievedTarget();
    if (targetAchieved) {
      console.log('🎉 80% AI GRIND TARGET ACHIEVED! System operational.');
    } else {
      console.log('⏳ Working towards 80% AI Grind target...');
    }

    console.log('💡 AI Grind System is now running. Press Ctrl+C to stop.');

  } catch (error) {
    console.error('💥 Failed to start AI Grind System:', error);
    process.exit(1);
  }
}

// Allow direct execution
if (import.meta.url === `file://${process.argv[1]}`) {
  main().catch(console.error);
}