#!/usr/bin/env node
/**
 * Cursor-iTerm2 Bidirectional Communication Bridge
 * Enables seamless automation between Cursor IDE and iTerm2
 * SOLID Principles: Single Responsibility, Open/Closed, Interface Segregation, Dependency Inversion
 */

const fs = require('fs');
const path = require('path');
const { EventEmitter } = require('events');
const { spawn, exec } = require('child_process');
const WebSocket = require('ws');
const http = require('http');

// Interfaces for SOLID compliance
class ICommunicationBridge {
  async sendCommand(command, target) { throw new Error('Not implemented'); }
  async receiveStatus() { throw new Error('Not implemented'); }
  async synchronizeState() { throw new Error('Not implemented'); }
}

class ITerminalController {
  async executeCommand(command) { throw new Error('Not implemented'); }
  async getStatus() { throw new Error('Not implemented'); }
  async createSession(profileName) { throw new Error('Not implemented'); }
}

class ICursorIntegration {
  async sendNotification(message) { throw new Error('Not implemented'); }
  async updateStatus(status) { throw new Error('Not implemented'); }
  async executeTask(taskName) { throw new Error('Not implemented'); }
}

// Terminal Controller Implementation (Single Responsibility)
class iTerm2Controller extends ITerminalController {
  constructor(scriptsPath = path.join(process.env.HOME, 'Library/Application Support/iTerm2/Scripts')) {
    super();
    this.scriptsPath = scriptsPath;
    this.cockpitScript = path.join(scriptsPath, 'aican_s2_cockpit.scpt');
  }

  async executeCommand(command, sessionName = null) {
    return new Promise((resolve, reject) => {
      const appleScriptCommand = `
        tell application "iTerm2"
          tell current window
            ${sessionName ? `tell session "${sessionName}" of current tab` : 'tell current session of current tab'}
              write text "${command.replace(/"/g, '\\"')}"
            end tell
          end tell
        end tell
      `;
      
      exec(`osascript -e '${appleScriptCommand}'`, (error, stdout, stderr) => {
        if (error) {
          reject(new Error(`iTerm2 command failed: ${error.message}`));
        } else {
          resolve({ success: true, output: stdout });
        }
      });
    });
  }

  async getStatus() {
    return new Promise((resolve, reject) => {
      const appleScriptCommand = `
        tell application "iTerm2"
          tell current window
            set sessionCount to count of sessions of current tab
            set activeSession to name of current session of current tab
            return "sessions:" & sessionCount & ",active:" & activeSession
          end tell
        end tell
      `;
      
      exec(`osascript -e '${appleScriptCommand}'`, (error, stdout, stderr) => {
        if (error) {
          reject(new Error(`Failed to get iTerm2 status: ${error.message}`));
        } else {
          const output = stdout.trim();
          const [sessionsStr, activeStr] = output.split(',');
          resolve({
            sessionCount: parseInt(sessionsStr.split(':')[1]) || 0,
            activeSession: activeStr.split(':')[1] || 'unknown',
            timestamp: new Date().toISOString()
          });
        }
      });
    });
  }

  async createSession(profileName = 'Default') {
    return new Promise((resolve, reject) => {
      const appleScriptCommand = `
        tell application "iTerm2"
          tell current window
            create tab with profile "${profileName}"
            set newSession to current session of current tab
            return "created:" & (id of newSession)
          end tell
        end tell
      `;
      
      exec(`osascript -e '${appleScriptCommand}'`, (error, stdout, stderr) => {
        if (error) {
          reject(new Error(`Failed to create iTerm2 session: ${error.message}`));
        } else {
          const sessionId = stdout.trim().split(':')[1];
          resolve({ sessionId, profileName });
        }
      });
    });
  }

  async launchCockpit() {
    return new Promise((resolve, reject) => {
      if (!fs.existsSync(this.cockpitScript)) {
        reject(new Error('iTerm2 cockpit script not found. Run setup first.'));
        return;
      }

      exec(`osascript "${this.cockpitScript}"`, (error, stdout, stderr) => {
        if (error) {
          reject(new Error(`Failed to launch iTerm2 cockpit: ${error.message}`));
        } else {
          resolve({ launched: true, output: stdout });
        }
      });
    });
  }
}

// Cursor Integration Implementation (Single Responsibility)
class CursorIntegration extends ICursorIntegration {
  constructor(projectRoot) {
    super();
    this.projectRoot = projectRoot;
    this.notificationFile = path.join(projectRoot, 'claude_to_cursor_notification.json');
    this.statusFile = path.join(projectRoot, '.cursor/status.json');
    this.tasksFile = path.join(projectRoot, '.vscode/tasks.json');
  }

