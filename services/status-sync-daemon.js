#!/usr/bin/env node
/**
 * Real-Time Status Synchronization Daemon
 * SOLID Principles: Interface Segregation, Single Responsibility, Dependency Inversion
 * Synchronizes status between Cursor IDE, iTerm2, and enterprise systems
 */

const fs = require('fs');
const path = require('path');
const { EventEmitter } = require('events');
const chokidar = require('chokidar');
const WebSocket = require('ws');

// Interfaces for SOLID compliance
class IStatusProvider {
  async getStatus() { throw new Error('Not implemented'); }
  async watchChanges() { throw new Error('Not implemented'); }
}

class IStatusConsumer {
  async updateStatus(status) { throw new Error('Not implemented'); }
  async notifyChange(change) { throw new Error('Not implemented'); }
}

class ISynchronizationStrategy {
  async synchronize(providers, consumers) { throw new Error('Not implemented'); }
}

// Status Providers (Single Responsibility)
class CursorStatusProvider extends IStatusProvider {
  constructor(projectRoot) {
    super();
    this.projectRoot = projectRoot;
    this.statusFile = path.join(projectRoot, '.cursor/status.json');
    this.workspaceFile = path.join(projectRoot, '.vscode/settings.json');
    this.tasksFile = path.join(projectRoot, '.vscode/tasks.json');
    this.events = new EventEmitter();
  }

  async getStatus() {
    const status = {
      source: 'cursor',
      timestamp: new Date().toISOString(),
      workspace: await this.getWorkspaceStatus(),
      tasks: await this.getTasksStatus(),
      extensions: await this.getExtensionsStatus(),
      ai_features: await this.getAIFeaturesStatus()
    };

    return status;
  }

  async getWorkspaceStatus() {
    try {
      if (fs.existsSync(this.workspaceFile)) {
        const content = await fs.promises.readFile(this.workspaceFile, 'utf8');
        const settings = JSON.parse(content);
        return {
          configured: true,
          ai_model: settings['cursor.ai.model'] || 'unknown',
          terminal_integration: settings['cursor.terminal.integratedTerminal'] || false,
          auto_save: settings['cursor.general.enableAutoSave'] || false
        };
      }
    } catch (error) {
      console.warn('Failed to read Cursor workspace status:', error.message);
    }
    
    return { configured: false, error: 'Workspace not accessible' };
  }

  async getTasksStatus() {
    try {
      if (fs.existsSync(this.tasksFile)) {
        const content = await fs.promises.readFile(this.tasksFile, 'utf8');
        const tasks = JSON.parse(content);
        return {
          available: tasks.tasks?.length || 0,
          enterprise_tasks: tasks.tasks?.filter(t => 
            t.label?.includes('Enterprise') || t.command?.includes('enterprise')
          ).length || 0
        };
      }
    } catch (error) {
      console.warn('Failed to read Cursor tasks status:', error.message);
    }

    return { available: 0, error: 'Tasks not accessible' };
  }

  async getExtensionsStatus() {
    // In a real implementation, this would check installed extensions
    return {
      claude_code_cli: 'unknown',
      github_copilot: 'unknown',
      perplexity_extension: 'unknown'
    };
  }

  async getAIFeaturesStatus() {
    try {
      const configPath = path.join(this.projectRoot, '.cursor/config.json');
      if (fs.existsSync(configPath)) {
        const content = await fs.promises.readFile(configPath, 'utf8');
        const config = JSON.parse(content);
        return {
          ai_model: config.aiModel || 'unknown',
          code_completion: config.aiFeatures?.codeCompletion || false,
          code_generation: config.aiFeatures?.codeGeneration || false,
          debugging: config.aiFeatures?.debugging || false
        };
      }
    } catch (error) {
      console.warn('Failed to read AI features status:', error.message);
    }

    return { configured: false };
  }

  async watchChanges() {
    const watchPaths = [
      this.statusFile,
      this.workspaceFile,
      this.tasksFile,
      path.join(this.projectRoot, '.cursor/config.json')
    ].filter(p => fs.existsSync(path.dirname(p)));

    if (watchPaths.length === 0) return;

    const watcher = chokidar.watch(watchPaths, { 
      persistent: true,
      ignoreInitial: true 
    });

    watcher.on('change', (filePath) => {
      this.events.emit('status_changed', {
        source: 'cursor',
        file: path.basename(filePath),
        timestamp: new Date().toISOString()
      });
    });

    return watcher;
  }
}

