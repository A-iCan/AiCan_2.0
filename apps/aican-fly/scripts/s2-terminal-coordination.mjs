#!/usr/bin/env node
/**
 * S2 Terminal Coordination System for Fly Webapp Deployment
 * Manages terminal handoffs and prevents deployment conflicts
 */

import { spawn } from 'child_process';
import { writeFileSync, readFileSync, existsSync, mkdirSync } from 'fs';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

class S2TerminalCoordinator {
  constructor() {
    this.coordinationDir = join(__dirname, '../.s2-coordination');
    this.lockFile = join(this.coordinationDir, 'terminal-locks.json');
    this.taskQueueFile = join(this.coordinationDir, 'task-queue.json');
    this.statusFile = join(this.coordinationDir, 'coordination-status.json');
    
    this.terminals = {
      1: { status: 'active', currentTask: null, assignedTasks: [] },
      2: { status: 'available', currentTask: null, assignedTasks: [] },
      3: { status: 'available', currentTask: null, assignedTasks: [] },
      4: { status: 'available', currentTask: null, assignedTasks: [] }
    };

    this.flyProjects = {
      'aican-fly': {
        locked: false,
        lockedBy: null,
        currentOperation: null,
        conflictPrevention: true
      }
    };

    this.taskQueue = [];
    this.init();
  }

  init() {
    // Create coordination directory
    if (!existsSync(this.coordinationDir)) {
      mkdirSync(this.coordinationDir, { recursive: true });
    }

    // Load existing state
    this.loadState();
    
    console.log('🤝 S2 Terminal Coordination System initialized');
    console.log(`📁 Coordination directory: ${this.coordinationDir}`);
    
    // Start coordination monitoring
    this.startMonitoring();
  }

  loadState() {
    try {
      if (existsSync(this.statusFile)) {
        const status = JSON.parse(readFileSync(this.statusFile, 'utf8'));
        this.terminals = { ...this.terminals, ...status.terminals };
        this.flyProjects = { ...this.flyProjects, ...status.flyProjects };
      }
      
      if (existsSync(this.taskQueueFile)) {
        this.taskQueue = JSON.parse(readFileSync(this.taskQueueFile, 'utf8'));
      }
    } catch (error) {
      console.warn('⚠️ Could not load existing state, starting fresh:', error.message);
    }
  }

  saveState() {
    try {
      const status = {
        terminals: this.terminals,
        flyProjects: this.flyProjects,
        timestamp: new Date().toISOString()
      };
      
      writeFileSync(this.statusFile, JSON.stringify(status, null, 2));
      writeFileSync(this.taskQueueFile, JSON.stringify(this.taskQueue, null, 2));
    } catch (error) {
      console.error('❌ Error saving state:', error.message);
    }
  }

  // Terminal handoff management
  handoffTask(fromTerminal, toTerminal, task) {
    console.log(`🔄 Handoff Request: Terminal ${fromTerminal} → Terminal ${toTerminal}`);
    console.log(`📝 Task: ${task.description}`);

    // Validate terminals
    if (!this.terminals[fromTerminal] || !this.terminals[toTerminal]) {
      console.error('❌ Invalid terminal numbers');
      return false;
    }

    // Check if target terminal is available
    if (this.terminals[toTerminal].status === 'busy') {
      console.log(`⏳ Terminal ${toTerminal} is busy, queuing task...`);
      this.taskQueue.push({
        ...task,
        fromTerminal,
        toTerminal,
        queuedAt: Date.now()
      });
      this.saveState();
      return false;
    }

    // Check for Fly project conflicts
    if (task.project === 'aican-fly' && this.flyProjects['aican-fly'].locked) {
      const lockedBy = this.flyProjects['aican-fly'].lockedBy;
      if (lockedBy !== fromTerminal) {
        console.error(`❌ Fly project locked by Terminal ${lockedBy}, cannot handoff`);
        return false;
      }
    }

    // Perform handoff
    this.terminals[fromTerminal].status = 'available';
    this.terminals[fromTerminal].currentTask = null;
    
    this.terminals[toTerminal].status = 'busy';
    this.terminals[toTerminal].currentTask = task;
    this.terminals[toTerminal].assignedTasks.push({
      ...task,
      handedOffAt: Date.now(),
      fromTerminal
    });

    // Update project locks
    if (task.project === 'aican-fly') {
      this.flyProjects['aican-fly'].locked = true;
      this.flyProjects['aican-fly'].lockedBy = toTerminal;
      this.flyProjects['aican-fly'].currentOperation = task.operation;
    }

    console.log(`✅ Task successfully handed off to Terminal ${toTerminal}`);
    this.saveState();
    return true;
  }

