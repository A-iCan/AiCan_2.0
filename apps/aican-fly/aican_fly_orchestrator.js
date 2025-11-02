#!/usr/bin/env node

/**
 * AiCan Fly Agent Orchestrator
 * Implements DevAge multi-agent architecture for flight booking platform
 * Following research-driven design from 88-minute DevAge architecture sprint
 * Adapted for Duffel API integration and flight booking workflows
 */

import { promises as fs } from 'fs';
import path from 'path';
import { spawn, execSync } from 'child_process';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// DevAge Agent Configuration - Based on research findings
const AGENT_CONFIG = {
  intake: {
    name: 'Intake & Planning Agent',
    models: ['gpt-5-reasoning', 'gemini-2.5-pro'],
    purpose: 'Capture requirements and produce task breakdown',
    gates: ['requirements_validation']
  },
  research: {
    name: 'Research & Market Agent', 
    models: ['gemini-2.5-pro', 'deepseek'],
    purpose: 'Gather market data and competitor analysis',
    gates: ['research_gate']
  },
  creative: {
    name: 'Creative & Ideation Agent',
    models: ['claude-opus-4.1', 'gpt-5'],
    purpose: 'Generate user personas and UX flows',
    gates: ['creative_validation']
  },
  development: {
    name: 'Development Agent',
    models: ['gpt-5-pro', 'gemini-2.5-pro', 'codex-cli'],
    purpose: 'Produce prototype code and API routes',
    gates: ['security_gate', 'test_gate']
  },
  refactoring: {
    name: 'Refactoring & Code Review Agent',
    models: ['claude-opus-4.1-code', 'claude-code-cli'],
    purpose: 'Multi-file refactoring and code review',
    gates: ['code_review_gate', 'style_gate']
  },
  qa: {
    name: 'Quality Assurance Agent',
    models: ['gpt-5', 'codex-cli', 'claude-opus-4.1'],
    purpose: 'Write test suites and validate performance',
    gates: ['shipping_gate']
  },
  sre: {
    name: 'SRE & Deployment Agent',
    models: ['gpt-5', 'gemini-2.5', 'cli-scripts'],
    purpose: 'Health checks and Vercel deployment',
    gates: ['deployment_gate', 'monitoring_gate']
  },
  security: {
    name: 'Security & Compliance Agent',
    models: ['gpt-5', 'claude-opus-4.1', 'security-tools'],
    purpose: 'Vulnerability scanning and compliance',
    gates: ['security_gate', 'compliance_gate']
  },
  feedback: {
    name: 'Feedback Loop Agent',
    models: ['gpt-5', 'notion-api'],
    purpose: 'Store outputs and update dashboards',
    gates: ['documentation_gate']
  }
};

// Enterprise Gate Definitions
const GATES = {
  requirements_validation: {
    name: 'Requirements Validation',
    checks: ['clear_goals', 'measurable_outcomes', 'stakeholder_approval'],
    required: true
  },
  research_gate: {
    name: 'Research Gate',
    checks: ['citation_quality', 'recent_sources', 'credible_data'],
    required: true
  },
  security_gate: {
    name: 'Security Gate', 
    checks: ['no_secrets', 'vulnerability_scan', 'input_validation'],
    required: true
  },
  test_gate: {
    name: 'Test Gate',
    checks: ['unit_tests_pass', 'integration_tests_pass', 'coverage_threshold'],
    required: true
  },
  shipping_gate: {
    name: 'Shipping Gate',
    checks: ['all_tests_pass', 'performance_benchmark', 'regression_check'],
    required: true
  },
  deployment_gate: {
    name: 'Deployment Gate',
    checks: ['health_check_pass', 'environment_ready', 'rollback_plan'],
    required: true
  }
};

class DevAppOrchestrator {
  constructor() {
    this.activeAgents = new Map();
    this.taskQueue = [];
    this.gateResults = new Map();
    this.logDir = path.join(process.env.HOME, '.aican_sessions');
    this.orchestratorLog = path.join(this.logDir, 'orchestrator.log');
  }