class ITermStatusProvider extends IStatusProvider {
  constructor() {
    super();
    this.events = new EventEmitter();
  }

  async getStatus() {
    try {
      const { exec } = require('child_process');
      
      return new Promise((resolve) => {
        const appleScriptCommand = `
          tell application "System Events"
            if (name of processes) contains "iTerm2" then
              tell application "iTerm2"
                set windowCount to count of windows
                if windowCount > 0 then
                  tell current window
                    set tabCount to count of tabs
                    set sessionCount to count of sessions of current tab
                    set activeSessionName to name of current session of current tab
                    return "running:true,windows:" & windowCount & ",tabs:" & tabCount & ",sessions:" & sessionCount & ",active:" & activeSessionName
                  end tell
                else
                  return "running:true,windows:0"
                end if
              end tell
            else
              return "running:false"
            end if
          end tell
        `;

        exec(`osascript -e '${appleScriptCommand}'`, (error, stdout) => {
          if (error) {
            resolve({
              source: 'iterm',
              timestamp: new Date().toISOString(),
              running: false,
              error: error.message
            });
            return;
          }

          const output = stdout.trim();
          const status = { 
            source: 'iterm',
            timestamp: new Date().toISOString() 
          };

          if (output.includes('running:false')) {
            status.running = false;
          } else {
            status.running = true;
            const parts = output.split(',');
            parts.forEach(part => {
              const [key, value] = part.split(':');
              if (key && value !== undefined) {
                status[key] = isNaN(value) ? value : parseInt(value);
              }
            });
          }

          resolve(status);
        });
      });
    } catch (error) {
      return {
        source: 'iterm',
        timestamp: new Date().toISOString(),
        running: false,
        error: error.message
      };
    }
  }

  async watchChanges() {
    // Poll iTerm2 status every 5 seconds
    const interval = setInterval(async () => {
      const status = await this.getStatus();
      this.events.emit('status_changed', status);
    }, 5000);

    return { stop: () => clearInterval(interval) };
  }
}

class EnterpriseStatusProvider extends IStatusProvider {
  constructor(projectRoot) {
    super();
    this.projectRoot = projectRoot;
    this.statusFile = path.join(projectRoot, 'enterprise-status.json');
    this.events = new EventEmitter();
  }

  async getStatus() {
    const status = {
      source: 'enterprise',
      timestamp: new Date().toISOString(),
      coordination_hub: await this.getCoordinationHubStatus(),
      sre_monitor: await this.getSREMonitorStatus(),
      agents: await this.getAgentsStatus()
    };

    return status;
  }

  async getCoordinationHubStatus() {
    try {
      const { exec } = require('child_process');
      return new Promise((resolve) => {
        exec('pgrep -f "enterprise-coordination-hub"', (error, stdout) => {
          resolve({
            running: !error && stdout.trim().length > 0,
            processes: stdout.trim().split('\n').filter(p => p).length
          });
        });
      });
    } catch (error) {
      return { running: false, error: error.message };
    }
  }

  async getSREMonitorStatus() {
    try {
      const { exec } = require('child_process');
      return new Promise((resolve) => {
        exec('pgrep -f "sre-monitor"', (error, stdout) => {
          resolve({
            running: !error && stdout.trim().length > 0,
            processes: stdout.trim().split('\n').filter(p => p).length
          });
        });
      });
    } catch (error) {
      return { running: false, error: error.message };
    }
  }

  async getAgentsStatus() {
    try {
      const statusFile = path.join(this.projectRoot, 'production_aican.db');
      if (fs.existsSync(statusFile)) {
        const stats = await fs.promises.stat(statusFile);
        return {
          database_exists: true,
          last_modified: stats.mtime.toISOString(),
          size_bytes: stats.size
        };
      }
    } catch (error) {
      console.warn('Failed to check agents database:', error.message);
    }

    return { database_exists: false };
  }

