/**
 * S2 Coordination System - Multi-Terminal Agent Coordination
 * Purpose: Coordinate concerted efforts across multiple terminals and agents
 * Following enterprise patterns for distributed system coordination
 */

import EventEmitter from 'events';
import { writeFileSync, readFileSync, existsSync } from 'fs';
import { join } from 'path';

// S2 Coordination Hub for Multi-Terminal Operations
export class S2CoordinationSystem extends EventEmitter {
  constructor(config = {}) {
    super();
    this.systemId = config.systemId || 'S2-MAIN';
    this.coordinationPath = config.coordinationPath || '/tmp/s2-coordination';
    this.terminals = new Map();
    this.agents = new Map();
    this.activeOperations = new Map();
    this.observabilityAgent = null; // 0BS Agent reference
    
    this.status = {
      initialized: false,
      activeTerminals: 0,
      activeAgents: 0,
      coordinations: 0,
      lastSync: null
    };
    
    this.init();
  }

  async init() {
    try {
      // Create coordination directory
      const { mkdirSync } = await import('fs');
      const { resolve } = await import('path');
      
      // Resolve absolute path for coordination directory
      const absolutePath = resolve(this.coordinationPath);
      
      mkdirSync(absolutePath, { recursive: true });
      
      this.status.initialized = true;
      this.status.lastSync = new Date().toISOString();
      
      console.log(`✅ S2 Coordination System initialized`);
      console.log(`📁 Coordination path: ${this.coordinationPath}`);
      
      this.emit('s2:initialized', this.systemId);
    } catch (error) {
      console.error(`❌ S2 Coordination initialization failed:`, error);
      throw error;
    }
  }

  // Register terminal for coordination
  registerTerminal(terminalId, config = {}) {
    const terminal = {
      id: terminalId,
      status: 'registered',
      lastActivity: new Date().toISOString(),
      processes: [],
      capabilities: config.capabilities || [],
      metadata: config.metadata || {}
    };
    
    this.terminals.set(terminalId, terminal);
    this.status.activeTerminals = this.terminals.size;
    
    this.logCoordinationEvent('terminal_registered', {
      terminalId,
      capabilities: terminal.capabilities,
      activeTerminals: this.status.activeTerminals
    });
    
    this.emit('terminal:registered', terminal);
    return terminal;
  }

  // Register agent for coordination
  registerAgent(agentId, agentInstance) {
    const agent = {
      id: agentId,
      instance: agentInstance,
      type: agentInstance.type || 'generic',
      status: 'registered',
      lastActivity: new Date().toISOString(),
      capabilities: agentInstance.responsibilities || [],
      metrics: agentInstance.metrics || {}
    };
    
    this.agents.set(agentId, agent);
    this.status.activeAgents = this.agents.size;
    
    // Special handling for 0BS Agent (Observability/Monitoring)
    if (agentInstance.type === 'observability' || agentId.includes('0BS')) {
      this.observabilityAgent = agent;
      console.log(`🔍 0BS Agent registered for monitoring fake claims`);
    }
    
    this.logCoordinationEvent('agent_registered', {
      agentId,
      type: agent.type,
      capabilities: agent.capabilities,
      activeAgents: this.status.activeAgents
    });
    
    this.emit('agent:registered', agent);
    return agent;
  }

