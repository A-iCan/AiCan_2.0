/**
 * Enterprise Agent Coordinator - Salesforce Integration Patterns
 * Following Microsoft dependency injection and AWS service mesh architecture
 */

import { BaseAgent, AgentFactory } from "@/src/lib/agents/base-agent";
import { SystemHealthMonitorAgent } from "@/src/lib/ai-agents/system-health-monitor";
import { FlightPredictionAgent } from "@/src/lib/ai-agents/flight-prediction-agent";
import { BookingOptimizationAgent } from "@/src/lib/ai-agents/booking-optimization-agent";
import { PerformanceIntelligenceAgent } from "@/src/lib/ai-agents/performance-intelligence-agent";
import type { AgentConfig, SystemMetrics, AgentResponse } from "@/src/types/agents";

interface AgentCoordinatorConfig extends AgentConfig {
  healthCheckIntervalMs: number;
  agentRestartThreshold: number;
  coordinatorMode: 'active' | 'passive' | 'monitoring';
}

export class AgentCoordinator extends BaseAgent {
  private agents: Map<string, BaseAgent> = new Map();
  private healthCheckTimer?: NodeJS.Timeout;
  private coordinatorConfig: AgentCoordinatorConfig;

  constructor(config?: Partial<AgentCoordinatorConfig>) {
    super(config);
    this.coordinatorConfig = {
      environment: 'production',
      logging_level: 'info',
      timeout_ms: 30000,
      max_retries: 3,
      healthCheckIntervalMs: 30000,
      agentRestartThreshold: 3,
      coordinatorMode: 'active',
      ...config
    };
    
    this.log('info', 'AgentCoordinator initialized', { config: this.coordinatorConfig });
  }

  protected getAgentId(): string {
    return 'agent-coordinator';
  }

  async initialize(): Promise<AgentResponse<{ agentsCount: number }>> {
    try {
      this.log('info', 'Initializing enterprise agent ecosystem');

      await this.withRetry(async () => {
        // Initialize system health monitor
        const healthMonitor = AgentFactory.create(
          SystemHealthMonitorAgent, 
          this.coordinatorConfig
        );
        this.agents.set('system-health-monitor', healthMonitor);

        // Initialize flight prediction agent with mock Duffel client
        const flightPredictor = AgentFactory.create(
          FlightPredictionAgent,
          this.coordinatorConfig
        );
        this.agents.set('flight-prediction', flightPredictor);

        // Initialize booking optimization agent
        const bookingOptimizer = AgentFactory.create(
          BookingOptimizationAgent,
          this.coordinatorConfig
        );
        this.agents.set('booking-optimization', bookingOptimizer);

        // Initialize performance intelligence agent
        const performanceAgent = AgentFactory.create(
          PerformanceIntelligenceAgent,
          this.coordinatorConfig
        );
        this.agents.set('performance-intelligence', performanceAgent);
      });

      // Start health monitoring if in active mode
      if (this.coordinatorConfig.coordinatorMode === 'active') {
        await this.startHealthMonitoring();
      }

      this.log('info', 'Agent ecosystem initialized successfully', { 
        agentCount: this.agents.size,
        mode: this.coordinatorConfig.coordinatorMode
      });

      return this.createResponse(true, { agentsCount: this.agents.size });

    } catch (error) {
      const agentError = this.handleError(error);
      this.log('error', 'Failed to initialize agent ecosystem', { error: agentError.message });
      return this.createResponse(false, undefined, agentError.message);
    }
  }

  async getAgentHealth(): Promise<AgentResponse<Record<string, any>>> {
    try {
      const healthResults: Record<string, any> = {};

      for (const [agentId, agent] of this.agents.entries()) {
        try {
          const health = await agent.healthCheck();
          healthResults[agentId] = {
            status: health.success ? 'healthy' : 'unhealthy',
            lastCheck: health.timestamp,
            details: health.data
          };
        } catch (error) {
          healthResults[agentId] = {
            status: 'error',
            lastCheck: new Date().toISOString(),
            error: error instanceof Error ? error.message : 'Unknown error'
          };
        }
      }

      return this.createResponse(true, healthResults);

    } catch (error) {
      const agentError = this.handleError(error);
      return this.createResponse(false, undefined, agentError.message);
    }
  }

