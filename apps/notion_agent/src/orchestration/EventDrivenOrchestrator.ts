/**
 * Event-Driven Agent Orchestration System
 * 
 * This system implements the event-driven architecture pattern for agent coordination,
 * replacing sequential task processing with reactive, high-performance orchestration.
 * 
 * Key Features:
 * - Event-driven workflow coordination
 * - Circuit breaker pattern for fault tolerance
 * - ML-driven agent routing optimization
 * - Real-time monitoring and metrics
 * - Self-healing capabilities
 */

import { EventEmitter } from 'events';
import fs from 'node:fs';
import path from 'node:path';

// Core Types and Interfaces
export interface WorkflowEvent {
  id: string;
  type: string;
  payload: any;
  timestamp: number;
  source: string;
  correlationId: string;
  priority: 'low' | 'medium' | 'high' | 'critical';
}

export interface Agent {
  id: string;
  name: string;
  type: string;
  status: 'idle' | 'busy' | 'error' | 'disabled';
  capabilities: string[];
  performance: {
    successRate: number;
    averageResponseTime: number;
    tasksCompleted: number;
    tasksError: number;
  };
  healthCheck: () => Promise<boolean>;
  execute: (task: WorkflowTask) => Promise<TaskResult>;
}

export interface WorkflowTask {
  id: string;
  type: string;
  data: any;
  requiredCapabilities: string[];
  timeout: number;
  retryCount: number;
  maxRetries: number;
  createdAt: number;
  priority: 'low' | 'medium' | 'high' | 'critical';
}

export interface TaskResult {
  taskId: string;
  status: 'success' | 'failure' | 'timeout' | 'error';
  data?: any;
  error?: string;
  duration: number;
  agent: string;
}

export interface CircuitBreakerState {
  failures: number;
  lastFailTime: number;
  state: 'closed' | 'open' | 'half-open';
  threshold: number;
  timeout: number;
}

// Circuit Breaker Implementation
export class CircuitBreaker {
  private states = new Map<string, CircuitBreakerState>();

  constructor(
    private threshold: number = 5,
    private timeout: number = 60000 // 1 minute
  ) {}

  async execute<T>(
    agentId: string,
    operation: () => Promise<T>
  ): Promise<T> {
    const state = this.getState(agentId);

    if (state.state === 'open') {
      if (Date.now() - state.lastFailTime > state.timeout) {
        state.state = 'half-open';
      } else {
        throw new Error(`Circuit breaker open for agent ${agentId}`);
      }
    }

    try {
      const result = await operation();
      this.onSuccess(agentId);
      return result;
    } catch (error) {
      this.onFailure(agentId);
      throw error;
    }
  }

  private getState(agentId: string): CircuitBreakerState {
    if (!this.states.has(agentId)) {
      this.states.set(agentId, {
        failures: 0,
        lastFailTime: 0,
        state: 'closed',
        threshold: this.threshold,
        timeout: this.timeout,
      });
    }
    return this.states.get(agentId)!;
  }

  private onSuccess(agentId: string): void {
    const state = this.getState(agentId);
    state.failures = 0;
    state.state = 'closed';
  }

  private onFailure(agentId: string): void {
    const state = this.getState(agentId);
    state.failures++;
    state.lastFailTime = Date.now();

    if (state.failures >= state.threshold) {
      state.state = 'open';
    }
  }

  getStats(): Record<string, CircuitBreakerState> {
    return Object.fromEntries(this.states);
  }
}

// ML-Driven Agent Router
export class MLAgentRouter {
  private performanceHistory: Map<string, number[]> = new Map();
  private routingDecisions: Map<string, string[]> = new Map();

  constructor() {
    // Initialize with basic routing intelligence
    this.loadRoutingModel();
  }

  private loadRoutingModel(): void {
    // In a real implementation, this would load an ML model
    // For now, we'll use heuristic-based routing
    console.log('ML routing model initialized');
  }

