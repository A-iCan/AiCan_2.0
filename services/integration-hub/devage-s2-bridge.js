#!/usr/bin/env node
/**
 * DevAge-S² Integration Bridge
 * Connects DevAge multi-agent architecture with S² terminal coordination
 */

const express = require('express');
const { EventEmitter } = require('events');
const { io } = require('socket.io-client');
const { createClient } = require('redis');

class DevAgeS2Bridge extends EventEmitter {
  constructor() {
    super();
    this.app = express();
    this.port = process.env.INTEGRATION_PORT || 9010;
    
    // S² System connections
    this.s2Socket = io('http://localhost:8080');
    this.redisClient = null;
    
    // DevAge Agent Registry
    this.agents = new Map();
    this.terminalAgentMapping = {
      1: ['intake_planning', 'creative_ideation'],     // Leftmost terminal
      2: ['research_market', 'security_compliance'],   // SRE & Security
      3: ['development', 'refactoring_review'],        // Development
      4: ['quality_assurance', 'sre_deployment'],      // QA & Coordination
      5: ['feedback_loop', 'deployment_monitor']       // Rightmost terminal
    };
    
    // Active workflows tracking
    this.activeWorkflows = new Map();
    this.taskQueue = [];
    
    this.setupMiddleware();
    this.setupRoutes();
    this.setupS2Integration();
  }
  
  setupMiddleware() {
    this.app.use(express.json());
    this.app.use((req, res, next) => {
      res.header('Access-Control-Allow-Origin', '*');
      res.header('Access-Control-Allow-Headers', 'Content-Type, Authorization');
      res.header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE');
      next();
    });
  }
  
  setupRoutes() {
    // DevAge Agent Management
    this.app.post('/devage/agent/register', this.registerAgent.bind(this));
    this.app.get('/devage/agents/status', this.getAgentsStatus.bind(this));
    this.app.post('/devage/task/submit', this.submitTask.bind(this));
    this.app.get('/devage/workflows/active', this.getActiveWorkflows.bind(this));
    
    // S² Integration endpoints
    this.app.get('/s2/terminals/mapping', this.getTerminalMapping.bind(this));
    this.app.post('/s2/terminal/assign', this.assignTaskToTerminal.bind(this));
    this.app.get('/s2/coordination/status', this.getCoordinationStatus.bind(this));
    
    // Unified Dashboard API
    this.app.get('/api/devage-agents', this.getDevAgeAgentsAPI.bind(this));
    this.app.get('/api/integrated-metrics', this.getIntegratedMetrics.bind(this));
  }
  
  setupS2Integration() {
    // Connect to S² coordination events
    this.s2Socket.on('connect', () => {
      console.log('🔗 Connected to S² Coordination Hub');
    });
    
    this.s2Socket.on('terminal_task_completed', (data) => {
      this.handleTerminalTaskCompletion(data);
    });
    
    this.s2Socket.on('terminal_health_update', (data) => {
      this.handleTerminalHealthUpdate(data);
    });
    
    // Setup Redis for task queuing
    this.setupRedis();
  }
  
  async setupRedis() {
    try {
      this.redisClient = createClient({
        url: process.env.S2_REDIS_URL || 'redis://127.0.0.1:6379'
      });
      await this.redisClient.connect();
      console.log('📡 Connected to Redis for task queuing');
    } catch (error) {
      console.error('❌ Redis connection failed:', error.message);
    }
  }
  