  async sendNotification(message) {
    const notification = {
      source: 'iTerm2-Bridge',
      target: 'Cursor',
      timestamp: new Date().toISOString(),
      type: 'automation_update',
      priority: message.priority || 'normal',
      summary: message.summary || 'Automation Update',
      details: message.details || '',
      metrics: message.metrics || {},
      collaboration_active: true,
      system_operational: true
    };

    await fs.promises.writeFile(
      this.notificationFile,
      JSON.stringify(notification, null, 2),
      'utf8'
    );

    return { sent: true, file: this.notificationFile };
  }

  async updateStatus(status) {
    const statusUpdate = {
      bridge_status: 'active',
      iterm_connection: status.iterm_connection || 'unknown',
      last_command: status.last_command || null,
      active_sessions: status.active_sessions || 0,
      timestamp: new Date().toISOString(),
      ...status
    };

    // Ensure .cursor directory exists
    const cursorDir = path.dirname(this.statusFile);
    if (!fs.existsSync(cursorDir)) {
      await fs.promises.mkdir(cursorDir, { recursive: true });
    }

    await fs.promises.writeFile(
      this.statusFile,
      JSON.stringify(statusUpdate, null, 2),
      'utf8'
    );

    return { updated: true, file: this.statusFile };
  }

  async executeTask(taskName) {
    try {
      const tasksContent = await fs.promises.readFile(this.tasksFile, 'utf8');
      const tasks = JSON.parse(tasksContent);
      
      const task = tasks.tasks.find(t => t.label === taskName);
      if (!task) {
        throw new Error(`Task '${taskName}' not found`);
      }

      return new Promise((resolve, reject) => {
        const command = `${task.command} ${task.args?.join(' ') || ''}`;
        const workingDir = task.options?.cwd || this.projectRoot;
        
        exec(command, { cwd: workingDir }, (error, stdout, stderr) => {
          if (error) {
            reject(new Error(`Task execution failed: ${error.message}`));
          } else {
            resolve({ 
              task: taskName, 
              success: true, 
              output: stdout,
              stderr: stderr 
            });
          }
        });
      });
    } catch (error) {
      throw new Error(`Failed to execute Cursor task: ${error.message}`);
    }
  }
}

// Main Communication Bridge (Dependency Inversion, Open/Closed)
class CursorITermBridge extends ICommunicationBridge {
  constructor(options = {}) {
    super();
    this.projectRoot = options.projectRoot || process.cwd();
    this.port = options.port || 9003;
    this.events = new EventEmitter();
    
    // Dependency injection
    this.terminalController = options.terminalController || new iTerm2Controller();
    this.cursorIntegration = options.cursorIntegration || new CursorIntegration(this.projectRoot);
    
    this.server = null;
    this.wsServer = null;
    this.connectedClients = new Set();
  }

  async initialize() {
    await this.startWebSocketServer();
    await this.setupFileWatchers();
    console.log(`🌉 Cursor-iTerm Bridge initialized on port ${this.port}`);
  }

  async startWebSocketServer() {
    this.server = http.createServer();
    this.wsServer = new WebSocket.Server({ server: this.server });

    this.wsServer.on('connection', (ws) => {
      this.connectedClients.add(ws);
      console.log('📡 Client connected to bridge');

      ws.on('message', async (message) => {
        try {
          const data = JSON.parse(message.toString());
          await this.handleMessage(data, ws);
        } catch (error) {
          ws.send(JSON.stringify({ error: error.message }));
        }
      });

      ws.on('close', () => {
        this.connectedClients.delete(ws);
        console.log('📡 Client disconnected from bridge');
      });
    });

    return new Promise((resolve) => {
      this.server.listen(this.port, () => {
        console.log(`🚀 Bridge WebSocket server running on port ${this.port}`);
        resolve();
      });
    });
  }

  async handleMessage(data, ws) {
    const { action, payload } = data;

    switch (action) {
      case 'execute_terminal_command':
        const result = await this.terminalController.executeCommand(
          payload.command, 
          payload.session
        );
        ws.send(JSON.stringify({ action: 'command_result', result }));
        break;

      case 'get_terminal_status':
        const status = await this.terminalController.getStatus();
        ws.send(JSON.stringify({ action: 'terminal_status', status }));
        break;

      case 'create_terminal_session':
        const session = await this.terminalController.createSession(payload.profile);
        ws.send(JSON.stringify({ action: 'session_created', session }));
        break;

      case 'launch_cockpit':
        const cockpit = await this.terminalController.launchCockpit();
        ws.send(JSON.stringify({ action: 'cockpit_launched', cockpit }));
        break;

      case 'send_cursor_notification':
        const notification = await this.cursorIntegration.sendNotification(payload.message);
        ws.send(JSON.stringify({ action: 'notification_sent', notification }));
        break;

      case 'execute_cursor_task':
        const taskResult = await this.cursorIntegration.executeTask(payload.taskName);
        ws.send(JSON.stringify({ action: 'task_executed', taskResult }));
        break;

      default:
        ws.send(JSON.stringify({ error: `Unknown action: ${action}` }));
    }
  }

