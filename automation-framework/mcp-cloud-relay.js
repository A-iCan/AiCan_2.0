#!/usr/bin/env node

/**
 * MCP Cloud Relay System
 * Bridges chat → webhook → local terminal execution via MCP
 */

const express = require('express');
const { exec } = require('child_process');
const WebSocket = require('ws');
const app = express();

// Configuration
const CONFIG = {
  port: process.env.MCP_RELAY_PORT || 8888,
  mcpPath: 'npx iterm-mcp',
  logLevel: process.env.LOG_LEVEL || 'info'
};

app.use(express.json());

// Logging utility
const log = (level, message, data = null) => {
  if (level === 'error' || CONFIG.logLevel === 'debug') {
    console.log(`[${new Date().toISOString()}] ${level.toUpperCase()}: ${message}`, data || '');
  }
};

/**
 * Core MCP Terminal Interface
 */
class MCPTerminalInterface {
  constructor() {
    this.commandQueue = [];
    this.isProcessing = false;
  }

  async executeCommand(command, options = {}) {
    const { timeout = 10000, waitForOutput = true } = options;
    
    log('info', `Executing command: ${command}`);
    
    try {
      // Use iTerm2 AppleScript integration for reliable command execution
      const appleScript = `
        tell application "iTerm"
          tell current session of current window
            write text "${command.replace(/"/g, '\\"')}"
            ${waitForOutput ? 'delay 1' : ''}
          end tell
        end tell
      `;
      
      const result = await this.runAppleScript(appleScript);
      log('info', 'Command executed successfully', { command, result });
      
      return {
        success: true,
        command,
        output: result,
        timestamp: new Date().toISOString()
      };
      
    } catch (error) {
      log('error', 'Command execution failed', { command, error: error.message });
      
      return {
        success: false,
        command,
        error: error.message,
        timestamp: new Date().toISOString()
      };
    }
  }

  async runAppleScript(script) {
    return new Promise((resolve, reject) => {
      exec(`osascript -e '${script}'`, (error, stdout, stderr) => {
        if (error) {
          reject(new Error(`AppleScript failed: ${stderr || error.message}`));
        } else {
          resolve(stdout.trim());
        }
      });
    });
  }

  async getTerminalOutput(lines = 10) {
    const appleScript = `
      tell application "iTerm"
        tell current session of current window
          get contents
        end tell
      end tell
    `;
    
    try {
      const output = await this.runAppleScript(appleScript);
      const outputLines = output.split('\n').slice(-lines);
      return outputLines.join('\n');
    } catch (error) {
      log('error', 'Failed to get terminal output', error.message);
      return null;
    }
  }
}

const mcpTerminal = new MCPTerminalInterface();

/**
 * Cloud Relay Endpoints
 */

// Health check
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    timestamp: new Date().toISOString(),
    config: {
      port: CONFIG.port,
      mcpEnabled: true
    }
  });
});

// Execute single command
app.post('/execute', async (req, res) => {
  const { command, options = {} } = req.body;
  
  if (!command) {
    return res.status(400).json({
      error: 'Command is required',
      timestamp: new Date().toISOString()
    });
  }

  try {
    const result = await mcpTerminal.executeCommand(command, options);
    res.json(result);
  } catch (error) {
    log('error', 'Execute endpoint error', error.message);
    res.status(500).json({
      error: error.message,
      timestamp: new Date().toISOString()
    });
  }
});

// Execute AiCan-specific workflows
app.post('/aican/:workflow', async (req, res) => {
  const { workflow } = req.params;
  const { params = {} } = req.body;
  
  log('info', `AiCan workflow requested: ${workflow}`, params);
  
  const workflowCommands = {
    scaffold: (p) => `./bin/aican scaffold ${p.featureName || 'default-feature'}`,
    deploy: (p) => `./bin/aican deploy ${p.environment || 'development'}`,
    test: (p) => `./bin/aican test ${p.testSuite || 'all'}`,
    build: (p) => `./bin/aican build ${p.target || 'development'}`,
    status: () => './bin/aican status',
    health: () => './scripts/comprehensive_health_check.sh'
  };

  const command = workflowCommands[workflow];
  
  if (!command) {
    return res.status(400).json({
      error: `Unknown workflow: ${workflow}`,
      availableWorkflows: Object.keys(workflowCommands),
      timestamp: new Date().toISOString()
    });
  }

  try {
    const commandStr = command(params);
    const result = await mcpTerminal.executeCommand(commandStr, { timeout: 30000 });
    
    // Get additional output for AiCan workflows
    const terminalOutput = await mcpTerminal.getTerminalOutput(20);
    
    res.json({
      ...result,
      workflow,
      parameters: params,
      terminalOutput
    });
  } catch (error) {
    log('error', 'AiCan workflow error', { workflow, error: error.message });
    res.status(500).json({
      error: error.message,
      workflow,
      timestamp: new Date().toISOString()
    });
  }
});

// Get terminal output
app.get('/output/:lines?', async (req, res) => {
  const lines = parseInt(req.params.lines) || 10;
  
  try {
    const output = await mcpTerminal.getTerminalOutput(lines);
    res.json({
      output,
      lines: lines,
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    log('error', 'Output endpoint error', error.message);
    res.status(500).json({
      error: error.message,
      timestamp: new Date().toISOString()
    });
  }
});

// Batch command execution
app.post('/batch', async (req, res) => {
  const { commands, options = {} } = req.body;
  
  if (!Array.isArray(commands) || commands.length === 0) {
    return res.status(400).json({
      error: 'Commands array is required',
      timestamp: new Date().toISOString()
    });
  }

  const results = [];
  
  for (const command of commands) {
    try {
      const result = await mcpTerminal.executeCommand(command, options);
      results.push(result);
      
      // Small delay between commands
      await new Promise(resolve => setTimeout(resolve, 500));
    } catch (error) {
      results.push({
        success: false,
        command,
        error: error.message,
        timestamp: new Date().toISOString()
      });
    }
  }

  res.json({
    batchResults: results,
    totalCommands: commands.length,
    successCount: results.filter(r => r.success).length,
    timestamp: new Date().toISOString()
  });
});

// Start server
const server = app.listen(CONFIG.port, () => {
  console.log(`🚀 MCP Cloud Relay Server running on port ${CONFIG.port}`);
  console.log(`📡 Ready for automation requests`);
  console.log(`🔗 iTerm2 MCP integration: ${CONFIG.mcpPath}`);
  
  log('info', 'Server started', {
    port: CONFIG.port,
    mcpPath: CONFIG.mcpPath,
    endpoints: ['/health', '/execute', '/aican/:workflow', '/output/:lines', '/batch']
  });
});

// Graceful shutdown
process.on('SIGINT', () => {
  console.log('\n🛑 Shutting down MCP Cloud Relay Server...');
  server.close(() => {
    console.log('✅ Server closed gracefully');
    process.exit(0);
  });
});

module.exports = { app, mcpTerminal, CONFIG };