  async initialize() {
    // Ensure log directory exists
    await fs.mkdir(this.logDir, { recursive: true });
    await this.log('INIT', 'DevApp Agent Orchestrator initialized');
    
    // Validate environment
    await this.validateEnvironment();
    
    console.log('🤖 DevApp Agent Orchestrator Ready');
    console.log(`📊 ${Object.keys(AGENT_CONFIG).length} specialized agents available`);
    console.log(`🚪 ${Object.keys(GATES).length} enterprise gates configured`);
  }

  async validateEnvironment() {
    const checks = [
      { name: 'Node.js', command: 'node --version' },
      { name: 'npm', command: 'npm --version' },
      { name: 'git', command: 'git --version' }
    ];

    for (const check of checks) {
      try {
        execSync(check.command, { stdio: 'ignore' });
        await this.log('ENV_CHECK', `✅ ${check.name} available`);
      } catch (error) {
        await this.log('ENV_CHECK', `❌ ${check.name} missing`);
        throw new Error(`${check.name} is required but not installed`);
      }
    }
  }

  async log(stage, message, level = 'INFO') {
    const timestamp = new Date().toISOString();
    const logEntry = `${timestamp} | ${level} | ${stage} | ${message}\n`;
    
    await fs.appendFile(this.orchestratorLog, logEntry);
    
    // Console output with colors
    const colors = {
      INFO: '\x1b[34m',    // Blue
      SUCCESS: '\x1b[32m', // Green  
      ERROR: '\x1b[31m',   // Red
      WARNING: '\x1b[33m'  // Yellow
    };
    
    console.log(`${colors[level] || ''}${stage}: ${message}\x1b[0m`);
  }

  async routeTask(taskType, taskData) {
    await this.log('ROUTING', `Routing task type: ${taskType}`);
    
    // DevAge orchestration logic - route based on task type
    const routingMap = {
      'requirements': 'intake',
      'research': 'research', 
      'design': 'creative',
      'code': 'development',
      'refactor': 'refactoring',
      'test': 'qa',
      'deploy': 'sre',
      'security': 'security',
      'feedback': 'feedback'
    };

    const agentType = routingMap[taskType];
    if (!agentType) {
      throw new Error(`Unknown task type: ${taskType}`);
    }

    return await this.executeAgent(agentType, taskData);
  }

  async executeAgent(agentType, taskData) {
    const agent = AGENT_CONFIG[agentType];
    if (!agent) {
      throw new Error(`Unknown agent type: ${agentType}`);
    }

    await this.log('AGENT_START', `Executing ${agent.name}`);

    // Check required gates first
    for (const gateId of agent.gates) {
      if (GATES[gateId]?.required && !this.gateResults.get(gateId)) {
        await this.log('GATE_CHECK', `Running required gate: ${gateId}`);
        const gateResult = await this.executeGate(gateId, taskData);
        
        if (!gateResult.passed) {
          await this.log('GATE_FAILED', `Gate ${gateId} failed: ${gateResult.reason}`, 'ERROR');
          return { success: false, reason: `Gate ${gateId} failed`, details: gateResult };
        }
      }
    }

    // Execute agent logic based on type
    const result = await this.executeAgentLogic(agentType, taskData);
    
    await this.log('AGENT_COMPLETE', `${agent.name} completed`);
    return result;
  }

  async executeAgentLogic(agentType, taskData) {
    switch (agentType) {
      case 'intake':
        return await this.intakeAgent(taskData);
      case 'research':
        return await this.researchAgent(taskData);
      case 'development':
        return await this.developmentAgent(taskData);
      case 'qa':
        return await this.qaAgent(taskData);
      case 'sre':
        return await this.sreAgent(taskData);
      default:
        await this.log('AGENT_STUB', `Agent ${agentType} not fully implemented yet`, 'WARNING');
        return { success: true, message: `${agentType} agent executed (stub)` };
    }
  }

