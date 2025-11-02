/**
 * TodoWrite Integration for All Terminals
 * Integrates Claude Code's TodoWrite tool into all terminal and coding environments
 * Provides structured task management with states (pending/in_progress/completed)
 * Following patterns from Google, AWS, Microsoft, Salesforce
 */

import { EventEmitter } from 'events';
import * as fs from 'fs/promises';
import * as path from 'path';

export interface TodoWriteTask {
  content: string;
  status: 'pending' | 'in_progress' | 'completed' | 'blocked';
  activeForm: string;
  priority: 'low' | 'medium' | 'high' | 'critical';
  assignee?: string;
  terminal?: string;
  project?: string;
  estimatedHours?: number;
  actualHours?: number;
  tags?: string[];
  createdAt: Date;
  updatedAt: Date;
  dependencies?: string[];
}

export interface TodoWriteSession {
  sessionId: string;
  terminalType: 'claude-code' | 's2' | 'collaboration' | 'dev' | 'test' | 'deploy';
  todos: TodoWriteTask[];
  project: string;
  user: string;
  startTime: Date;
  lastActivity: Date;
}

export class TodoWriteIntegration extends EventEmitter {
  private sessions: Map<string, TodoWriteSession> = new Map();
  private globalTodos: TodoWriteTask[] = [];
  private todoStorage: string;
  private autoSaveInterval?: NodeJS.Timeout;

  constructor(storageDir: string = '/Users/nguythe/.aican/todowrite') {
    super();
    this.todoStorage = storageDir;
    this.initializeStorage();
    this.startAutoSave();
    console.log('📋 TodoWrite Integration initialized for all terminals');
  }

  /**
   * Initialize TodoWrite session for terminal startup
   * This method should be called at the start of every terminal/coding session
   */
  async initializeSession(options: {
    sessionId: string;
    terminalType: 'claude-code' | 's2' | 'collaboration' | 'dev' | 'test' | 'deploy';
    project?: string;
    user?: string;
    initialTodos?: Partial<TodoWriteTask>[];
  }): Promise<TodoWriteSession> {
    const session: TodoWriteSession = {
      sessionId: options.sessionId,
      terminalType: options.terminalType,
      project: options.project || this.getCurrentProject(),
      user: options.user || process.env.USER || 'unknown',
      todos: [],
      startTime: new Date(),
      lastActivity: new Date()
    };

    // Load existing todos for this session/project
    const existingTodos = await this.loadTodosForProject(session.project);
    session.todos = existingTodos.filter(todo => 
      todo.terminal === options.sessionId || 
      todo.status === 'pending' || 
      todo.assignee === session.user
    );

    // Add initial todos if provided
    if (options.initialTodos && options.initialTodos.length > 0) {
      for (const todoData of options.initialTodos) {
        const todo = await this.createTodo({
          ...todoData,
          terminal: options.sessionId,
          project: session.project,
          assignee: session.user
        }, session);
        session.todos.push(todo);
      }
    }

    // Store session
    this.sessions.set(options.sessionId, session);

    // Display startup todos
    await this.displayStartupTodos(session);

    // Emit session started event
    this.emit('session:started', session);

    console.log(`📋 TodoWrite session initialized: ${options.terminalType} (${session.todos.length} todos)`);
    return session;
  }

  /**
   * Create new todo with TodoWrite structure
   */
  async createTodo(todoData: Partial<TodoWriteTask>, session?: TodoWriteSession): Promise<TodoWriteTask> {
    const todo: TodoWriteTask = {
      content: todoData.content || 'New todo',
      status: todoData.status || 'pending',
      activeForm: todoData.activeForm || todoData.content || 'Working on new todo',
      priority: todoData.priority || 'medium',
      assignee: todoData.assignee || session?.user || 'system',
      terminal: todoData.terminal || session?.sessionId,
      project: todoData.project || session?.project || 'default',
      estimatedHours: todoData.estimatedHours,
      actualHours: todoData.actualHours,
      tags: todoData.tags || ['created-by-todowrite'],
      createdAt: new Date(),
      updatedAt: new Date(),
      dependencies: todoData.dependencies || []
    };

    // Add to global todos
    this.globalTodos.push(todo);

    // Add to session if provided
    if (session) {
      session.todos.push(todo);
      session.lastActivity = new Date();
    }

    // Emit created event
    this.emit('todo:created', todo);

    console.log(`📝 Todo created: ${todo.content} (${todo.priority} priority)`);
    return todo;
  }