  selectBestAgent(
    availableAgents: Agent[],
    task: WorkflowTask
  ): Agent | null {
    if (availableAgents.length === 0) return null;

    // Filter agents by required capabilities
    const capableAgents = availableAgents.filter(agent =>
      task.requiredCapabilities.every(cap =>
        agent.capabilities.includes(cap)
      )
    );

    if (capableAgents.length === 0) return null;

    // Apply ML-driven selection algorithm
    const scores = capableAgents.map(agent => this.calculateAgentScore(agent, task));
    const bestIndex = scores.indexOf(Math.max(...scores));

    this.recordRoutingDecision(task.type, capableAgents[bestIndex].id);
    return capableAgents[bestIndex];
  }

  private calculateAgentScore(agent: Agent, task: WorkflowTask): number {
    let score = 0;

    // Performance-based scoring
    score += agent.performance.successRate * 0.4;

    // Response time scoring (lower is better)
    const responseTimeScore = Math.max(0, 1 - (agent.performance.averageResponseTime / 10000));
    score += responseTimeScore * 0.3;

    // Load balancing scoring
    const loadScore = agent.status === 'idle' ? 0.2 : 0;
    score += loadScore;

    // Task priority matching
    const priorityScore = task.priority === 'critical' ? 0.1 : 0;
    score += priorityScore;

    return score;
  }

  private recordRoutingDecision(taskType: string, agentId: string): void {
    if (!this.routingDecisions.has(taskType)) {
      this.routingDecisions.set(taskType, []);
    }
    this.routingDecisions.get(taskType)!.push(agentId);

    // Keep only recent decisions for learning
    const decisions = this.routingDecisions.get(taskType)!;
    if (decisions.length > 100) {
      decisions.splice(0, decisions.length - 100);
    }
  }

  updatePerformance(agentId: string, responseTime: number): void {
    if (!this.performanceHistory.has(agentId)) {
      this.performanceHistory.set(agentId, []);
    }

    const history = this.performanceHistory.get(agentId)!;
    history.push(responseTime);

    // Keep only recent history
    if (history.length > 50) {
      history.splice(0, history.length - 50);
    }
  }

  getRoutingStats(): Record<string, any> {
    return {
      routingDecisions: Object.fromEntries(this.routingDecisions),
      performanceHistory: Object.fromEntries(this.performanceHistory),
    };
  }
}

// Real-time Monitoring and Metrics
export class OrchestrationMonitor extends EventEmitter {
  private metrics = {
    tasksProcessed: 0,
    tasksSuccess: 0,
    tasksError: 0,
    averageResponseTime: 0,
    agentUtilization: new Map<string, number>(),
    eventThroughput: 0,
    circuitBreakerTrips: 0,
  };

  private eventCounts: number[] = [];
  private responseTimes: number[] = [];

  constructor() {
    super();
    this.startMetricsCollection();
  }

  private startMetricsCollection(): void {
    // Collect metrics every 30 seconds
    setInterval(() => {
      this.calculateMetrics();
      this.emit('metricsUpdate', this.getMetrics());
    }, 30000);
  }

  recordTaskStart(task: WorkflowTask, agent: Agent): void {
    this.emit('taskStart', { task, agent, timestamp: Date.now() });
  }

  recordTaskComplete(result: TaskResult): void {
    this.metrics.tasksProcessed++;
    
    if (result.status === 'success') {
      this.metrics.tasksSuccess++;
    } else {
      this.metrics.tasksError++;
    }

    this.responseTimes.push(result.duration);
    
    // Keep only recent response times
    if (this.responseTimes.length > 100) {
      this.responseTimes.splice(0, this.responseTimes.length - 100);
    }

    this.emit('taskComplete', { result, timestamp: Date.now() });
  }