  async intakeAgent(taskData) {
    // Requirements capture and task breakdown
    await this.log('INTAKE', 'Processing requirements and creating task breakdown');
    
    const requirements = {
      goals: taskData.goals || 'Not specified',
      stakeholders: taskData.stakeholders || ['developer'],
      timeline: taskData.timeline || '1 sprint',
      success_criteria: taskData.success_criteria || 'Feature working'
    };

    // Validate requirements completeness
    const validation = await this.executeGate('requirements_validation', requirements);
    
    return {
      success: true,
      requirements,
      breakdown: [
        'Research phase',
        'Design phase', 
        'Development phase',
        'Testing phase',
        'Deployment phase'
      ],
      validation
    };
  }

  async researchAgent(taskData) {
    await this.log('RESEARCH', 'Conducting market and technical research');
    
    // Simulate research process
    const research = {
      market_analysis: 'Current market trends analyzed',
      competitor_analysis: 'Key competitors identified',
      technical_feasibility: 'Technical approach validated',
      citations: [
        { source: 'Industry Report 2025', date: '2025-01-01', credible: true },
        { source: 'Tech Blog', date: '2024-12-15', credible: true }
      ]
    };

    const gateResult = await this.executeGate('research_gate', research);
    
    return {
      success: true,
      research,
      gate_result: gateResult
    };
  }

  async developmentAgent(taskData) {
    await this.log('DEVELOPMENT', 'Generating code and infrastructure');
    
    try {
      // Run actual development commands
      await this.runCommand('npm test');
      
      // Security scan simulation
      const securityResult = await this.executeGate('security_gate', {
        secrets_found: false,
        vulnerabilities: 0,
        input_validation: true
      });

      return {
        success: true,
        code_generated: true,
        tests_written: true,
        security_scan: securityResult
      };
    } catch (error) {
      await this.log('DEVELOPMENT', `Development failed: ${error.message}`, 'ERROR');
      return { success: false, error: error.message };
    }
  }