  /**
   * Update todo status using TodoWrite pattern
   */
  async updateTodoStatus(
    todoContent: string, 
    newStatus: TodoWriteTask['status'], 
    sessionId?: string,
    actualHours?: number
  ): Promise<TodoWriteTask | null> {
    // Find todo by content
    let todo = this.globalTodos.find(t => t.content === todoContent);
    
    if (!todo && sessionId) {
      const session = this.sessions.get(sessionId);
      todo = session?.todos.find(t => t.content === todoContent);
    }

    if (!todo) {
      console.warn(`⚠️  Todo not found: ${todoContent}`);
      return null;
    }

    const oldStatus = todo.status;
    todo.status = newStatus;
    todo.updatedAt = new Date();

    // Update active form based on status
    switch (newStatus) {
      case 'in_progress':
        todo.activeForm = `Working on: ${todo.content}`;
        break;
      case 'completed':
        todo.activeForm = `Completed: ${todo.content}`;
        if (actualHours) todo.actualHours = actualHours;
        break;
      case 'blocked':
        todo.activeForm = `Blocked: ${todo.content}`;
        break;
      default:
        todo.activeForm = todo.content;
    }

    // Update session activity
    if (sessionId) {
      const session = this.sessions.get(sessionId);
      if (session) {
        session.lastActivity = new Date();
      }
    }

    // Emit updated event
    this.emit('todo:updated', todo, oldStatus);

    const statusEmoji = {
      pending: '⏳',
      in_progress: '⚡',
      completed: '✅',
      blocked: '🚫'
    }[newStatus];

    console.log(`${statusEmoji} Todo updated: ${todo.content} → ${newStatus}`);
    return todo;
  }

  /**
   * Display todos in TodoWrite format for terminal startup
   */
  async displayStartupTodos(session: TodoWriteSession): Promise<void> {
    console.log('\n📋 TODOWRITE SESSION DASHBOARD');
    console.log('=' .repeat(60));
    console.log(`🖥️  Terminal: ${session.terminalType} | Project: ${session.project}`);
    console.log(`👤 User: ${session.user} | Session: ${session.sessionId.split('-').pop()?.substr(0, 8)}`);

    if (session.todos.length === 0) {
      console.log('\n📭 No todos for this session. Create one to get started!');
      console.log('💡 Use: todowrite.create("task description")');
      return;
    }

    // Group todos by status
    const todosByStatus = session.todos.reduce((groups, todo) => {
      if (!groups[todo.status]) groups[todo.status] = [];
      groups[todo.status].push(todo);
      return groups;
    }, {} as Record<string, TodoWriteTask[]>);

    // Display statistics
    const stats = {
      total: session.todos.length,
      pending: todosByStatus.pending?.length || 0,
      in_progress: todosByStatus.in_progress?.length || 0,
      completed: todosByStatus.completed?.length || 0,
      blocked: todosByStatus.blocked?.length || 0
    };

    console.log(`\n📊 Stats: ${stats.total} total | ${stats.pending} pending | ${stats.in_progress} active | ${stats.completed} done | ${stats.blocked} blocked`);

    // Display todos by status with TodoWrite format
    const statusOrder: TodoWriteTask['status'][] = ['in_progress', 'pending', 'blocked', 'completed'];
    const statusEmojis = {
      pending: '⏳',
      in_progress: '⚡',
      completed: '✅',
      blocked: '🚫'
    };

    for (const status of statusOrder) {
      if (!todosByStatus[status] || todosByStatus[status].length === 0) continue;

      console.log(`\n${statusEmojis[status]} ${status.toUpperCase().replace('_', ' ')} (${todosByStatus[status].length})`);
      
      todosByStatus[status].forEach((todo, index) => {
        const priorityEmoji = {
          low: '🔵',
          medium: '🟡', 
          high: '🟠',
          critical: '🔴'
        }[todo.priority];

        const timeInfo = todo.actualHours ? ` (${todo.actualHours}h)` : 
                        todo.estimatedHours ? ` (~${todo.estimatedHours}h)` : '';
        
        console.log(`   ${index + 1}. ${priorityEmoji} ${todo.content}${timeInfo}`);
        console.log(`      Active: ${todo.activeForm}`);
        
        if (todo.dependencies && todo.dependencies.length > 0) {
          console.log(`      Depends on: ${todo.dependencies.join(', ')}`);
        }
        
        if (todo.tags && todo.tags.length > 0 && !todo.tags.includes('created-by-todowrite')) {
          console.log(`      Tags: ${todo.tags.join(', ')}`);
        }
      });
    }

    // Show completion rate
    const completionRate = stats.total > 0 ? Math.round((stats.completed / stats.total) * 100) : 0;
    console.log(`\n📈 Completion Rate: ${completionRate}% (${stats.completed}/${stats.total})`);

    // Show recent activity
    const recentTodos = session.todos
      .filter(todo => {
        const hourAgo = new Date(Date.now() - 3600000);
        return todo.updatedAt > hourAgo;
      })
      .slice(0, 3);

    if (recentTodos.length > 0) {
      console.log('\n🕒 Recent Activity:');
      recentTodos.forEach(todo => {
        const timeAgo = Math.round((Date.now() - todo.updatedAt.getTime()) / 60000);
        console.log(`   • ${todo.content} (${timeAgo}m ago)`);
      });
    }

    console.log('\n💡 TodoWrite Commands:');
    console.log('   todowrite.create("task")     Create new todo');
    console.log('   todowrite.start("task")      Mark todo as in_progress');
    console.log('   todowrite.complete("task")   Mark todo as completed');
    console.log('   todowrite.list()             Show all todos');
    console.log('   todowrite.stats()            Show detailed statistics');
    console.log('');
  }