  async watchChanges() {
    const statusFiles = [
      this.statusFile,
      path.join(this.projectRoot, 'production_aican.db')
    ];

    const existingFiles = statusFiles.filter(f => fs.existsSync(f));
    if (existingFiles.length === 0) return;

    const watcher = chokidar.watch(existingFiles, {
      persistent: true,
      ignoreInitial: true
    });

    watcher.on('change', (filePath) => {
      this.events.emit('status_changed', {
        source: 'enterprise',
        file: path.basename(filePath),
        timestamp: new Date().toISOString()
      });
    });

    return watcher;
  }
}

// Status Consumers (Single Responsibility)
class NotificationConsumer extends IStatusConsumer {
  constructor(notificationFile) {
    super();
    this.notificationFile = notificationFile;
  }

  async updateStatus(status) {
    const notification = {
      source: 'StatusSyncDaemon',
      target: 'All',
      timestamp: new Date().toISOString(),
      type: 'status_update',
      priority: 'normal',
      summary: `System Status Update - ${status.length} sources`,
      details: this.formatStatusDetails(status),
      metrics: this.extractMetrics(status),
      collaboration_active: true,
      system_operational: this.isSystemOperational(status)
    };

    await fs.promises.writeFile(
      this.notificationFile,
      JSON.stringify(notification, null, 2),
      'utf8'
    );

    return { updated: true, file: this.notificationFile };
  }

  formatStatusDetails(statusArray) {
    let details = '# 🔄 Real-Time Status Synchronization Update\n\n';
    
    statusArray.forEach(status => {
      details += `## ${status.source.toUpperCase()} Status:\n`;
      
      if (status.source === 'cursor') {
        details += `- Workspace: ${status.workspace?.configured ? '✅ Configured' : '❌ Not configured'}\n`;
        details += `- AI Model: ${status.ai_features?.ai_model || 'Unknown'}\n`;
        details += `- Tasks Available: ${status.tasks?.available || 0}\n`;
      } else if (status.source === 'iterm') {
        details += `- Running: ${status.running ? '✅ Active' : '❌ Inactive'}\n`;
        if (status.running) {
          details += `- Windows: ${status.windows || 0}, Tabs: ${status.tabs || 0}, Sessions: ${status.sessions || 0}\n`;
        }
      } else if (status.source === 'enterprise') {
        details += `- Coordination Hub: ${status.coordination_hub?.running ? '✅ Running' : '❌ Stopped'}\n`;
        details += `- SRE Monitor: ${status.sre_monitor?.running ? '✅ Running' : '❌ Stopped'}\n`;
        details += `- Database: ${status.agents?.database_exists ? '✅ Available' : '❌ Missing'}\n`;
      }
      
      details += `- Last Update: ${status.timestamp}\n\n`;
    });

    return details;
  }

  extractMetrics(statusArray) {
    const metrics = {
      timestamp: new Date().toISOString(),
      sources_active: statusArray.length
    };

    statusArray.forEach(status => {
      if (status.source === 'cursor') {
        metrics.cursor_workspace_configured = status.workspace?.configured || false;
        metrics.cursor_tasks_available = status.tasks?.available || 0;
      } else if (status.source === 'iterm') {
        metrics.iterm_running = status.running || false;
        metrics.iterm_sessions = status.sessions || 0;
      } else if (status.source === 'enterprise') {
        metrics.enterprise_hub_running = status.coordination_hub?.running || false;
        metrics.enterprise_sre_running = status.sre_monitor?.running || false;
      }
    });

    return metrics;
  }

  isSystemOperational(statusArray) {
    return statusArray.some(status => {
      if (status.source === 'iterm') return status.running;
      if (status.source === 'cursor') return status.workspace?.configured;
      if (status.source === 'enterprise') return status.coordination_hub?.running;
      return false;
    });
  }

  async notifyChange(change) {
    console.log(`📊 Status change detected: ${change.source} - ${change.file || 'direct'} at ${change.timestamp}`);
  }
}

class FileSystemConsumer extends IStatusConsumer {
  constructor(outputDir) {
    super();
    this.outputDir = outputDir;
    this.ensureOutputDir();
  }