  // DevAge Agent Registration
  async registerAgent(req, res) {
    const { name, type, model, capabilities, terminal_preference } = req.body;
    
    const agent = {
      id: `agent_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      name,
      type,
      model,
      capabilities: capabilities || [],
      terminal_preference,
      registered_at: new Date().toISOString(),
      status: 'active',
      active_tasks: 0,
      completed_tasks: 0,
      avg_latency: 0,
      success_rate: 100,
      last_heartbeat: Date.now()
    };
    
    this.agents.set(agent.id, agent);
    
    // Auto-assign to optimal terminal
    const assignedTerminal = await this.assignAgentToTerminal(agent);
    agent.assigned_terminal = assignedTerminal;
    
    console.log(`🤖 Registered DevAge agent: ${name} (${type}) → Terminal ${assignedTerminal}`);
    
    res.json({
      success: true,
      agent_id: agent.id,
      assigned_terminal: assignedTerminal,
      message: `Agent ${name} registered and assigned to Terminal ${assignedTerminal}`
    });
  }
  
  // Task Submission with Intelligent Routing
  async submitTask(req, res) {
    const { description, type, priority, requirements, context } = req.body;
    
    const task = {
      id: `task_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      description,
      type: type || 'general',
      priority: priority || 'medium',
      requirements: requirements || {},
      context: context || {},
      submitted_at: new Date().toISOString(),
      status: 'queued',
      routing_attempts: 0
    };
    
    // Intelligent agent selection using DevAge logic
    const selectedAgent = await this.selectOptimalAgent(task);
    if (!selectedAgent) {
      return res.status(400).json({
        success: false,
        error: 'No suitable agent available for this task type'
      });
    }
    
    // S² terminal coordination
    const terminalAssignment = await this.coordinateWithS2(task, selectedAgent);
    
    task.assigned_agent = selectedAgent.id;
    task.assigned_terminal = terminalAssignment.terminal_id;
    task.routing_decision = {
      agent: selectedAgent.name,
      terminal: terminalAssignment.terminal_id,
      reasoning: terminalAssignment.reasoning
    };
    
    // Add to workflow if part of larger process
    const workflow = await this.detectOrCreateWorkflow(task);
    if (workflow) {
      task.workflow_id = workflow.id;
      task.workflow_step = workflow.current_step;
    }
    
    // Queue task for execution
    this.taskQueue.push(task);
    this.processTaskQueue();
    
    res.json({
      success: true,
      task_id: task.id,
      assigned_agent: selectedAgent.name,
      assigned_terminal: terminalAssignment.terminal_id,
      estimated_completion: this.estimateCompletionTime(task, selectedAgent),
      workflow_id: workflow?.id
    });
  }
  
  // Intelligent Agent Selection (DevAge routing logic)
  async selectOptimalAgent(task) {
    const availableAgents = Array.from(this.agents.values()).filter(agent => 
      agent.status === 'active' && agent.active_tasks < 3
    );
    
    if (availableAgents.length === 0) return null;
    
    // Match task type to agent capabilities
    const taskTypeMapping = {
      'research': ['research_market', 'competitive_analysis'],
      'planning': ['intake_planning', 'strategic_planning'],
      'development': ['development', 'code_generation'],
      'review': ['refactoring_review', 'code_review'],
      'testing': ['quality_assurance', 'testing'],
      'deployment': ['sre_deployment', 'infrastructure'],
      'security': ['security_compliance', 'vulnerability_scan'],
      'ideation': ['creative_ideation', 'ux_design'],
      'feedback': ['feedback_loop', 'analytics']
    };
    
    const preferredTypes = taskTypeMapping[task.type] || [task.type];
    
    // Score agents based on suitability
    const scoredAgents = availableAgents.map(agent => {
      let score = 0;
      
      // Type match
      if (preferredTypes.includes(agent.type)) score += 50;
      
      // Performance metrics
      score += agent.success_rate * 0.3;
      score -= (agent.avg_latency / 1000) * 5; // Penalize high latency
      score -= agent.active_tasks * 10; // Prefer less busy agents
      
      // Model optimization for task
      if (this.isOptimalModel(task, agent.model)) score += 20;
      
      return { agent, score };
    });
    
    // Return highest scoring agent
    scoredAgents.sort((a, b) => b.score - a.score);
    return scoredAgents[0]?.agent || null;
  }
  
  // S² Terminal Coordination
  async coordinateWithS2(task, agent) {
    const preferredTerminals = this.terminalAgentMapping[agent.terminal_preference] || 
      Object.keys(this.terminalAgentMapping).filter(terminalId => 
        this.terminalAgentMapping[terminalId].includes(agent.type)
      );
    
    // Check terminal availability via S² system
    const terminalHealth = await this.getS2TerminalHealth();
    
    const availableTerminals = preferredTerminals.filter(terminalId => 
      terminalHealth[terminalId]?.status === 'operational'
    );
    
    if (availableTerminals.length === 0) {
      throw new Error('No operational terminals available for task execution');
    }
    
    // Select terminal with lowest load
    const terminalLoads = await this.getS2TerminalLoads();
    const optimalTerminal = availableTerminals.reduce((best, current) => 
      (terminalLoads[current] < terminalLoads[best]) ? current : best
    );
    
    return {
      terminal_id: parseInt(optimalTerminal),
      reasoning: `Selected Terminal ${optimalTerminal} based on agent type ${agent.type} and current load ${terminalLoads[optimalTerminal]}%`,
      estimated_capacity: 100 - terminalLoads[optimalTerminal]
    };
  }
  