  /**
   * Get TodoWrite compatible list for Claude Code integration
   */
  getTodoWriteList(sessionId?: string): Array<{content: string, status: string, activeForm: string}> {
    let todos = this.globalTodos;
    
    if (sessionId) {
      const session = this.sessions.get(sessionId);
      todos = session?.todos || [];
    }

    return todos.map(todo => ({
      content: todo.content,
      status: todo.status,
      activeForm: todo.activeForm
    }));
  }

  /**
   * Create terminal-specific TodoWrite commands
   */
  createTerminalCommands(sessionId: string): Record<string, Function> {
    const session = this.sessions.get(sessionId);
    if (!session) throw new Error(`Session not found: ${sessionId}`);

    return {
      create: async (content: string, priority: 'low' | 'medium' | 'high' | 'critical' = 'medium') => {
        const todo = await this.createTodo({ content, priority }, session);
        console.log(`✅ Todo created: ${todo.content}`);
        return todo;
      },

      start: async (content: string) => {
        const todo = await this.updateTodoStatus(content, 'in_progress', sessionId);
        if (todo) {
          console.log(`⚡ Started: ${todo.content}`);
        }
        return todo;
      },

      complete: async (content: string, hours?: number) => {
        const todo = await this.updateTodoStatus(content, 'completed', sessionId, hours);
        if (todo) {
          console.log(`🎉 Completed: ${todo.content}${hours ? ` (${hours}h)` : ''}`);
        }
        return todo;
      },

      block: async (content: string, reason?: string) => {
        const todo = await this.updateTodoStatus(content, 'blocked', sessionId);
        if (todo && reason) {
          todo.tags = [...(todo.tags || []), `blocked:${reason}`];
          console.log(`🚫 Blocked: ${todo.content} - ${reason}`);
        }
        return todo;
      },

      list: () => {
        this.displayStartupTodos(session);
      },

      stats: () => {
        this.displayDetailedStats(session);
      }
    };
  }

  /**
   * Auto-startup integration for different terminal types
   */
  static async autoInitialize(terminalType: 'claude-code' | 's2' | 'collaboration' | 'dev' | 'test' | 'deploy'): Promise<TodoWriteIntegration> {
    const integration = new TodoWriteIntegration();
    
    const sessionId = `${terminalType}-${process.env.USER || 'user'}-${Date.now()}`;
    const session = await integration.initializeSession({
      sessionId,
      terminalType,
      project: process.cwd().split('/').pop() || 'default'
    });

    // Auto-create initial todos based on terminal type
    const initialTodos = integration.getInitialTodosForTerminalType(terminalType);
    for (const todoData of initialTodos) {
      await integration.createTodo(todoData, session);
    }

    // Add global commands to environment
    const commands = integration.createTerminalCommands(sessionId);
    (global as any).todowrite = commands;

    console.log(`🚀 TodoWrite auto-initialized for ${terminalType} terminal`);
    return integration;
  }

