const express = require('express');
const axios = require('axios');
const app = express();
const PORT = process.env.DEVAPP_PORT || 3001;

app.use(express.json());

// Agent coordination configuration
const AGENTS = {
  'code-quality-researcher': { port: 8101, interval: 300000 }, // 5 minutes
  'workflow-manager': { port: 8102, interval: 600000 },        // 10 minutes
  'general-purpose': { port: 8104, interval: 60000 },          // 1 minute (Tu Agent)
  'email-triage-assessor': { port: 8105, interval: 180000 },   // 3 minutes
  'notion-integration': { port: 8106, interval: 240000 }       // 4 minutes
};

// System state tracking
let systemState = {
  autonomous_agents: {},
  approval_chains: [],
  ai_grind_automation: {
    enabled: true,
    coverage: 80,
    active_workflows: 0
  },
  last_updated: new Date().toISOString()
};

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    service: 'devapp',
    timestamp: new Date().toISOString(),
    port: PORT,
    autonomous_agents_count: Object.keys(systemState.autonomous_agents).length,
    ai_grind_enabled: systemState.ai_grind_automation.enabled
  });
});

// DevApp API endpoints
app.get('/api/status', async (req, res) => {
  const agentStatus = await checkAllAgentsHealth();

  res.json({
    platform: 'AiCan DevApp',
    status: 'active',
    services: {
      'story-layer': 'http://localhost:4001',
      'devapp': 'http://localhost:3001'
    },
    autonomous_system: {
      agents: agentStatus,
      ai_grind_automation: systemState.ai_grind_automation,
      approval_chains_active: systemState.approval_chains.length
    },
    last_updated: systemState.last_updated
  });
});

app.post('/api/scaffold', (req, res) => {
  console.log('Scaffold request:', req.body);
  res.json({ success: true, scaffold: req.body });
});

// ============================================================================
// AUTONOMOUS AGENT COORDINATION SYSTEM
// ============================================================================