  // Register current task for handoff scenario
  registerCurrentHandoff() {
    const flyWebappTask = {
      id: `handoff-${Date.now()}`,
      description: 'Fly webapp serverless function fix',
      project: 'aican-fly',
      operation: 'serverless-fix',
      priority: 'high',
      fromTerminal: 1,
      toTerminal: 2,
      details: {
        issue: 'Serverless function deployment issues',
        components: ['serverless functions', 'API routes', 'deployment'],
        expectedDuration: '30-45 minutes'
      }
    };

    console.log('📋 Registering current handoff scenario...');
    return this.handoffTask(1, 2, flyWebappTask);
  }

  // Conflict prevention for Fly projects
  lockFlyProject(terminal, operation) {
    if (this.flyProjects['aican-fly'].locked) {
      const lockedBy = this.flyProjects['aican-fly'].lockedBy;
      if (lockedBy !== terminal) {
        console.error(`❌ Fly project already locked by Terminal ${lockedBy}`);
        return false;
      }
    }

    this.flyProjects['aican-fly'].locked = true;
    this.flyProjects['aican-fly'].lockedBy = terminal;
    this.flyProjects['aican-fly'].currentOperation = operation;
    
    console.log(`🔒 Fly project locked by Terminal ${terminal} for ${operation}`);
    this.saveState();
    return true;
  }

  unlockFlyProject(terminal) {
    if (this.flyProjects['aican-fly'].lockedBy !== terminal) {
      console.error(`❌ Cannot unlock: Terminal ${terminal} does not own the lock`);
      return false;
    }

    this.flyProjects['aican-fly'].locked = false;
    this.flyProjects['aican-fly'].lockedBy = null;
    this.flyProjects['aican-fly'].currentOperation = null;
    
    console.log(`🔓 Fly project unlocked by Terminal ${terminal}`);
    this.saveState();
    return true;
  }

  // Task queue processing
  processQueue() {
    if (this.taskQueue.length === 0) return;

    console.log(`📦 Processing task queue (${this.taskQueue.length} tasks)...`);
    
    const processableTask = this.taskQueue.find(task => 
      this.terminals[task.toTerminal].status === 'available'
    );

    if (processableTask) {
      const index = this.taskQueue.indexOf(processableTask);
      this.taskQueue.splice(index, 1);
      
      console.log('⚡ Processing queued task:', processableTask.description);
      this.handoffTask(processableTask.fromTerminal, processableTask.toTerminal, processableTask);
    }
  }

  // Status reporting
  getStatus() {
    return {
      terminals: this.terminals,
      flyProjects: this.flyProjects,
      taskQueue: this.taskQueue.length,
      coordination: {
        active: true,
        conflicts: this.checkConflicts(),
        recommendations: this.getRecommendations()
      }
    };
  }

  checkConflicts() {
    const conflicts = [];
    
    // Check for multiple terminals trying to access Fly project
    const flyWorkingTerminals = Object.entries(this.terminals)
      .filter(([_, terminal]) => 
        terminal.currentTask?.project === 'aican-fly'
      ).map(([id, _]) => id);

    if (flyWorkingTerminals.length > 1) {
      conflicts.push({
        type: 'project-conflict',
        message: `Multiple terminals (${flyWorkingTerminals.join(', ')}) working on aican-fly`,
        severity: 'high'
      });
    }

    return conflicts;
  }

  getRecommendations() {
    const recommendations = [];

    // Check queue backlog
    if (this.taskQueue.length > 3) {
      recommendations.push({
        type: 'queue-management',
        message: 'Task queue backlog detected, consider adding more terminals',
        action: 'scale-terminals'
      });
    }

    // Check idle terminals
    const idleTerminals = Object.entries(this.terminals)
      .filter(([_, terminal]) => terminal.status === 'available')
      .map(([id, _]) => id);

    if (idleTerminals.length > 2) {
      recommendations.push({
        type: 'resource-optimization',
        message: `${idleTerminals.length} idle terminals available for task assignment`,
        terminals: idleTerminals
      });
    }

    return recommendations;
  }