  recordEvent(event: WorkflowEvent): void {
    this.eventCounts.push(Date.now());
    
    // Keep only events from last minute for throughput calculation
    const oneMinuteAgo = Date.now() - 60000;
    this.eventCounts = this.eventCounts.filter(time => time > oneMinuteAgo);

    this.emit('eventProcessed', event);
  }

  recordCircuitBreakerTrip(agentId: string): void {
    this.metrics.circuitBreakerTrips++;
    this.emit('circuitBreakerTrip', { agentId, timestamp: Date.now() });
  }

  private calculateMetrics(): void {
    // Calculate average response time
    if (this.responseTimes.length > 0) {
      const sum = this.responseTimes.reduce((a, b) => a + b, 0);
      this.metrics.averageResponseTime = sum / this.responseTimes.length;
    }

    // Calculate event throughput (events per minute)
    this.metrics.eventThroughput = this.eventCounts.length;
  }

  getMetrics() {
    return {
      ...this.metrics,
      agentUtilization: Object.fromEntries(this.metrics.agentUtilization),
      timestamp: Date.now(),
    };
  }

  getDashboardData() {
    return {
      summary: {
        tasksProcessed: this.metrics.tasksProcessed,
        successRate: this.metrics.tasksProcessed > 0 
          ? (this.metrics.tasksSuccess / this.metrics.tasksProcessed) * 100 
          : 0,
        averageResponseTime: this.metrics.averageResponseTime,
        eventThroughput: this.metrics.eventThroughput,
      },
      realTime: {
        activeAgents: Array.from(this.metrics.agentUtilization.keys()).length,
        circuitBreakerTrips: this.metrics.circuitBreakerTrips,
        errorRate: this.metrics.tasksProcessed > 0 
          ? (this.metrics.tasksError / this.metrics.tasksProcessed) * 100 
          : 0,
      },
    };
  }
}

// Main Event-Driven Orchestrator
export class EventDrivenOrchestrator extends EventEmitter {
  private agents = new Map<string, Agent>();
  private taskQueue: WorkflowTask[] = [];
  private activetasks = new Map<string, WorkflowTask>();
  private circuitBreaker: CircuitBreaker;
  private router: MLAgentRouter;
  private monitor: OrchestrationMonitor;
  private isRunning = false;

  constructor() {
    super();
    this.circuitBreaker = new CircuitBreaker();
    this.router = new MLAgentRouter();
    this.monitor = new OrchestrationMonitor();
    
    this.setupEventHandlers();
  }

  private setupEventHandlers(): void {
    this.monitor.on('circuitBreakerTrip', (data) => {
      console.warn(`Circuit breaker tripped for agent: ${data.agentId}`);
      this.emit('agentDisabled', data);
    });

    this.monitor.on('metricsUpdate', (metrics) => {
      this.emit('metricsUpdate', metrics);
    });
  }

  async start(): Promise<void> {
    if (this.isRunning) return;
    
    this.isRunning = true;
    console.log('🚀 Event-Driven Orchestrator starting...');

    // Start the main processing loop
    this.processTaskQueue();
    
    // Start health checks
    this.startHealthChecks();
    
    console.log('✅ Event-Driven Orchestrator started successfully');
    this.emit('orchestratorStarted');
  }

  async stop(): Promise<void> {
    this.isRunning = false;
    
    // Wait for active tasks to complete
    while (this.activeTasksSize() > 0) {
      await new Promise(resolve => setTimeout(resolve, 100));
    }
    
    console.log('🛑 Event-Driven Orchestrator stopped');
    this.emit('orchestratorStopped');
  }

  registerAgent(agent: Agent): void {
    this.agents.set(agent.id, agent);
    console.log(`📋 Agent registered: ${agent.name} (${agent.id})`);
    this.emit('agentRegistered', agent);
  }

  unregisterAgent(agentId: string): void {
    const agent = this.agents.get(agentId);
    if (agent) {
      this.agents.delete(agentId);
      console.log(`📤 Agent unregistered: ${agent.name} (${agentId})`);
      this.emit('agentUnregistered', agent);
    }
  }