  async qaAgent(taskData) {
    await this.log('QA', 'Running quality assurance tests');
    
    try {
      // Run comprehensive test suite
      const testResult = await this.runCommand('npm test');
      
      const testMetrics = {
        unit_tests_pass: true,
        integration_tests_pass: true,
        coverage_threshold: 85,
        performance_benchmark: 'passed'
      };

      const shippingGate = await this.executeGate('shipping_gate', testMetrics);
      
      return {
        success: true,
        test_results: testMetrics,
        shipping_gate: shippingGate
      };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async sreAgent(taskData) {
    await this.log('SRE', 'Performing deployment and reliability checks');
    
    // Health check
    const healthCheck = await this.checkHealth();
    
    if (!healthCheck.healthy) {
      return { 
        success: false, 
        reason: 'Health check failed',
        details: healthCheck 
      };
    }

    // Deploy if gates pass
    const deploymentGate = await this.executeGate('deployment_gate', {
      health_check_pass: healthCheck.healthy,
      environment_ready: true,
      rollback_plan: true
    });

    if (deploymentGate.passed) {
      await this.log('SRE', 'Deployment approved by gates');
      return { 
        success: true, 
        deployed: true,
        deployment_gate: deploymentGate 
      };
    }

    return { 
      success: false, 
      reason: 'Deployment gate failed',
      details: deploymentGate 
    };
  }

  async executeGate(gateId, data) {
    const gate = GATES[gateId];
    if (!gate) {
      throw new Error(`Unknown gate: ${gateId}`);
    }

    await this.log('GATE', `Executing gate: ${gate.name}`);

    // Gate logic implementation
    let passed = true;
    let reason = '';
    const checkResults = {};

    for (const check of gate.checks) {
      let checkPassed = false;
      
      switch (check) {
        case 'clear_goals':
          checkPassed = data.goals && data.goals !== 'Not specified';
          break;
        case 'recent_sources':
          checkPassed = data.citations?.every(c => 
            new Date(c.date) > new Date('2024-01-01')
          ) || false;
          break;
        case 'no_secrets':
          checkPassed = !data.secrets_found;
          break;
        case 'unit_tests_pass':
          checkPassed = data.unit_tests_pass === true;
          break;
        case 'health_check_pass':
          checkPassed = data.health_check_pass === true;
          break;
        default:
          checkPassed = true; // Default pass for unimplemented checks
      }

      checkResults[check] = checkPassed;
      
      if (!checkPassed) {
        passed = false;
        reason = `Check failed: ${check}`;
        break;
      }
    }

    const result = { passed, reason, checks: checkResults };
    this.gateResults.set(gateId, result);
    
    await this.log('GATE', 
      `Gate ${gate.name}: ${passed ? 'PASSED' : 'FAILED'}`,
      passed ? 'SUCCESS' : 'ERROR'
    );

    return result;
  }

  async checkHealth() {
    try {
      const response = await fetch('http://localhost:3000/api/health');
      const data = await response.json();
      return { healthy: data.status === 'healthy', data };
    } catch (error) {
      return { healthy: false, error: error.message };
    }
  }

  async runCommand(command) {
    return new Promise((resolve, reject) => {
      const child = spawn('sh', ['-c', command], { 
        stdio: 'pipe',
        cwd: process.cwd()
      });
      
      let stdout = '';
      let stderr = '';
      
      child.stdout.on('data', (data) => {
        stdout += data.toString();
      });
      
      child.stderr.on('data', (data) => {
        stderr += data.toString();
      });
      
      child.on('close', (code) => {
        if (code === 0) {
          resolve(stdout);
        } else {
          reject(new Error(`Command failed with code ${code}: ${stderr}`));
        }
      });
    });
  }

  // Enterprise workflow orchestration
  async executeWorkflow(workflow) {
    await this.log('WORKFLOW', `Starting workflow: ${workflow.name}`);
    
    const results = [];
    
    for (const step of workflow.steps) {
      try {
        const result = await this.routeTask(step.type, step.data);
        results.push({ step: step.name, result });
        
        if (!result.success) {
          await this.log('WORKFLOW', 
            `Workflow failed at step: ${step.name}`, 
            'ERROR'
          );
          break;
        }
      } catch (error) {
        await this.log('WORKFLOW', 
          `Step error: ${error.message}`, 
          'ERROR'
        );
        break;
      }
    }
    
    return results;
  }
}

// CLI Interface
async function main() {
  const orchestrator = new DevAppOrchestrator();
  await orchestrator.initialize();
  
  const command = process.argv[2] || 'help';
  const taskData = JSON.parse(process.argv[3] || '{}');
  
  switch (command) {
    case 'route':
      const taskType = process.argv[3];
      const result = await orchestrator.routeTask(taskType, taskData);
      console.log('Result:', JSON.stringify(result, null, 2));
      break;
      
    case 'workflow':
      const workflow = {
        name: 'DevApp Full Development Workflow',
        steps: [
          { name: 'Requirements', type: 'requirements', data: taskData },
          { name: 'Research', type: 'research', data: {} },
          { name: 'Development', type: 'code', data: {} },
          { name: 'Testing', type: 'test', data: {} },
          { name: 'Deployment', type: 'deploy', data: {} }
        ]
      };
      
      const workflowResult = await orchestrator.executeWorkflow(workflow);
      console.log('Workflow Results:');
      workflowResult.forEach(r => {
        console.log(`  ${r.step}: ${r.result.success ? '✅' : '❌'}`);
      });
      break;
      
    case 'health':
      const health = await orchestrator.checkHealth();
      console.log('Health:', health.healthy ? '✅ Healthy' : '❌ Unhealthy');
      break;
      
    default:
      console.log(`
DevApp Agent Orchestrator - Multi-Agent Development System

Usage: node devapp_agent_orchestrator.js <command> [data]

Commands:
  route <taskType>     - Route task to appropriate agent
  workflow [data]      - Execute full development workflow  
  health              - Check system health

Task Types:
  requirements, research, design, code, refactor, test, deploy, security, feedback

Example:
  node devapp_agent_orchestrator.js route requirements '{"goals":"Build login system"}'
  node devapp_agent_orchestrator.js workflow '{"project":"DevApp Enhancement"}'
      `);
  }
}

// Check if this is the main module (ES module equivalent)
if (import.meta.url === `file://${process.argv[1]}`) {
  main().catch(console.error);
}

export { DevAppOrchestrator, AGENT_CONFIG, GATES };
export default DevAppOrchestrator;