  // Monitoring and reporting
  startMonitoring() {
    console.log('📊 Starting S2 coordination monitoring...');
    
    setInterval(() => {
      this.processQueue();
      this.reportStatus();
    }, 10000); // Every 10 seconds

    // Initial status report
    this.reportStatus();
  }

  reportStatus() {
    const status = this.getStatus();
    const timestamp = new Date().toLocaleTimeString();
    
    console.log(`\n📊 S2 Coordination Status [${timestamp}]:`);
    console.log('=' .repeat(50));
    
    // Terminal status
    Object.entries(this.terminals).forEach(([id, terminal]) => {
      const statusIcon = terminal.status === 'busy' ? '🔴' : '🟢';
      const taskInfo = terminal.currentTask ? ` - ${terminal.currentTask.description}` : '';
      console.log(`Terminal ${id}: ${statusIcon} ${terminal.status}${taskInfo}`);
    });

    // Project locks
    console.log('\n🔒 Project Locks:');
    Object.entries(this.flyProjects).forEach(([project, info]) => {
      const lockStatus = info.locked ? `🔒 Locked by Terminal ${info.lockedBy}` : '🔓 Available';
      const operation = info.currentOperation ? ` (${info.currentOperation})` : '';
      console.log(`${project}: ${lockStatus}${operation}`);
    });

    // Task queue
    if (this.taskQueue.length > 0) {
      console.log(`\n📦 Task Queue: ${this.taskQueue.length} pending tasks`);
    }

    // Conflicts and recommendations
    if (status.coordination.conflicts.length > 0) {
      console.log('\n⚠️ Conflicts Detected:');
      status.coordination.conflicts.forEach(conflict => {
        console.log(`  - ${conflict.message}`);
      });
    }

    if (status.coordination.recommendations.length > 0) {
      console.log('\n💡 Recommendations:');
      status.coordination.recommendations.forEach(rec => {
        console.log(`  - ${rec.message}`);
      });
    }
    
    console.log('=' .repeat(50));
  }

  // CLI interface methods
  setupTerminal4Troubleshooting() {
    console.log('🔧 Setting up Terminal 4 for S2 coordination troubleshooting...');
    
    this.terminals[4].status = 'busy';
    this.terminals[4].currentTask = {
      id: 's2-troubleshooting',
      description: 'S2 coordination troubleshooting and monitoring',
      project: 'coordination',
      operation: 'troubleshoot',
      assignedAt: Date.now()
    };

    console.log('✅ Terminal 4 assigned for S2 troubleshooting');
    this.saveState();
  }

  // Main execution
  async run() {
    console.log('🚀 Starting S2 Terminal Coordination for Fly Webapp Deployment');
    console.log('==============================================================');
    
    // Register current handoff scenario
    const handoffSuccessful = this.registerCurrentHandoff();
    
    if (handoffSuccessful) {
      console.log('✅ Terminal handoff registered successfully');
    } else {
      console.log('⚠️ Terminal handoff queued or encountered issues');
    }

    // Setup Terminal 4 for troubleshooting
    this.setupTerminal4Troubleshooting();
    
    // Start coordination protocols
    console.log('\n🤝 S2 coordination protocols active');
    console.log('📡 Terminal handoff management: ✅');
    console.log('🔒 Conflict prevention: ✅');
    console.log('📊 Task coordination: ✅');
    console.log('🔧 Troubleshooting support: ✅');
    
    console.log('\n💡 System ready for coordinated deployment management');
    console.log('Press Ctrl+C to gracefully shutdown coordination system');
    
    // Keep process alive
    process.on('SIGINT', () => {
      console.log('\n🛑 Shutting down S2 Terminal Coordination...');
      this.saveState();
      console.log('✅ Coordination state saved');
      process.exit(0);
    });
  }
}

// Run coordination system
const coordinator = new S2TerminalCoordinator();
coordinator.run().catch(console.error);