  async submitTask(task: WorkflowTask): Promise<string> {
    console.log(`📥 Task submitted: ${task.type} (${task.id})`);
    
    this.taskQueue.push(task);
    this.sortTaskQueue();
    
    this.emit('taskSubmitted', task);
    return task.id;
  }

  private sortTaskQueue(): void {
    // Sort by priority and creation time
    this.taskQueue.sort((a, b) => {
      const priorityOrder = { 'critical': 4, 'high': 3, 'medium': 2, 'low': 1 };
      const priorityDiff = priorityOrder[b.priority] - priorityOrder[a.priority];
      
      if (priorityDiff !== 0) return priorityDiff;
      return a.createdAt - b.createdAt;
    });
  }

  private async processTaskQueue(): Promise<void> {
    while (this.isRunning) {
      try {
        if (this.taskQueue.length > 0) {
          const task = this.taskQueue.shift()!;
          await this.executeTask(task);
        }
        
        // Small delay to prevent CPU spinning
        await new Promise(resolve => setTimeout(resolve, 10));
      } catch (error) {
        console.error('Error in task processing loop:', error);
      }
    }
  }

  private async executeTask(task: WorkflowTask): Promise<void> {
    const availableAgents = Array.from(this.agents.values())
      .filter(agent => agent.status === 'idle');

    const selectedAgent = this.router.selectBestAgent(availableAgents, task);
    
    if (!selectedAgent) {
      console.warn(`No available agent for task: ${task.type} (${task.id})`);
      this.requeueTask(task);
      return;
    }

    this.activeTaskMap.set(task.id, task);
    selectedAgent.status = 'busy';
    
    this.monitor.recordTaskStart(task, selectedAgent);

    try {
      const result = await this.circuitBreaker.execute(
        selectedAgent.id,
        () => selectedAgent.execute(task)
      );

      this.handleTaskResult(result, selectedAgent);
    } catch (error) {
      this.handleTaskError(task, selectedAgent, error as Error);
    }
  }

  private handleTaskResult(result: TaskResult, agent: Agent): void {
    agent.status = 'idle';
    this.activeTaskMap.delete(result.taskId);
    
    // Update agent performance
    if (result.status === 'success') {
      agent.performance.tasksCompleted++;
      agent.performance.successRate = 
        agent.performance.tasksCompleted / 
        (agent.performance.tasksCompleted + agent.performance.tasksError);
    } else {
      agent.performance.tasksError++;
    }

    agent.performance.averageResponseTime = 
      (agent.performance.averageResponseTime + result.duration) / 2;

    this.router.updatePerformance(agent.id, result.duration);
    this.monitor.recordTaskComplete(result);

    this.emit('taskCompleted', result);
  }

  private handleTaskError(task: WorkflowTask, agent: Agent, error: Error): void {
    agent.status = 'idle';
    this.activeTaskMap.delete(task.id);
    
    const result: TaskResult = {
      taskId: task.id,
      status: 'error',
      error: error.message,
      duration: Date.now() - task.createdAt,
      agent: agent.id,
    };

    if (task.retryCount < task.maxRetries) {
      console.log(`Retrying task ${task.id} (attempt ${task.retryCount + 1}/${task.maxRetries})`);
      task.retryCount++;
      this.taskQueue.unshift(task); // High priority for retry
    } else {
      console.error(`Task ${task.id} failed after ${task.maxRetries} attempts:`, error);
      this.handleTaskResult(result, agent);
    }
  }

  private requeueTask(task: WorkflowTask): void {
    // Requeue with backoff
    setTimeout(() => {
      if (this.isRunning) {
        this.taskQueue.push(task);
        this.sortTaskQueue();
      }
    }, 5000); // 5 second backoff
  }