  async setupFileWatchers() {
    // Watch for changes in Cursor configuration
    const cursorConfigPath = path.join(this.projectRoot, '.cursor');
    if (fs.existsSync(cursorConfigPath)) {
      fs.watch(cursorConfigPath, { recursive: true }, (eventType, filename) => {
        this.events.emit('cursor_config_changed', { eventType, filename });
        this.broadcastToClients({
          type: 'file_change',
          source: 'cursor',
          file: filename,
          timestamp: new Date().toISOString()
        });
      });
    }

    // Watch for changes in VSCode tasks
    const vscodeConfigPath = path.join(this.projectRoot, '.vscode');
    if (fs.existsSync(vscodeConfigPath)) {
      fs.watch(vscodeConfigPath, { recursive: true }, (eventType, filename) => {
        this.events.emit('vscode_config_changed', { eventType, filename });
        this.broadcastToClients({
          type: 'file_change',
          source: 'vscode',
          file: filename,
          timestamp: new Date().toISOString()
        });
      });
    }
  }

  broadcastToClients(message) {
    this.connectedClients.forEach(ws => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify(message));
      }
    });
  }

  // ICommunicationBridge implementation
  async sendCommand(command, target = 'iterm') {
    if (target === 'iterm') {
      return await this.terminalController.executeCommand(command);
    } else if (target === 'cursor') {
      return await this.cursorIntegration.executeTask(command);
    } else {
      throw new Error(`Unknown target: ${target}`);
    }
  }

  async receiveStatus() {
    const [itermStatus, cursorStatus] = await Promise.all([
      this.terminalController.getStatus(),
      this.getCursorStatus()
    ]);

    return {
      bridge_active: true,
      iterm: itermStatus,
      cursor: cursorStatus,
      clients_connected: this.connectedClients.size,
      timestamp: new Date().toISOString()
    };
  }

  async getCursorStatus() {
    try {
      if (fs.existsSync(this.cursorIntegration.statusFile)) {
        const content = await fs.promises.readFile(this.cursorIntegration.statusFile, 'utf8');
        return JSON.parse(content);
      }
    } catch (error) {
      console.warn('Failed to read Cursor status:', error.message);
    }
    
    return { status: 'unknown', error: 'Status file not accessible' };
  }

  async synchronizeState() {
    const status = await this.receiveStatus();
    await this.cursorIntegration.updateStatus({
      iterm_connection: 'active',
      last_sync: new Date().toISOString(),
      active_sessions: status.iterm.sessionCount,
      bridge_status: 'synchronized'
    });

    this.broadcastToClients({
      type: 'state_synchronized',
      status: status,
      timestamp: new Date().toISOString()
    });

    return status;
  }

  async shutdown() {
    console.log('🔄 Shutting down Cursor-iTerm Bridge...');
    
    this.connectedClients.forEach(ws => {
      ws.close();
    });
    
    if (this.server) {
      this.server.close();
    }
    
    console.log('✅ Bridge shutdown complete');
  }
}

// Factory Pattern for Bridge Creation (Open/Closed Principle)
class BridgeFactory {
  static createBridge(type = 'standard', options = {}) {
    switch (type) {
      case 'standard':
        return new CursorITermBridge(options);
      case 'enterprise':
        // Could extend with enterprise features
        return new CursorITermBridge({
          ...options,
          enableEnterprise: true
        });
      default:
        throw new Error(`Unknown bridge type: ${type}`);
    }
  }
}

// CLI Interface
if (require.main === module) {
  const args = process.argv.slice(2);
  const command = args[0] || 'start';

  async function main() {
    const bridge = BridgeFactory.createBridge('standard', {
      projectRoot: process.env.PROJECT_ROOT || process.cwd(),
      port: parseInt(process.env.BRIDGE_PORT) || 9003
    });

    switch (command) {
      case 'start':
        await bridge.initialize();
        
        // Graceful shutdown
        process.on('SIGINT', async () => {
          await bridge.shutdown();
          process.exit(0);
        });
        
        break;

      case 'status':
        const status = await bridge.receiveStatus();
        console.log(JSON.stringify(status, null, 2));
        break;

      case 'sync':
        const syncResult = await bridge.synchronizeState();
        console.log('Synchronization complete:', syncResult);
        break;

      case 'test-iterm':
        await bridge.terminalController.executeCommand('echo "Bridge test successful"');
        console.log('iTerm2 test command sent');
        break;

      case 'test-cursor':
        await bridge.cursorIntegration.sendNotification({
          summary: 'Bridge Test',
          details: 'Communication bridge test successful',
          priority: 'normal'
        });
        console.log('Cursor notification sent');
        break;

      default:
        console.error(`Unknown command: ${command}`);
        console.log('Available commands: start, status, sync, test-iterm, test-cursor');
        process.exit(1);
    }
  }

  main().catch(error => {
    console.error('Bridge error:', error.message);
    process.exit(1);
  });
}

module.exports = {
  CursorITermBridge,
  iTerm2Controller,
  CursorIntegration,
  BridgeFactory
};