  // Model Optimization Logic
  isOptimalModel(task, model) {
    const modelOptimization = {
      'research': ['gemini-2.5-pro', 'deepseek'],
      'planning': ['gpt-5', 'claude-opus-4.1'],
      'development': ['gpt-5', 'codex'],
      'review': ['claude-opus-4.1', 'claude-code-cli'],
      'security': ['gpt-5', 'claude-opus-4.1'],
      'creative': ['claude-opus-4.1', 'gpt-5']
    };
    
    const optimalModels = modelOptimization[task.type] || [];
    return optimalModels.includes(model.toLowerCase());
  }
  
  // API Endpoints
  async getDevAgeAgentsAPI(req, res) {
    const agents = Array.from(this.agents.values()).map(agent => ({
      id: agent.id,
      name: agent.name,
      model: agent.model,
      status: agent.status,
      assigned_terminal: agent.assigned_terminal,
      active_tasks: agent.active_tasks,
      success_rate: agent.success_rate,
      avg_latency: agent.avg_latency,
      capabilities: agent.capabilities
    }));
    
    const activeWorkflows = Array.from(this.activeWorkflows.values()).map(workflow => ({
      id: workflow.id,
      name: workflow.name,
      steps: workflow.steps.map(step => ({
        name: step.name,
        status: step.status,
        terminal: step.assigned_terminal
      })),
      completed_steps: workflow.steps.filter(s => s.status === 'completed').length,
      total_steps: workflow.steps.length,
      eta: workflow.estimated_completion
    }));
    
    res.json({
      agents,
      active_workflows: activeWorkflows,
      total_agents: agents.length,
      active_agents: agents.filter(a => a.status === 'active').length,
      total_active_tasks: agents.reduce((sum, a) => sum + a.active_tasks, 0)
    });
  }
  
  async getIntegratedMetrics(req, res) {
    // Combine S² terminal metrics with DevAge agent metrics
    const s2Metrics = await this.getS2Metrics();
    const devageMetrics = this.getDevAgeMetrics();
    
    const integrated = {
      timestamp: new Date().toISOString(),
      system_health: s2Metrics.system_health && devageMetrics.agents_operational ? 'OPERATIONAL' : 'DEGRADED',
      
      // Terminal metrics from S²
      terminals: s2Metrics.terminals,
      terminal_utilization: s2Metrics.terminal_utilization,
      
      // Agent metrics from DevAge
      agents: devageMetrics.agents,
      agent_utilization: devageMetrics.agent_utilization,
      
      // Combined performance
      total_active_tasks: s2Metrics.active_tasks + devageMetrics.active_tasks,
      avg_task_completion_time: (s2Metrics.avg_completion + devageMetrics.avg_completion) / 2,
      success_rate: Math.min(s2Metrics.success_rate, devageMetrics.success_rate),
      
      // Integration health
      integration_latency: await this.measureIntegrationLatency(),
      cross_system_tasks: this.getCrossSystemTaskCount(),
      escalations: this.getEscalationCount()
    };
    
    res.json(integrated);
  }
  
  // Helper methods
  async getS2TerminalHealth() {
    try {
      const response = await fetch('http://localhost:9004/api/s2-coordination');
      const data = await response.json();
      
      const health = {};
      data.terminal_assignments?.forEach(terminal => {
        health[terminal.id] = {
          status: terminal.status === 'active' ? 'operational' : 'degraded'
        };
      });
      
      return health;
    } catch (error) {
      console.error('Failed to get S² terminal health:', error);
      return {};
    }
  }
  
  async getS2TerminalLoads() {
    // Simulate terminal load (in production, get from S² monitoring)
    return {
      1: Math.floor(Math.random() * 40) + 10, // 10-50%
      2: Math.floor(Math.random() * 30) + 20, // 20-50%
      3: Math.floor(Math.random() * 60) + 15, // 15-75%
      4: Math.floor(Math.random() * 25) + 30, // 30-55%
      5: Math.floor(Math.random() * 35) + 25  // 25-60%
    };
  }
  