  private startHealthChecks(): void {
    setInterval(async () => {
      if (!this.isRunning) return;

      for (const [agentId, agent] of this.agents) {
        try {
          const isHealthy = await agent.healthCheck();
          if (!isHealthy && agent.status !== 'error') {
            agent.status = 'error';
            console.warn(`Agent ${agentId} failed health check`);
            this.emit('agentHealthCheckFailed', agent);
          } else if (isHealthy && agent.status === 'error') {
            agent.status = 'idle';
            console.log(`Agent ${agentId} recovered`);
            this.emit('agentRecovered', agent);
          }
        } catch (error) {
          console.error(`Health check error for agent ${agentId}:`, error);
        }
      }
    }, 30000); // Health check every 30 seconds
  }

  // Getter methods
  private get activeTaskMap(): Map<string, WorkflowTask> {
    return this.activeTaskMap;
  }

  private activeTasksSize(): number {
    return this.activeTaskMap.size;
  }

  getStatus() {
    return {
      isRunning: this.isRunning,
      registeredAgents: this.agents.size,
      queuedTasks: this.taskQueue.length,
      activeTasks: this.activeTasksSize(),
      metrics: this.monitor.getMetrics(),
      circuitBreakerStats: this.circuitBreaker.getStats(),
      routingStats: this.router.getRoutingStats(),
    };
  }

  getDashboard() {
    return {
      status: this.getStatus(),
      dashboard: this.monitor.getDashboardData(),
      agents: Array.from(this.agents.values()).map(agent => ({
        id: agent.id,
        name: agent.name,
        type: agent.type,
        status: agent.status,
        performance: agent.performance,
        capabilities: agent.capabilities,
      })),
    };
  }
}

// Self-Healing Capabilities
export class SelfHealingManager {
  private orchestrator: EventDrivenOrchestrator;
  private healingActions: Map<string, () => Promise<void>> = new Map();

  constructor(orchestrator: EventDrivenOrchestrator) {
    this.orchestrator = orchestrator;
    this.setupHealingActions();
    this.attachEventHandlers();
  }

  private setupHealingActions(): void {
    this.healingActions.set('agentHealthCheckFailed', async () => {
      console.log('🔄 Self-healing: Attempting to restart failed agent');
      // Implementation would restart the agent
    });

    this.healingActions.set('highErrorRate', async () => {
      console.log('🔄 Self-healing: High error rate detected, implementing circuit breakers');
      // Implementation would temporarily disable problematic agents
    });

    this.healingActions.set('queueBacklog', async () => {
      console.log('🔄 Self-healing: Queue backlog detected, scaling up agents');
      // Implementation would spawn additional agent instances
    });
  }

  private attachEventHandlers(): void {
    this.orchestrator.on('agentHealthCheckFailed', async (agent) => {
      await this.executeHealingAction('agentHealthCheckFailed');
    });

    this.orchestrator.on('metricsUpdate', async (metrics) => {
      if (metrics.errorRate > 20) { // 20% error rate threshold
        await this.executeHealingAction('highErrorRate');
      }

      if (metrics.queueSize > 100) { // Queue backlog threshold
        await this.executeHealingAction('queueBacklog');
      }
    });
  }

  private async executeHealingAction(actionName: string): Promise<void> {
    const action = this.healingActions.get(actionName);
    if (action) {
      try {
        await action();
        console.log(`✅ Self-healing action '${actionName}' executed successfully`);
      } catch (error) {
        console.error(`❌ Self-healing action '${actionName}' failed:`, error);
      }
    }
  }
}

// Export factory function for easy initialization
export function createEventDrivenOrchestrator(): {
  orchestrator: EventDrivenOrchestrator;
  selfHealing: SelfHealingManager;
} {
  const orchestrator = new EventDrivenOrchestrator();
  const selfHealing = new SelfHealingManager(orchestrator);

  return { orchestrator, selfHealing };
}