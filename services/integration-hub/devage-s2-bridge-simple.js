#!/usr/bin/env node
/**
 * DevAge-S² Integration Bridge - Simplified Test Version
 * Tests basic integration concepts without complex dependencies
 */

const express = require('express');
const { EventEmitter } = require('events');
const http = require('http');

class DevAgeS2Bridge extends EventEmitter {
  constructor() {
    super();
    this.app = express();
    this.port = process.env.INTEGRATION_PORT || 9010;
    
    // DevAge Agent Registry (simplified)
    this.agents = new Map();
    this.terminalAgentMapping = {
      1: ['intake_planning', 'creative_ideation'],     // Leftmost terminal
      2: ['research_market', 'security_compliance'],   // SRE & Security
      3: ['development', 'refactoring_review'],        // Development
      4: ['quality_assurance', 'sre_deployment'],      // QA & Coordination
      5: ['feedback_loop', 'deployment_monitor']       // Rightmost terminal
    };
    
    this.taskQueue = [];
    this.activeAssignments = new Map();
    
    this.setupRoutes();
  }
  
  setupRoutes() {
    this.app.use(express.json());
    
    // DevAge Agent Registration
    this.app.post('/api/agents/register', (req, res) => {
      const { agent_id, agent_type, model, capabilities } = req.body;
      
      const agent = {
        id: agent_id,
        type: agent_type,
        model: model || 'gpt-4',
        capabilities: capabilities || [],
        status: 'active',
        registered_at: new Date().toISOString(),
        tasks_completed: 0,
        avg_response_time: 0
      };
      
      this.agents.set(agent_id, agent);
      
      console.log(`🤖 Registered DevAge Agent: ${agent_type} (${agent_id})`);
      
      res.json({
        success: true,
        agent_id,
        assigned_terminal: this.getTerminalForAgent(agent_type),
        message: `Agent ${agent_type} registered successfully`
      });
    });
    
    // Task Routing Endpoint
    this.app.post('/api/tasks/route', async (req, res) => {
      const { task_id, task_type, priority, data } = req.body;
      
      try {
        const routing = await this.routeTaskToAgent(task_id, task_type, priority, data);
        res.json({
          success: true,
          routing,
          message: 'Task routed successfully'
        });
      } catch (error) {
        res.status(500).json({
          success: false,
          error: error.message
        });
      }
    });
    
    // S² Coordination Status
    this.app.get('/api/coordination/status', (req, res) => {
      res.json({
        bridge_status: 'active',
        registered_agents: this.agents.size,
        active_assignments: this.activeAssignments.size,
        pending_tasks: this.taskQueue.length,
        terminal_mapping: this.terminalAgentMapping,
        agents: Array.from(this.agents.values()),
        uptime: process.uptime()
      });
    });
    
    // DevAge Agents List (for dashboard integration)
    this.app.get('/api/devage-agents', (req, res) => {
      const agents = Array.from(this.agents.values()).map(agent => ({
        id: agent.id,
        name: agent.type,
        model: agent.model,
        status: agent.status,
        assigned_terminal: this.getTerminalForAgent(agent.type),
        active_tasks: this.getActiveTasksForAgent(agent.id),
        avg_latency: agent.avg_response_time,
        success_rate: this.calculateSuccessRate(agent.id)
      }));
      
      res.json({ agents });
    });
    
    // Health check
    this.app.get('/health', (req, res) => {
      res.json({
        status: 'healthy',
        service: 'devage-s2-bridge',
        agents: this.agents.size,
        uptime: process.uptime(),
        memory: process.memoryUsage()
      });
    });
  }
  
  getTerminalForAgent(agentType) {
    for (const [terminal, agentTypes] of Object.entries(this.terminalAgentMapping)) {
      if (agentTypes.includes(agentType)) {
        return parseInt(terminal);
      }
    }
    return 1; // Default to terminal 1
  }
  
  async routeTaskToAgent(taskId, taskType, priority, data) {
    // Determine best agent for task
    const suitableAgents = Array.from(this.agents.values()).filter(agent => 
      this.isAgentSuitableForTask(agent, taskType)
    );
    
    if (suitableAgents.length === 0) {
      throw new Error(`No suitable agents found for task type: ${taskType}`);
    }
    
    // Select agent based on availability and performance
    const selectedAgent = this.selectBestAgent(suitableAgents);
    const assignedTerminal = this.getTerminalForAgent(selectedAgent.type);
    
    const assignment = {
      task_id: taskId,
      agent_id: selectedAgent.id,
      agent_type: selectedAgent.type,
      terminal_id: assignedTerminal,
      assigned_at: new Date().toISOString(),
      status: 'assigned'
    };
    
    this.activeAssignments.set(taskId, assignment);
    
    console.log(`📋 Task ${taskId} routed to ${selectedAgent.type} on Terminal ${assignedTerminal}`);
    
    return assignment;
  }
  
  isAgentSuitableForTask(agent, taskType) {
    const suitabilityMap = {
      'research': ['research_market', 'creative_ideation'],
      'development': ['development', 'refactoring_review'],
      'testing': ['quality_assurance'],
      'deployment': ['sre_deployment', 'deployment_monitor'],
      'security': ['security_compliance'],
      'planning': ['intake_planning'],
      'feedback': ['feedback_loop']
    };
    
    const suitableTypes = suitabilityMap[taskType] || [];
    return suitableTypes.includes(agent.type);
  }
  
  selectBestAgent(agents) {
    // Simple selection: pick agent with least active tasks
    return agents.reduce((best, current) => {
      const currentTasks = this.getActiveTasksForAgent(current.id);
      const bestTasks = this.getActiveTasksForAgent(best.id);
      return currentTasks < bestTasks ? current : best;
    });
  }
  
  getActiveTasksForAgent(agentId) {
    return Array.from(this.activeAssignments.values()).filter(
      assignment => assignment.agent_id === agentId && assignment.status === 'assigned'
    ).length;
  }
  
  calculateSuccessRate(agentId) {
    // Simplified calculation - in real implementation would track actual success/failure
    return Math.floor(Math.random() * 20) + 80; // 80-100%
  }
  
  start() {
    this.app.listen(this.port, () => {
      console.log(`🌉 DevAge-S² Integration Bridge started on port ${this.port}`);
      console.log(`🤖 Agent-Terminal Mapping:`);
      for (const [terminal, agents] of Object.entries(this.terminalAgentMapping)) {
        console.log(`   Terminal ${terminal}: ${agents.join(', ')}`);
      }
      console.log(`📡 API Endpoints:`);
      console.log(`   POST /api/agents/register - Register DevAge agents`);
      console.log(`   POST /api/tasks/route - Route tasks to agents`);
      console.log(`   GET  /api/coordination/status - Bridge status`);
      console.log(`   GET  /api/devage-agents - Agents list for dashboard`);
      console.log(`   GET  /health - Health check`);
    });
  }
}

// Start the bridge
const bridge = new DevAgeS2Bridge();
bridge.start();