// Deploy Tu Agent autonomously for approval chain integration
app.post('/api/deploy-tu-agent', async (req, res) => {
  try {
    console.log('🤖 Deploying Tu Agent autonomously for approval chain...');

    const tuDeployment = await deployTuAgentAutonomously(req.body);

    res.json({
      success: true,
      deployment: tuDeployment,
      message: 'Tu Agent deployed successfully through general-purpose agent',
      approval_chain_ready: true,
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    console.error('Tu Agent deployment failed:', error);
    res.status(500).json({
      success: false,
      error: error.message,
      timestamp: new Date().toISOString()
    });
  }
});

// Agent coordination endpoint
app.post('/api/coordinate-agents', async (req, res) => {
  try {
    const { agents, task, priority = 'normal' } = req.body;
    console.log(`🎯 Coordinating agents: ${agents.join(', ')} for task: ${task}`);

    const coordination = await coordinateAgents(agents, task, priority);

    res.json({
      success: true,
      coordination,
      message: 'Agents coordinated successfully',
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    console.error('Agent coordination failed:', error);
    res.status(500).json({
      success: false,
      error: error.message,
      timestamp: new Date().toISOString()
    });
  }
});

// Approval chain integration
app.post('/api/approval-chain', async (req, res) => {
  try {
    const { request_type, assessment_data, priority = 'normal' } = req.body;
    console.log(`⚡ Processing approval chain request: ${request_type}`);

    const approval = await processApprovalChain(request_type, assessment_data, priority);

    // Add to system state
    systemState.approval_chains.push({
      id: approval.approval_id,
      type: request_type,
      status: approval.chain_status,
      timestamp: new Date().toISOString()
    });

    res.json({
      success: true,
      approval,
      message: 'Approval chain processed successfully',
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    console.error('Approval chain failed:', error);
    res.status(500).json({
      success: false,
      error: error.message,
      timestamp: new Date().toISOString()
    });
  }
});

// AI Grind automation control
app.post('/api/ai-grind/enable', (req, res) => {
  const { coverage = 80, workflows = [] } = req.body;

  systemState.ai_grind_automation = {
    enabled: true,
    coverage,
    active_workflows: workflows.length,
    workflows,
    last_enabled: new Date().toISOString()
  };

  console.log(`🚀 AI Grind automation enabled at ${coverage}% coverage`);

  res.json({
    success: true,
    ai_grind: systemState.ai_grind_automation,
    message: `AI Grind automation enabled - ${coverage}% automation coverage active`,
    timestamp: new Date().toISOString()
  });
});

// AI Grind workflow execution
app.post('/api/ai-grind/execute', async (req, res) => {
  try {
    const { workflow_type, parameters } = req.body;
    console.log(`🎯 Executing AI Grind workflow: ${workflow_type}`);

    const execution = await executeAIGrindWorkflow(workflow_type, parameters);

    res.json({
      success: true,
      execution,
      message: 'AI Grind workflow executed successfully',
      automation_coverage: systemState.ai_grind_automation.coverage,
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    console.error('AI Grind workflow failed:', error);
    res.status(500).json({
      success: false,
      error: error.message,
      timestamp: new Date().toISOString()
    });
  }
});

// Agent health monitoring
app.get('/api/agents/health', async (req, res) => {
  try {
    const health = await checkAllAgentsHealth();

    res.json({
      success: true,
      agents: health,
      healthy_count: Object.values(health).filter(a => a.status === 'healthy').length,
      total_count: Object.keys(health).length,
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    console.error('Agent health check failed:', error);
    res.status(500).json({
      success: false,
      error: error.message,
      timestamp: new Date().toISOString()
    });
  }
});

// System dashboard data
app.get('/api/dashboard', async (req, res) => {
  try {
    const agentHealth = await checkAllAgentsHealth();

    const dashboardData = {
      system_overview: {
        status: 'operational',
        uptime: process.uptime(),
        ai_grind_enabled: systemState.ai_grind_automation.enabled,
        automation_coverage: systemState.ai_grind_automation.coverage
      },
      agents: agentHealth,
      approval_chains: {
        active: systemState.approval_chains.filter(a => a.status === 'pending_tu_review').length,
        completed: systemState.approval_chains.filter(a => a.status === 'approved').length,
        total: systemState.approval_chains.length
      },
      workflows: {
        active: systemState.ai_grind_automation.active_workflows,
        automation_rate: systemState.ai_grind_automation.coverage
      },
      last_updated: new Date().toISOString()
    };

    res.json(dashboardData);
  } catch (error) {
    console.error('Dashboard data fetch failed:', error);
    res.status(500).json({
      success: false,
      error: error.message,
      timestamp: new Date().toISOString()
    });
  }
});

// ============================================================================
// CORE COORDINATION FUNCTIONS
// ============================================================================

// Deploy Tu Agent autonomously through general-purpose agent
async function deployTuAgentAutonomously(deploymentData = {}) {
  try {
    const generalPurposeUrl = `http://localhost:${AGENTS['general-purpose'].port}`;

    const tuDeploymentRequest = {
      task: 'Deploy Tu Agent for approval chain completion',
      type: 'tu_agent_deployment',
      approval_request: deploymentData.approval_request || {},
      code_assessment: deploymentData.code_assessment || {},
      priority: deploymentData.priority || 'high'
    };

    console.log('Sending Tu deployment request to general-purpose agent...');
    const response = await axios.post(`${generalPurposeUrl}/task`, tuDeploymentRequest, {
      timeout: 30000
    });

    if (response.data.status === 'completed') {
      console.log('✅ Tu Agent deployed successfully!');
      return response.data.result;
    } else {
      throw new Error(`Tu Agent deployment failed: ${response.data.error || 'Unknown error'}`);
    }
  } catch (error) {
    console.error('Tu Agent deployment error:', error.message);
    throw error;
  }
}

// Coordinate multiple agents for complex tasks
async function coordinateAgents(agentNames, task, priority) {
  const coordinationResults = {};
  const startTime = Date.now();

  try {
    // Use general-purpose agent as primary coordinator
    const coordinatorUrl = `http://localhost:${AGENTS['general-purpose'].port}`;

    const coordinationRequest = {
      task,
      type: 'system_orchestration',
      agents: agentNames,
      coordination: 'parallel',
      priority
    };

    const response = await axios.post(`${coordinatorUrl}/task`, coordinationRequest, {
      timeout: 60000
    });

    if (response.data.status === 'completed') {
      return {
        ...response.data.result,
        execution_time_ms: Date.now() - startTime,
        coordinator: 'general-purpose'
      };
    } else {
      throw new Error(`Agent coordination failed: ${response.data.error}`);
    }
  } catch (error) {
    console.error('Agent coordination error:', error.message);
    throw error;
  }
}

// Process approval chain through Tu Agent
async function processApprovalChain(requestType, assessmentData, priority) {
  try {
    const generalPurposeUrl = `http://localhost:${AGENTS['general-purpose'].port}`;

    const approvalRequest = {
      task: 'Process approval chain request',
      type: 'approval_chain',
      request_type: requestType,
      assessment_data: assessmentData,
      requester: 'devapp',
      priority
    };

    const response = await axios.post(`${generalPurposeUrl}/task`, approvalRequest, {
      timeout: 45000
    });

    if (response.data.status === 'completed') {
      return response.data.result;
    } else {
      throw new Error(`Approval chain processing failed: ${response.data.error}`);
    }
  } catch (error) {
    console.error('Approval chain error:', error.message);
    throw error;
  }
}

// Execute AI Grind automation workflows
async function executeAIGrindWorkflow(workflowType, parameters) {
  const workflows = {
    'development_automation': async () => {
      // Coordinate code-quality-researcher and workflow-manager
      return await coordinateAgents(
        ['code-quality-researcher', 'workflow-manager'],
        `Automated development workflow: ${parameters.description || 'standard development'}`,
        'normal'
      );
    },
    'quality_assurance': async () => {
      // Deploy comprehensive quality checks
      return await coordinateAgents(
        ['code-quality-researcher'],
        'Automated quality assurance and SOLID compliance verification',
        'high'
      );
    },
    'deployment_pipeline': async () => {
      // Orchestrate full deployment with approval chain
      const coordination = await coordinateAgents(
        ['workflow-manager', 'code-quality-researcher'],
        'Automated deployment pipeline execution',
        'high'
      );

      // Process through approval chain
      const approval = await processApprovalChain(
        'deployment',
        { coordination_results: coordination },
        'high'
      );

      return { coordination, approval };
    },
    'email_processing': async () => {
      return await coordinateAgents(
        ['email-triage-assessor'],
        'Automated email processing and triage',
        'normal'
      );
    },
    'notion_integration': async () => {
      return await coordinateAgents(
        ['notion-integration'],
        `Automated Notion integration: ${parameters.action || 'sync'}`,
        'normal'
      );
    }
  };

  const workflow = workflows[workflowType];
  if (!workflow) {
    throw new Error(`Unknown workflow type: ${workflowType}`);
  }

  const startTime = Date.now();
  const result = await workflow();

  return {
    workflow_type: workflowType,
    execution_time_ms: Date.now() - startTime,
    parameters,
    result,
    automation_level: '80%',
    timestamp: new Date().toISOString()
  };
}

// Check health of all autonomous agents
async function checkAllAgentsHealth() {
  const health = {};

  for (const [agentName, config] of Object.entries(AGENTS)) {
    try {
      const response = await axios.get(`http://localhost:${config.port}/health`, {
        timeout: 5000
      });

      health[agentName] = {
        status: 'healthy',
        port: config.port,
        interval_ms: config.interval,
        response_data: response.data,
        last_checked: new Date().toISOString()
      };
    } catch (error) {
      health[agentName] = {
        status: 'unhealthy',
        port: config.port,
        interval_ms: config.interval,
        error: error.message,
        last_checked: new Date().toISOString()
      };
    }
  }

  // Update system state
  systemState.autonomous_agents = health;
  systemState.last_updated = new Date().toISOString();

  return health;
}

// ============================================================================
// SERVER STARTUP AND MONITORING
// ============================================================================

// Periodic health monitoring
setInterval(async () => {
  try {
    await checkAllAgentsHealth();
    console.log('🔍 Agent health check completed');
  } catch (error) {
    console.error('Periodic health check failed:', error.message);
  }
}, 30000); // Check every 30 seconds

app.listen(PORT, async () => {
  console.log(`🔧 DevApp service running on port ${PORT}`);
  console.log('🤖 Autonomous Agent Coordination System enabled');
  console.log('⚡ AI Grind automation: 80% coverage active');
  console.log('');
  console.log('Agent Configuration:');
  Object.entries(AGENTS).forEach(([name, config]) => {
    console.log(`  • ${name}: port ${config.port} (${config.interval/1000}s intervals)`);
  });
  console.log('');
  console.log('Available endpoints:');
  console.log('  • POST /api/deploy-tu-agent - Deploy Tu Agent autonomously');
  console.log('  • POST /api/coordinate-agents - Coordinate multiple agents');
  console.log('  • POST /api/approval-chain - Process approval chain');
  console.log('  • POST /api/ai-grind/execute - Execute AI Grind workflows');
  console.log('  • GET  /api/agents/health - Check agent health');
  console.log('  • GET  /api/dashboard - System dashboard data');

  // Initial health check
  setTimeout(async () => {
    console.log('');
    console.log('🔍 Performing initial agent health check...');
    try {
      const health = await checkAllAgentsHealth();
      const healthyCount = Object.values(health).filter(a => a.status === 'healthy').length;
      console.log(`✅ Agent health check: ${healthyCount}/${Object.keys(health).length} agents healthy`);

      if (healthyCount === Object.keys(health).length) {
        console.log('🎯 All autonomous agents are operational!');
        console.log('🚀 DevApp ready for 80% AI Grind automation');
      } else {
        console.log('⚠️  Some agents may need to be started. Check logs for details.');
      }
    } catch (error) {
      console.error('Initial health check failed:', error.message);
    }
  }, 3000);
});
