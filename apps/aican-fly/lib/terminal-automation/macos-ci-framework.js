/**
 * macOS CI/CD Terminal Automation Framework
 * Following Google, Microsoft, Meta best practices for 2024
 * CI/CD-compatible, modular terminal automation using Homebrew tools
 */

import EventEmitter from 'events';
import { spawn, exec } from 'child_process';
import { promisify } from 'util';
import { writeFileSync, readFileSync, existsSync, mkdirSync } from 'fs';
import { join, resolve } from 'path';

const execAsync = promisify(exec);

// Interface Segregation - Specific automation interfaces
class IBrewfileManager {
  async generateBrewfile(packages) {
    throw new Error('Method must be implemented');
  }
  
  async installFromBrewfile() {
    throw new Error('Method must be implemented');
  }
}

class ITerminalOrchestrator {
  async startTerminalSession(config) {
    throw new Error('Method must be implemented');
  }
  
  async executeInTerminal(terminalId, command) {
    throw new Error('Method must be implemented');
  }
}

// Single Responsibility - Base framework components
class BaseAutomationFramework extends EventEmitter {
  constructor(config = {}) {
    super();
    this.config = {
      projectRoot: config.projectRoot || process.cwd(),
      homebrewPrefix: config.homebrewPrefix || '/opt/homebrew',
      terminalSessions: new Map(),
      ...config
    };
    
    this.metrics = {
      sessionsCreated: 0,
      commandsExecuted: 0,
      errors: 0,
      uptime: Date.now()
    };
  }
}

// Open/Closed Principle - Extensible Homebrew management
export class HomebrewAutomationManager extends BaseAutomationFramework {
  constructor(config, dependencies = {}) {
    super(config);
    
    // Dependency Inversion
    this.logger = dependencies.logger || console;
    this.fileSystem = dependencies.fileSystem || { writeFileSync, readFileSync, existsSync };
    
    this.brewfileContent = {
      taps: [
        'homebrew/bundle',
        'homebrew/services',
        'microsoft/git',
        'github/gh'
      ],
      brews: [
        'git',
        'node',
        'pnpm',
        'gh',
        'jq',
        'curl',
        'wget',
        'tree',
        'htop',
        'mas',
        'chezmoi'
      ],
      casks: [
        'visual-studio-code',
        'docker',
        'github-desktop',
        'iterm2',
        'postman'
      ],
      mas: [
        '497799835' // Xcode
      ]
    };
  }

  // Generate enterprise-grade Brewfile following Google/Microsoft patterns
  async generateBrewfile(customPackages = {}) {
    try {
      const brewfile = this.createBrewfileContent(customPackages);
      const brewfilePath = join(this.config.projectRoot, 'Brewfile');
      
      this.fileSystem.writeFileSync(brewfilePath, brewfile);
      
      this.logger.log(`✅ Generated Brewfile: ${brewfilePath}`);
      this.emit('brewfile:generated', { path: brewfilePath, content: brewfile });
      
      return { success: true, path: brewfilePath };
      
    } catch (error) {
      this.metrics.errors++;
      this.logger.error(`❌ Failed to generate Brewfile:`, error);
      throw error;
    }
  }

  createBrewfileContent(customPackages) {
    const packages = this.mergePackages(customPackages);
    
    let content = '# macOS CI/CD Terminal Automation Framework Brewfile\n';
    content += '# Generated: ' + new Date().toISOString() + '\n\n';
    
    // Taps
    content += '# Homebrew Taps\n';
    packages.taps.forEach(tap => {
      content += `tap "${tap}"\n`;
    });
    content += '\n';
    
    // Brews (CLI tools)
    content += '# CLI Tools and Development Dependencies\n';
    packages.brews.forEach(brew => {
      content += `brew "${brew}"\n`;
    });
    content += '\n';
    
    // Casks (GUI applications)
    content += '# GUI Applications\n';
    packages.casks.forEach(cask => {
      content += `cask "${cask}"\n`;
    });
    content += '\n';
    
    // Mac App Store apps
    if (packages.mas && packages.mas.length > 0) {
      content += '# Mac App Store Applications\n';
      packages.mas.forEach(app => {
        content += `mas "${app.name || 'App'}", id: ${app.id || app}\n`;
      });
    }
    
    return content;
  }

  mergePackages(customPackages) {
    return {
      taps: [...this.brewfileContent.taps, ...(customPackages.taps || [])],
      brews: [...this.brewfileContent.brews, ...(customPackages.brews || [])],
      casks: [...this.brewfileContent.casks, ...(customPackages.casks || [])],
      mas: [...this.brewfileContent.mas, ...(customPackages.mas || [])]
    };
  }