  // Coordinate concerted effort across terminals and agents
  async coordinateConcentedEffort(operation) {
    const coordinationId = `coord-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
    
    const coordination = {
      id: coordinationId,
      operation: operation,
      status: 'coordinating',
      startTime: new Date().toISOString(),
      participants: {
        terminals: [],
        agents: []
      },
      tasks: [],
      results: [],
      observability: {
        monitored: false,
        validated: false,
        claimAccuracy: null
      }
    };
    
    this.activeOperations.set(coordinationId, coordination);
    
    try {
      // Step 1: Identify required participants based on operation
      coordination.participants = this.identifyParticipants(operation);
      
      // Step 2: Notify 0BS Agent for monitoring
      if (this.observabilityAgent) {
        await this.notifyObservabilityAgent(coordination);
        coordination.observability.monitored = true;
      }
      
      // Step 3: Distribute tasks to terminals and agents
      coordination.tasks = await this.distributeTasks(operation, coordination.participants);
      
      // Step 4: Execute coordinated tasks
      const results = await this.executeCoordinatedTasks(coordination.tasks);
      coordination.results = results;
      
      // Step 5: Validate results with 0BS Agent
      if (this.observabilityAgent) {
        const validation = await this.validateWithObservabilityAgent(coordination);
        coordination.observability.validated = true;
        coordination.observability.claimAccuracy = validation.accuracy;
      }
      
      coordination.status = 'completed';
      coordination.endTime = new Date().toISOString();
      coordination.duration = Date.parse(coordination.endTime) - Date.parse(coordination.startTime);
      
      this.status.coordinations++;
      
      this.logCoordinationEvent('concerted_effort_completed', {
        coordinationId,
        operation: operation.type,
        participants: coordination.participants,
        duration: coordination.duration,
        observability: coordination.observability
      });
      
      this.emit('coordination:completed', coordination);
      
      return coordination;
      
    } catch (error) {
      coordination.status = 'failed';
      coordination.error = error.message;
      
      this.logCoordinationEvent('concerted_effort_failed', {
        coordinationId,
        operation: operation.type,
        error: error.message
      });
      
      throw error;
    }
  }

  // Identify required participants for operation
  identifyParticipants(operation) {
    const participants = {
      terminals: [],
      agents: []
    };
    
    switch (operation.type) {
      case 'server-integration-fix':
        // Identify terminals running development servers
        for (const [terminalId, terminal] of this.terminals) {
          if (terminal.capabilities.includes('server-management') || 
              terminal.metadata.port === 3007) {
            participants.terminals.push(terminalId);
          }
        }
        
        // Identify relevant agents
        for (const [agentId, agent] of this.agents) {
          if (agent.type === 'server-management' || 
              agent.type === 'integration-testing') {
            participants.agents.push(agentId);
          }
        }
        break;
        
      case '88-test-compliance':
        // All test-capable terminals and agents
        for (const [terminalId, terminal] of this.terminals) {
          if (terminal.capabilities.includes('testing')) {
            participants.terminals.push(terminalId);
          }
        }
        
        for (const [agentId, agent] of this.agents) {
          if (agent.type === 'integration-testing' || 
              agent.capabilities.includes('test-execution')) {
            participants.agents.push(agentId);
          }
        }
        break;
        
      default:
        // Include all available participants for generic operations
        participants.terminals = Array.from(this.terminals.keys());
        participants.agents = Array.from(this.agents.keys());
    }
    
    return participants;
  }

  // Notify 0BS Agent for monitoring fake claims
  async notifyObservabilityAgent(coordination) {
    if (!this.observabilityAgent) {
      console.warn('⚠️ 0BS Agent not available for monitoring');
      return;
    }
    
    const monitoringTask = {
      type: 'monitor-coordination',
      coordination: coordination,
      focus: 'fake-claims-detection',
      criteria: {
        accuracyThreshold: 95,
        verificationRequired: true,
        realTimeMonitoring: true
      }
    };
    
    try {
      await this.observabilityAgent.instance.execute(monitoringTask);
      console.log(`🔍 0BS Agent monitoring coordination: ${coordination.id}`);
    } catch (error) {
      console.error(`❌ Failed to notify 0BS Agent:`, error);
    }
  }

  // Distribute tasks to participants
  async distributeTasks(operation, participants) {
    const tasks = [];
    
    switch (operation.type) {
      case 'server-integration-fix':
        // Server stability tasks
        for (const agentId of participants.agents) {
          const agent = this.agents.get(agentId);
          if (agent.type === 'server-management') {
            tasks.push({
              id: `task-${tasks.length + 1}`,
              type: 'server-stability',
              assignedTo: agentId,
              assignedType: 'agent',
              task: {
                operation: 'resolve-port-conflict',
                port: 3007
              }
            });
            
            tasks.push({
              id: `task-${tasks.length + 1}`,
              type: 'server-recovery',
              assignedTo: agentId,
              assignedType: 'agent',
              task: {
                operation: 'server-recovery',
                config: { port: 3007, maxAttempts: 3 }
              }
            });
          }
        }
        
        // Integration testing tasks
        for (const agentId of participants.agents) {
          const agent = this.agents.get(agentId);
          if (agent.type === 'integration-testing') {
            tasks.push({
              id: `task-${tasks.length + 1}`,
              type: 'integration-validation',
              assignedTo: agentId,
              assignedType: 'agent',
              task: {
                operation: 'execute-integration-tests',
                config: { baseURL: 'http://localhost:3007' }
              }
            });
          }
        }
        break;
        
      case '88-test-compliance':
        // Comprehensive test execution
        for (const agentId of participants.agents) {
          const agent = this.agents.get(agentId);
          if (agent.type === 'integration-testing') {
            tasks.push({
              id: `task-${tasks.length + 1}`,
              type: 'compliance-testing',
              assignedTo: agentId,
              assignedType: 'agent',
              task: {
                operation: 'execute-integration-tests',
                config: { 
                  baseURL: 'http://localhost:3007',
                  targetCompliance: '88/88'
                }
              }
            });
          }
        }
        break;
    }
    
    return tasks;
  }

  // Execute coordinated tasks
  async executeCoordinatedTasks(tasks) {
    const results = [];
    
    // Execute tasks in parallel where possible
    const taskPromises = tasks.map(async (task) => {
      const startTime = Date.now();
      
      try {
        let result;
        
        if (task.assignedType === 'agent') {
          const agent = this.agents.get(task.assignedTo);
          if (agent && agent.instance) {
            result = await agent.instance.execute(task.task);
          } else {
            throw new Error(`Agent ${task.assignedTo} not available`);
          }
        } else if (task.assignedType === 'terminal') {
          // Terminal-based task execution would go here
          result = { status: 'completed', message: 'Terminal task executed' };
        }
        
        const taskResult = {
          taskId: task.id,
          assignedTo: task.assignedTo,
          type: task.type,
          status: 'completed',
          result: result,
          duration: Date.now() - startTime,
          timestamp: new Date().toISOString()
        };
        
        results.push(taskResult);
        
        // Notify 0BS Agent of task completion for validation
        if (this.observabilityAgent) {
          await this.notifyTaskCompletion(taskResult);
        }
        
        return taskResult;
        
      } catch (error) {
        const taskResult = {
          taskId: task.id,
          assignedTo: task.assignedTo,
          type: task.type,
          status: 'failed',
          error: error.message,
          duration: Date.now() - startTime,
          timestamp: new Date().toISOString()
        };
        
        results.push(taskResult);
        return taskResult;
      }
    });
    
    await Promise.all(taskPromises);
    return results;
  }

  // Validate results with 0BS Agent for fake claim detection
  async validateWithObservabilityAgent(coordination) {
    if (!this.observabilityAgent) {
      return { accuracy: 'unknown', reason: '0BS Agent not available' };
    }
    
    const validationTask = {
      type: 'validate-coordination-results',
      coordination: coordination,
      criteria: {
        checkFakeClaims: true,
        verifyActualExecution: true,
        validateMetrics: true,
        crossReferenceResults: true
      }
    };
    
    try {
      const validation = await this.observabilityAgent.instance.execute(validationTask);
      
      console.log(`🔍 0BS Agent validation: ${validation.accuracy}% accuracy`);
      
      if (validation.accuracy < 95) {
        console.warn(`⚠️ 0BS Agent detected potential fake claims in coordination ${coordination.id}`);
      }
      
      return validation;
      
    } catch (error) {
      console.error(`❌ 0BS Agent validation failed:`, error);
      return { accuracy: 'validation-failed', error: error.message };
    }
  }

  // Notify 0BS Agent of task completion for real-time monitoring
  async notifyTaskCompletion(taskResult) {
    if (!this.observabilityAgent) return;
    
    const notification = {
      type: 'task-completion-notification',
      taskResult: taskResult,
      requiresValidation: true,
      monitoringContext: 'fake-claims-prevention'
    };
    
    try {
      await this.observabilityAgent.instance.execute(notification);
    } catch (error) {
      console.error(`❌ Failed to notify 0BS Agent of task completion:`, error);
    }
  }

  // Log coordination events for audit trail
  logCoordinationEvent(eventType, data) {
    const logEntry = {
      timestamp: new Date().toISOString(),
      systemId: this.systemId,
      eventType: eventType,
      data: data
    };
    
    try {
      const logFile = join(this.coordinationPath, 's2-coordination.log');
      const logLine = JSON.stringify(logEntry) + '\n';
      
      writeFileSync(logFile, logLine, { flag: 'a' });
    } catch (error) {
      console.error(`❌ Failed to log coordination event:`, error);
    }
    
    console.log(`📝 S2 Event: ${eventType}`, data);
  }

  // Get coordination status
  getCoordinationStatus() {
    return {
      ...this.status,
      lastSync: new Date().toISOString(),
      terminals: Array.from(this.terminals.values()).map(t => ({
        id: t.id,
        status: t.status,
        capabilities: t.capabilities
      })),
      agents: Array.from(this.agents.values()).map(a => ({
        id: a.id,
        type: a.type,
        status: a.status,
        capabilities: a.capabilities
      })),
      observabilityAgent: this.observabilityAgent ? {
        id: this.observabilityAgent.id,
        active: true,
        monitoring: 'fake-claims-detection'
      } : { active: false },
      activeOperations: this.activeOperations.size
    };
  }

  // Sync coordination state across terminals
  async syncCoordinationState() {
    const stateFile = join(this.coordinationPath, 's2-state.json');
    const state = this.getCoordinationStatus();
    
    try {
      writeFileSync(stateFile, JSON.stringify(state, null, 2));
      this.status.lastSync = new Date().toISOString();
      
      this.emit('coordination:synced', state);
      
      return state;
    } catch (error) {
      console.error(`❌ Failed to sync coordination state:`, error);
      throw error;
    }
  }

  // Load coordination state from other terminals
  async loadCoordinationState() {
    const stateFile = join(this.coordinationPath, 's2-state.json');
    
    try {
      if (existsSync(stateFile)) {
        const state = JSON.parse(readFileSync(stateFile, 'utf8'));
        
        // Merge state with current system
        console.log(`📥 Loaded S2 coordination state: ${state.activeTerminals} terminals, ${state.activeAgents} agents`);
        
        return state;
      }
    } catch (error) {
      console.error(`❌ Failed to load coordination state:`, error);
    }
    
    return null;
  }
}

// Export singleton instance for global coordination
export const S2 = new S2CoordinationSystem({
  systemId: 'S2-AICAN-FLY',
  coordinationPath: './tmp/s2-coordination-aican-fly'
});