  async executeAgentOperation(
    agentId: string, 
    operation: string, 
    params?: any
  ): Promise<AgentResponse<any>> {
    try {
      const agent = this.agents.get(agentId);
      if (!agent) {
        throw new Error(`Agent ${agentId} not found`);
      }

      this.log('info', 'Executing agent operation', { agentId, operation });

      // Route operations to appropriate agent methods
      let result: any;
      switch (agentId) {
        case 'system-health-monitor':
          const healthMonitor = agent as SystemHealthMonitorAgent;
          result = await this.executeHealthMonitorOperation(healthMonitor, operation, params);
          break;
        
        case 'flight-prediction':
          const flightPredictor = agent as FlightPredictionAgent;
          result = await this.executeFlightPredictionOperation(flightPredictor, operation, params);
          break;

        case 'booking-optimization':
          const bookingOptimizer = agent as BookingOptimizationAgent;
          result = await this.executeBookingOptimizationOperation(bookingOptimizer, operation, params);
          break;

        case 'performance-intelligence':
          const performanceAgent = agent as PerformanceIntelligenceAgent;
          result = await this.executePerformanceOperation(performanceAgent, operation, params);
          break;

        default:
          throw new Error(`Unknown agent operation: ${agentId}.${operation}`);
      }

      return this.createResponse(true, result);

    } catch (error) {
      const agentError = this.handleError(error);
      this.log('error', 'Agent operation failed', { 
        agentId, 
        operation, 
        error: agentError.message 
      });
      return this.createResponse(false, undefined, agentError.message);
    }
  }

  private async executeHealthMonitorOperation(
    agent: SystemHealthMonitorAgent, 
    operation: string, 
    params: any
  ) {
    switch (operation) {
      case 'assessSystem':
        return await agent.assessSystemHealth(params);
      default:
        throw new Error(`Unknown health monitor operation: ${operation}`);
    }
  }

  private async executeFlightPredictionOperation(
    agent: FlightPredictionAgent, 
    operation: string, 
    params: any
  ) {
    switch (operation) {
      case 'predictPrices':
        return await agent.predictPrices(params);
      default:
        throw new Error(`Unknown flight prediction operation: ${operation}`);
    }
  }

  private async executeBookingOptimizationOperation(
    agent: BookingOptimizationAgent, 
    operation: string, 
    params: any
  ) {
    switch (operation) {
      case 'optimizeUserFlow':
        return await agent.optimizeUserFlow(params);
      case 'runABTest':
        return await agent.runABTest(params.variant, params.userId);
      case 'personalizeExperience':
        return await agent.personalizeExperience(params.userId, params.context);
      default:
        throw new Error(`Unknown booking optimization operation: ${operation}`);
    }
  }

  private async executePerformanceOperation(
    agent: PerformanceIntelligenceAgent, 
    operation: string, 
    params: any
  ) {
    switch (operation) {
      case 'monitorSLA':
        return await (agent as any).monitorSLA(params);
      case 'optimizePerformance':
        return await (agent as any).optimizePerformance(params);
      case 'predictPerformanceIssues':
        return await (agent as any).predictPerformanceIssues(params);
      case 'autoScale':
        return await (agent as any).autoScale(params);
      default:
        throw new Error(`Unknown performance operation: ${operation}`);
    }
  }

  private async startHealthMonitoring(): Promise<void> {
    this.healthCheckTimer = setInterval(async () => {
      try {
        const health = await this.getAgentHealth();
        if (!health.success) {
          this.log('error', 'Health check failed', { error: health.error });
        }
      } catch (error) {
        this.log('error', 'Health monitoring error', { 
          error: error instanceof Error ? error.message : 'Unknown error' 
        });
      }
    }, this.coordinatorConfig.healthCheckIntervalMs);

    this.log('info', 'Health monitoring started', { 
      interval: this.coordinatorConfig.healthCheckIntervalMs 
    });
  }

  async shutdown(): Promise<AgentResponse<{ message: string }>> {
    try {
      if (this.healthCheckTimer) {
        clearInterval(this.healthCheckTimer);
      }

      // Clear agent factory instances
      AgentFactory.clearInstances();

      this.log('info', 'Agent coordinator shut down successfully');
      
      return this.createResponse(true, { 
        message: `Agent coordinator shut down. ${this.agents.size} agents deactivated.` 
      });

    } catch (error) {
      const agentError = this.handleError(error);
      return this.createResponse(false, undefined, agentError.message);
    }
  }
}

export default AgentCoordinator;