  /**
   * Get initial todos based on terminal type
   */
  private getInitialTodosForTerminalType(terminalType: string): Partial<TodoWriteTask>[] {
    const baseTodos = [
      {
        content: `Initialize ${terminalType} development environment`,
        status: 'in_progress' as const,
        priority: 'high' as const,
        tags: ['initialization', terminalType]
      }
    ];

    switch (terminalType) {
      case 'claude-code':
        return [
          ...baseTodos,
          {
            content: 'Review existing codebase and understand architecture',
            status: 'pending' as const,
            priority: 'high' as const,
            tags: ['code-review', 'architecture']
          },
          {
            content: 'Set up development workflow and tooling',
            status: 'pending' as const,
            priority: 'medium' as const,
            tags: ['workflow', 'tooling']
          }
        ];

      case 's2':
        return [
          ...baseTodos,
          {
            content: 'Connect to collaboration hub and sync todos',
            status: 'pending' as const,
            priority: 'high' as const,
            tags: ['collaboration', 'sync']
          }
        ];

      case 'test':
        return [
          ...baseTodos,
          {
            content: 'Set up test environment and run initial test suite',
            status: 'pending' as const,
            priority: 'high' as const,
            tags: ['testing', 'setup']
          }
        ];

      case 'deploy':
        return [
          ...baseTodos,
          {
            content: 'Verify deployment configuration and credentials',
            status: 'pending' as const,
            priority: 'critical' as const,
            tags: ['deployment', 'configuration']
          }
        ];

      default:
        return baseTodos;
    }
  }

  /**
   * Storage and persistence methods
   */
  private async initializeStorage(): Promise<void> {
    try {
      await fs.mkdir(this.todoStorage, { recursive: true });
      await this.loadGlobalTodos();
    } catch (error) {
      console.warn('TodoWrite: Failed to initialize storage:', error);
    }
  }

  private async loadGlobalTodos(): Promise<void> {
    try {
      const globalFile = path.join(this.todoStorage, 'global-todos.json');
      const data = await fs.readFile(globalFile, 'utf-8');
      this.globalTodos = JSON.parse(data);
    } catch (error) {
      // File doesn't exist or is invalid, start with empty array
      this.globalTodos = [];
    }
  }

  private async saveGlobalTodos(): Promise<void> {
    try {
      const globalFile = path.join(this.todoStorage, 'global-todos.json');
      await fs.writeFile(globalFile, JSON.stringify(this.globalTodos, null, 2));
    } catch (error) {
      console.warn('TodoWrite: Failed to save todos:', error);
    }
  }

  private async loadTodosForProject(project: string): Promise<TodoWriteTask[]> {
    try {
      const projectFile = path.join(this.todoStorage, `${project}-todos.json`);
      const data = await fs.readFile(projectFile, 'utf-8');
      return JSON.parse(data);
    } catch (error) {
      return [];
    }
  }

  private startAutoSave(): void {
    this.autoSaveInterval = setInterval(() => {
      this.saveGlobalTodos();
    }, 30000); // Save every 30 seconds
  }

  private getCurrentProject(): string {
    return process.cwd().split('/').pop() || 'default';
  }

  private displayDetailedStats(session: TodoWriteSession): void {
    const todos = session.todos;
    console.log('\n📊 DETAILED TODO STATISTICS');
    console.log('=' .repeat(50));
    console.log(`Session: ${session.sessionId}`);
    console.log(`Project: ${session.project}`);
    console.log(`Duration: ${Math.round((Date.now() - session.startTime.getTime()) / 60000)} minutes`);
    console.log(`Total todos: ${todos.length}`);
    
    if (todos.length > 0) {
      const totalHours = todos.reduce((sum, t) => sum + (t.actualHours || 0), 0);
      const avgHours = totalHours / todos.filter(t => t.actualHours).length || 0;
      
      console.log(`Total hours tracked: ${totalHours.toFixed(1)}h`);
      console.log(`Average completion time: ${avgHours.toFixed(1)}h`);
      
      const priorityBreakdown = todos.reduce((acc, todo) => {
        acc[todo.priority] = (acc[todo.priority] || 0) + 1;
        return acc;
      }, {} as Record<string, number>);
      
      console.log('\nPriority breakdown:');
      Object.entries(priorityBreakdown).forEach(([priority, count]) => {
        console.log(`  ${priority}: ${count}`);
      });
    }
  }

  /**
   * Cleanup method
   */
  async shutdown(): Promise<void> {
    if (this.autoSaveInterval) {
      clearInterval(this.autoSaveInterval);
    }
    await this.saveGlobalTodos();
    console.log('📋 TodoWrite Integration shutdown complete');
  }
}

// Export singleton for global use
export const todoWriteIntegration = new TodoWriteIntegration();

// Auto-initialize function for terminal startup
export async function initializeTodoWriteForTerminal(
  terminalType: 'claude-code' | 's2' | 'collaboration' | 'dev' | 'test' | 'deploy'
): Promise<void> {
  await TodoWriteIntegration.autoInitialize(terminalType);
  console.log(`✅ TodoWrite integration active for ${terminalType} terminal`);
}