  async ensureOutputDir() {
    if (!fs.existsSync(this.outputDir)) {
      await fs.promises.mkdir(this.outputDir, { recursive: true });
    }
  }

  async updateStatus(status) {
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const filename = `status-sync-${timestamp}.json`;
    const filepath = path.join(this.outputDir, filename);

    const statusReport = {
      sync_timestamp: new Date().toISOString(),
      sources: status.length,
      status_data: status,
      summary: {
        operational_systems: status.filter(s => this.isSourceOperational(s)).length,
        total_systems: status.length
      }
    };

    await fs.promises.writeFile(filepath, JSON.stringify(statusReport, null, 2), 'utf8');

    // Keep only the latest 10 status files
    await this.cleanupOldFiles();

    return { updated: true, file: filepath };
  }

  isSourceOperational(status) {
    switch (status.source) {
      case 'iterm': return status.running;
      case 'cursor': return status.workspace?.configured;
      case 'enterprise': return status.coordination_hub?.running || status.sre_monitor?.running;
      default: return false;
    }
  }

  async cleanupOldFiles() {
    try {
      const files = await fs.promises.readdir(this.outputDir);
      const statusFiles = files
        .filter(f => f.startsWith('status-sync-'))
        .map(f => ({
          name: f,
          path: path.join(this.outputDir, f),
          stat: fs.statSync(path.join(this.outputDir, f))
        }))
        .sort((a, b) => b.stat.mtime - a.stat.mtime);

      if (statusFiles.length > 10) {
        for (const file of statusFiles.slice(10)) {
          await fs.promises.unlink(file.path);
        }
      }
    } catch (error) {
      console.warn('Failed to cleanup old status files:', error.message);
    }
  }

  async notifyChange(change) {
    console.log(`💾 Persisting change: ${change.source} at ${change.timestamp}`);
  }
}

// Synchronization Strategies (Strategy Pattern)
class RealTimeSynchronizationStrategy extends ISynchronizationStrategy {
  constructor(intervalMs = 10000) {
    super();
    this.intervalMs = intervalMs;
    this.isRunning = false;
    this.interval = null;
  }

  async synchronize(providers, consumers) {
    console.log(`🔄 Starting real-time synchronization (${this.intervalMs}ms interval)`);
    this.isRunning = true;

    // Set up watchers for each provider
    const watchers = await Promise.all(
      providers.map(async provider => {
        const watcher = await provider.watchChanges();
        if (provider.events) {
          provider.events.on('status_changed', async (change) => {
            await this.handleStatusChange(providers, consumers, change);
          });
        }
        return watcher;
      })
    );

    // Regular synchronization interval
    this.interval = setInterval(async () => {
      if (this.isRunning) {
        await this.performSync(providers, consumers);
      }
    }, this.intervalMs);

    // Initial sync
    await this.performSync(providers, consumers);

    return { 
      watchers,
      stop: () => {
        this.isRunning = false;
        if (this.interval) clearInterval(this.interval);
        watchers.forEach(w => w?.stop?.());
      }
    };
  }

  async handleStatusChange(providers, consumers, change) {
    console.log(`⚡ Real-time change detected from ${change.source}`);
    await this.performSync(providers, consumers, change.source);
  }

  async performSync(providers, consumers, triggerSource = null) {
    try {
      // Gather status from all providers
      const statusPromises = providers.map(async provider => {
        try {
          return await provider.getStatus();
        } catch (error) {
          console.warn(`Failed to get status from ${provider.constructor.name}:`, error.message);
          return {
            source: provider.constructor.name,
            error: error.message,
            timestamp: new Date().toISOString()
          };
        }
      });

      const allStatus = await Promise.all(statusPromises);

      // Update all consumers
      const updatePromises = consumers.map(async consumer => {
        try {
          await consumer.updateStatus(allStatus);
        } catch (error) {
          console.warn(`Failed to update consumer ${consumer.constructor.name}:`, error.message);
        }
      });

      await Promise.all(updatePromises);

      if (triggerSource) {
        console.log(`✅ Sync completed (triggered by ${triggerSource})`);
      } else {
        console.log('✅ Scheduled sync completed');
      }

    } catch (error) {
      console.error('Synchronization error:', error.message);
    }
  }
}