  getDevAgeMetrics() {
    const agents = Array.from(this.agents.values());
    const activeAgents = agents.filter(a => a.status === 'active');
    
    return {
      agents: agents.length,
      agents_operational: activeAgents.length > 0,
      agent_utilization: agents.length > 0 ? 
        (agents.reduce((sum, a) => sum + a.active_tasks, 0) / (agents.length * 3)) * 100 : 0,
      active_tasks: agents.reduce((sum, a) => sum + a.active_tasks, 0),
      avg_completion: agents.length > 0 ? 
        agents.reduce((sum, a) => sum + a.avg_latency, 0) / agents.length : 0,
      success_rate: agents.length > 0 ? 
        agents.reduce((sum, a) => sum + a.success_rate, 0) / agents.length : 100
    };
  }
  
  async measureIntegrationLatency() {
    const start = Date.now();
    try {
      await fetch('http://localhost:8080/health');
      return Date.now() - start;
    } catch {
      return -1;
    }
  }
  
  getCrossSystemTaskCount() {
    return this.taskQueue.filter(task => task.assigned_terminal && task.assigned_agent).length;
  }
  
  getEscalationCount() {
    return this.taskQueue.filter(task => task.escalated).length;
  }
  
  // Process task queue
  async processTaskQueue() {
    if (this.taskQueue.length === 0) return;
    
    const queuedTasks = this.taskQueue.filter(task => task.status === 'queued');
    
    for (const task of queuedTasks.slice(0, 5)) { // Process up to 5 tasks concurrently
      task.status = 'processing';
      task.started_at = new Date().toISOString();
      
      // Notify S² system of task start
      this.s2Socket.emit('devage_task_started', {
        task_id: task.id,
        terminal_id: task.assigned_terminal,
        agent_type: task.routing_decision.agent
      });
      
      // Simulate task processing (in production, call actual agents)
      setTimeout(() => {
        this.completeTask(task);
      }, Math.random() * 10000 + 2000); // 2-12 seconds
    }
  }
  
  completeTask(task) {
    task.status = 'completed';
    task.completed_at = new Date().toISOString();
    task.execution_time = new Date(task.completed_at) - new Date(task.started_at);
    
    // Update agent metrics
    const agent = this.agents.get(task.assigned_agent);
    if (agent) {
      agent.active_tasks = Math.max(0, agent.active_tasks - 1);
      agent.completed_tasks += 1;
      agent.avg_latency = (agent.avg_latency + task.execution_time) / 2;
      agent.last_heartbeat = Date.now();
    }
    
    // Notify S² system of completion
    this.s2Socket.emit('devage_task_completed', {
      task_id: task.id,
      terminal_id: task.assigned_terminal,
      execution_time: task.execution_time,
      success: true
    });
    
    console.log(`✅ Task ${task.id} completed in ${task.execution_time}ms`);
    
    // Continue processing queue
    this.processTaskQueue();
  }
  
  async start() {
    this.app.listen(this.port, () => {
      console.log(`🌉 DevAge-S² Integration Bridge running on port ${this.port}`);
      console.log(`🔗 Connecting to S² Coordination Hub at localhost:8080`);
      console.log(`📊 Dashboard integration available at localhost:9004`);
      
      // Register some sample agents for demonstration
      setTimeout(() => {
        this.registerSampleAgents();
      }, 1000);
    });
  }
  
  registerSampleAgents() {
    const sampleAgents = [
      {
        name: 'Research Agent Alpha',
        type: 'research_market',
        model: 'gemini-2.5-pro',
        capabilities: ['market_analysis', 'competitor_research', 'trend_analysis'],
        terminal_preference: 2
      },
      {
        name: 'Development Agent Beta',
        type: 'development',
        model: 'gpt-5',
        capabilities: ['code_generation', 'architecture_design', 'api_development'],
        terminal_preference: 3
      },
      {
        name: 'Review Agent Gamma',
        type: 'refactoring_review',
        model: 'claude-opus-4.1',
        capabilities: ['code_review', 'refactoring', 'security_analysis'],
        terminal_preference: 3
      }
    ];
    
    sampleAgents.forEach(agent => {
      this.registerAgent({ body: agent }, { 
        json: (response) => console.log(`🤖 Auto-registered: ${agent.name}`)
      });
    });
  }
}

// Start the bridge if run directly
if (require.main === module) {
  const bridge = new DevAgeS2Bridge();
  bridge.start().catch(console.error);
}

module.exports = DevAgeS2Bridge;