  // Install packages from Brewfile with enterprise error handling
  async installFromBrewfile(options = {}) {
    try {
      const brewfilePath = options.path || join(this.config.projectRoot, 'Brewfile');
      
      if (!this.fileSystem.existsSync(brewfilePath)) {
        throw new Error(`Brewfile not found: ${brewfilePath}`);
      }

      this.logger.log(`🍺 Installing packages from Brewfile...`);
      
      // Execute brew bundle install with timeout and error handling
      const installCommand = `cd "${this.config.projectRoot}" && ${this.config.homebrewPrefix}/bin/brew bundle install --verbose`;
      
      const result = await this.executeWithTimeout(installCommand, {
        timeout: options.timeout || 600000, // 10 minutes default
        cwd: this.config.projectRoot
      });

      this.logger.log(`✅ Homebrew bundle installation completed`);
      this.emit('brewfile:installed', { result, brewfilePath });
      
      return { success: true, output: result.stdout, brewfilePath };
      
    } catch (error) {
      this.metrics.errors++;
      this.logger.error(`❌ Brewfile installation failed:`, error);
      throw error;
    }
  }

  // Verify Homebrew installation and environment
  async verifyHomebrewEnvironment() {
    try {
      const checks = await Promise.all([
        this.checkHomebrewInstallation(),
        this.checkXcodeCommandLineTools(),
        this.verifyBrewHealth()
      ]);

      const healthReport = {
        homebrew: checks[0],
        xcodeTools: checks[1],
        brewHealth: checks[2],
        overallHealth: checks.every(check => check.status === 'healthy')
      };

      this.logger.log(`🔍 Homebrew environment health: ${healthReport.overallHealth ? 'HEALTHY' : 'ISSUES DETECTED'}`);
      
      return healthReport;
      
    } catch (error) {
      this.logger.error(`❌ Environment verification failed:`, error);
      throw error;
    }
  }

  async checkHomebrewInstallation() {
    try {
      const { stdout } = await execAsync(`${this.config.homebrewPrefix}/bin/brew --version`);
      return {
        status: 'healthy',
        version: stdout.split('\n')[0],
        path: this.config.homebrewPrefix
      };
    } catch (error) {
      return {
        status: 'unhealthy',
        error: error.message,
        recommendation: 'Install Homebrew: /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
      };
    }
  }

  async checkXcodeCommandLineTools() {
    try {
      const { stdout } = await execAsync('xcode-select -p');
      return {
        status: 'healthy',
        path: stdout.trim()
      };
    } catch (error) {
      return {
        status: 'unhealthy',
        error: error.message,
        recommendation: 'Install Xcode Command Line Tools: xcode-select --install'
      };
    }
  }

  async verifyBrewHealth() {
    try {
      const { stdout } = await execAsync(`${this.config.homebrewPrefix}/bin/brew doctor`);
      return {
        status: stdout.includes('ready to brew') ? 'healthy' : 'warning',
        output: stdout
      };
    } catch (error) {
      return {
        status: 'unhealthy',
        error: error.message
      };
    }
  }

  async executeWithTimeout(command, options = {}) {
    return new Promise((resolve, reject) => {
      const timeout = options.timeout || 30000;
      let timedOut = false;

      const child = spawn('bash', ['-c', command], {
        cwd: options.cwd || this.config.projectRoot,
        stdio: ['pipe', 'pipe', 'pipe']
      });

      let stdout = '';
      let stderr = '';

      child.stdout.on('data', (data) => {
        stdout += data.toString();
      });

      child.stderr.on('data', (data) => {
        stderr += data.toString();
      });

      const timer = setTimeout(() => {
        timedOut = true;
        child.kill('SIGKILL');
        reject(new Error(`Command timed out after ${timeout}ms: ${command}`));
      }, timeout);

      child.on('close', (code) => {
        clearTimeout(timer);
        if (timedOut) return;

        if (code === 0) {
          resolve({ stdout, stderr, code });
        } else {
          reject(new Error(`Command failed with code ${code}: ${command}\nSTDERR: ${stderr}`));
        }
      });

      child.on('error', (error) => {
        clearTimeout(timer);
        if (!timedOut) reject(error);
      });
    });
  }
}