// Main Status Sync Daemon (Dependency Inversion)
class StatusSyncDaemon {
  constructor(options = {}) {
    this.projectRoot = options.projectRoot || process.cwd();
    this.providers = [];
    this.consumers = [];
    this.strategy = options.strategy || new RealTimeSynchronizationStrategy(
      options.syncInterval || 10000
    );
    this.isRunning = false;
  }

  addProvider(provider) {
    this.providers.push(provider);
    return this;
  }

  addConsumer(consumer) {
    this.consumers.push(consumer);
    return this;
  }

  async initialize() {
    // Initialize default providers
    this.addProvider(new CursorStatusProvider(this.projectRoot));
    this.addProvider(new ITermStatusProvider());
    this.addProvider(new EnterpriseStatusProvider(this.projectRoot));

    // Initialize default consumers
    this.addConsumer(new NotificationConsumer(
      path.join(this.projectRoot, 'claude_to_cursor_notification.json')
    ));
    this.addConsumer(new FileSystemConsumer(
      path.join(this.projectRoot, 'logs/status-sync')
    ));

    console.log(`🚀 Status Sync Daemon initialized with ${this.providers.length} providers and ${this.consumers.length} consumers`);
  }

  async start() {
    if (this.isRunning) {
      console.warn('Status Sync Daemon is already running');
      return;
    }

    console.log('🔄 Starting Status Sync Daemon...');
    this.isRunning = true;

    this.syncControl = await this.strategy.synchronize(this.providers, this.consumers);
    
    console.log('✅ Status Sync Daemon started successfully');
  }

  async stop() {
    if (!this.isRunning) {
      return;
    }

    console.log('🛑 Stopping Status Sync Daemon...');
    this.isRunning = false;

    if (this.syncControl?.stop) {
      this.syncControl.stop();
    }

    console.log('✅ Status Sync Daemon stopped');
  }

  async getStatus() {
    const providerStatus = await Promise.all(
      this.providers.map(async provider => {
        try {
          return await provider.getStatus();
        } catch (error) {
          return { 
            source: provider.constructor.name, 
            error: error.message,
            timestamp: new Date().toISOString()
          };
        }
      })
    );

    return {
      daemon_running: this.isRunning,
      providers: this.providers.length,
      consumers: this.consumers.length,
      last_sync: new Date().toISOString(),
      provider_status: providerStatus
    };
  }
}

// CLI Interface
if (require.main === module) {
  const args = process.argv.slice(2);
  const command = args[0] || 'start';

  async function main() {
    const daemon = new StatusSyncDaemon({
      projectRoot: process.env.PROJECT_ROOT || process.cwd(),
      syncInterval: parseInt(process.env.SYNC_INTERVAL) || 10000
    });

    await daemon.initialize();

    switch (command) {
      case 'start':
        await daemon.start();
        
        // Graceful shutdown
        process.on('SIGINT', async () => {
          await daemon.stop();
          process.exit(0);
        });

        // Keep process alive
        process.on('SIGUSR1', async () => {
          const status = await daemon.getStatus();
          console.log('Current Status:', JSON.stringify(status, null, 2));
        });

        break;

      case 'status':
        const status = await daemon.getStatus();
        console.log(JSON.stringify(status, null, 2));
        process.exit(0);
        break;

      case 'test':
        console.log('🧪 Running sync test...');
        await daemon.start();
        setTimeout(async () => {
          await daemon.stop();
          console.log('✅ Test completed');
          process.exit(0);
        }, 5000);
        break;

      default:
        console.error(`Unknown command: ${command}`);
        console.log('Available commands: start, status, test');
        process.exit(1);
    }
  }

  main().catch(error => {
    console.error('Status Sync Daemon error:', error.message);
    process.exit(1);
  });
}

module.exports = {
  StatusSyncDaemon,
  CursorStatusProvider,
  ITermStatusProvider,
  EnterpriseStatusProvider,
  NotificationConsumer,
  FileSystemConsumer,
  RealTimeSynchronizationStrategy
};