// Terminal Orchestration for CI/CD workflows
export class TerminalOrchestrator extends BaseAutomationFramework {
  constructor(config, dependencies = {}) {
    super(config);
    
    this.logger = dependencies.logger || console;
    this.homebrewManager = dependencies.homebrewManager || null;
    
    this.terminalTemplates = {
      development: {
        name: 'Development Terminal',
        commands: [
          'cd #{projectRoot}',
          'export NODE_ENV=development',
          'export TERM=xterm-256color'
        ]
      },
      testing: {
        name: 'Testing Terminal', 
        commands: [
          'cd #{projectRoot}',
          'export NODE_ENV=test',
          'export CI=true'
        ]
      },
      deployment: {
        name: 'Deployment Terminal',
        commands: [
          'cd #{projectRoot}',
          'export NODE_ENV=production',
          'export DEPLOYMENT=true'
        ]
      }
    };
  }

  // Create managed terminal session following Meta/Google patterns
  async createTerminalSession(sessionConfig) {
    try {
      const sessionId = sessionConfig.id || `session-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
      
      const session = {
        id: sessionId,
        type: sessionConfig.type || 'development',
        status: 'initializing',
        created: new Date().toISOString(),
        commands: [],
        process: null,
        config: sessionConfig
      };

      // Initialize terminal with template commands
      const template = this.terminalTemplates[session.type] || this.terminalTemplates.development;
      const initCommands = this.processTemplateCommands(template.commands, sessionConfig);
      
      session.process = await this.spawnTerminalProcess(sessionId, initCommands);
      session.status = 'ready';
      
      this.config.terminalSessions.set(sessionId, session);
      this.metrics.sessionsCreated++;
      
      this.logger.log(`✅ Terminal session created: ${sessionId} (${session.type})`);
      this.emit('terminal:created', session);
      
      return session;
      
    } catch (error) {
      this.metrics.errors++;
      this.logger.error(`❌ Failed to create terminal session:`, error);
      throw error;
    }
  }

  processTemplateCommands(commands, config) {
    return commands.map(cmd => {
      return cmd
        .replace(/#{projectRoot}/g, config.projectRoot || this.config.projectRoot)
        .replace(/#{nodeEnv}/g, config.nodeEnv || 'development');
    });
  }

  async spawnTerminalProcess(sessionId, initCommands) {
    const shellScript = initCommands.join(' && ');
    
    return spawn('bash', ['-c', shellScript], {
      stdio: ['pipe', 'pipe', 'pipe'],
      cwd: this.config.projectRoot,
      env: {
        ...process.env,
        TERMINAL_SESSION_ID: sessionId
      }
    });
  }

  // Execute command in specific terminal session
  async executeInTerminal(terminalId, command, options = {}) {
    try {
      const session = this.config.terminalSessions.get(terminalId);
      if (!session) {
        throw new Error(`Terminal session not found: ${terminalId}`);
      }

      const execution = {
        command,
        timestamp: new Date().toISOString(),
        timeout: options.timeout || 30000
      };

      this.logger.log(`🔧 Executing in ${terminalId}: ${command}`);
      
      const result = await this.executeWithTimeout(command, {
        cwd: this.config.projectRoot,
        timeout: execution.timeout
      });

      execution.result = result;
      execution.status = 'completed';
      
      session.commands.push(execution);
      this.metrics.commandsExecuted++;
      
      this.emit('command:executed', { terminalId, execution });
      
      return execution;
      
    } catch (error) {
      this.metrics.errors++;
      this.logger.error(`❌ Command execution failed in ${terminalId}:`, error);
      throw error;
    }
  }

  // Coordinate multiple terminals for CI/CD workflows
  async orchestrateWorkflow(workflowConfig) {
    try {
      const workflow = {
        id: workflowConfig.id || `workflow-${Date.now()}`,
        name: workflowConfig.name || 'Unnamed Workflow',
        phases: workflowConfig.phases || [],
        results: [],
        status: 'running',
        startTime: new Date().toISOString()
      };

      this.logger.log(`🚀 Starting workflow: ${workflow.name}`);
      
      // Execute phases sequentially or in parallel based on config
      for (const phase of workflow.phases) {
        const phaseResult = await this.executeWorkflowPhase(phase, workflow);
        workflow.results.push(phaseResult);
        
        if (phaseResult.status === 'failed' && phase.failFast !== false) {
          workflow.status = 'failed';
          break;
        }
      }

      workflow.status = workflow.status === 'running' ? 'completed' : workflow.status;
      workflow.endTime = new Date().toISOString();
      workflow.duration = Date.parse(workflow.endTime) - Date.parse(workflow.startTime);

      this.logger.log(`✅ Workflow ${workflow.status}: ${workflow.name} (${workflow.duration}ms)`);
      this.emit('workflow:completed', workflow);
      
      return workflow;
      
    } catch (error) {
      this.logger.error(`❌ Workflow orchestration failed:`, error);
      throw error;
    }
  }

  async executeWorkflowPhase(phase, workflow) {
    const phaseResult = {
      name: phase.name,
      type: phase.type || 'sequential',
      startTime: new Date().toISOString(),
      commands: [],
      status: 'running'
    };

    try {
      if (phase.type === 'parallel') {
        // Execute commands in parallel across terminals
        const commandPromises = phase.commands.map(async (cmd) => {
          const terminalSession = await this.createTerminalSession({
            type: cmd.terminalType || 'development',
            projectRoot: this.config.projectRoot
          });
          
          return this.executeInTerminal(terminalSession.id, cmd.command, cmd.options);
        });

        phaseResult.commands = await Promise.all(commandPromises);
      } else {
        // Execute commands sequentially
        for (const cmd of phase.commands) {
          const terminalSession = await this.createTerminalSession({
            type: cmd.terminalType || 'development',
            projectRoot: this.config.projectRoot
          });
          
          const execution = await this.executeInTerminal(terminalSession.id, cmd.command, cmd.options);
          phaseResult.commands.push(execution);
        }
      }

      phaseResult.status = 'completed';
      
    } catch (error) {
      phaseResult.status = 'failed';
      phaseResult.error = error.message;
    }

    phaseResult.endTime = new Date().toISOString();
    phaseResult.duration = Date.parse(phaseResult.endTime) - Date.parse(phaseResult.startTime);

    return phaseResult;
  }

  async executeWithTimeout(command, options = {}) {
    return new Promise((resolve, reject) => {
      const timeout = options.timeout || 30000;
      let timedOut = false;

      const child = spawn('bash', ['-c', command], {
        cwd: options.cwd || this.config.projectRoot,
        stdio: ['pipe', 'pipe', 'pipe']
      });

      let stdout = '';
      let stderr = '';

      child.stdout.on('data', (data) => {
        stdout += data.toString();
      });

      child.stderr.on('data', (data) => {
        stderr += data.toString();
      });

      const timer = setTimeout(() => {
        timedOut = true;
        child.kill('SIGKILL');
        reject(new Error(`Command timed out after ${timeout}ms: ${command}`));
      }, timeout);

      child.on('close', (code) => {
        clearTimeout(timer);
        if (timedOut) return;

        if (code === 0) {
          resolve({ stdout, stderr, code });
        } else {
          reject(new Error(`Command failed with code ${code}: ${command}\nSTDERR: ${stderr}`));
        }
      });

      child.on('error', (error) => {
        clearTimeout(timer);
        if (!timedOut) reject(error);
      });
    });
  }

  // Get terminal session metrics
  async getTerminalMetrics() {
    const sessions = Array.from(this.config.terminalSessions.values());
    
    return {
      ...this.metrics,
      uptime: Date.now() - this.metrics.uptime,
      activeSessions: sessions.filter(s => s.status === 'ready').length,
      totalSessions: sessions.length,
      sessionTypes: sessions.reduce((acc, session) => {
        acc[session.type] = (acc[session.type] || 0) + 1;
        return acc;
      }, {})
    };
  }

  // Cleanup terminal sessions
  async cleanupSessions() {
    for (const [sessionId, session] of this.config.terminalSessions) {
      if (session.process && !session.process.killed) {
        session.process.kill('SIGTERM');
      }
    }
    
    this.config.terminalSessions.clear();
    this.logger.log('✅ All terminal sessions cleaned up');
  }
}

// Factory pattern for creating automation framework instances
export class MacOSAutomationFactory {
  static createFramework(type, config = {}, dependencies = {}) {
    switch (type) {
      case 'homebrew':
        return new HomebrewAutomationManager(config, dependencies);
      case 'terminal':
        return new TerminalOrchestrator(config, dependencies);
      case 'full':
        const homebrewManager = new HomebrewAutomationManager(config, dependencies);
        const terminalOrchestrator = new TerminalOrchestrator(config, {
          ...dependencies,
          homebrewManager
        });
        
        return {
          homebrew: homebrewManager,
          terminal: terminalOrchestrator,
          
          async initialize() {
            await homebrewManager.verifyHomebrewEnvironment();
            return { homebrew: 'ready', terminal: 'ready' };
          },
          
          async cleanup() {
            await terminalOrchestrator.cleanupSessions();
          }
        };
      default:
        throw new Error(`Unknown framework type: ${type}`);
    }
  }
}

// Export interfaces for dependency injection
export { IBrewfileManager, ITerminalOrchestrator };