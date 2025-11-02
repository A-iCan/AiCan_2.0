/**
 * Universal Terminal Task Management System
 * Implements structured todo tracking across all terminals and agents
 * Following enterprise patterns from Google, AWS, Microsoft, Salesforce
 */

import { EventEmitter } from 'events';
import * as fs from 'fs/promises';
import * as path from 'path';

export interface TodoItem {
  id: string;
  content: string;
  status: 'pending' | 'in_progress' | 'completed' | 'blocked' | 'cancelled';
  activeForm: string;
  priority: 'low' | 'medium' | 'high' | 'critical';
  assignee?: string;
  terminal?: string;
  project?: string;
  dependencies?: string[];
  createdAt: Date;
  updatedAt: Date;
  estimatedHours?: number;
  actualHours?: number;
  tags?: string[];
}

export interface TodoProject {
  id: string;
  name: string;
  description: string;
  status: 'active' | 'completed' | 'archived';
  todos: TodoItem[];
  createdAt: Date;
  updatedAt: Date;
}

export class UniversalTodoSystem extends EventEmitter {
  private todosDir: string;
  private projectsFile: string;
  private globalTodosFile: string;

  constructor(baseDir: string = '/Users/nguythe/.aican/todos') {
    super();
    this.todosDir = baseDir;
    this.projectsFile = path.join(baseDir, 'projects.json');
    this.globalTodosFile = path.join(baseDir, 'global-todos.json');
    this.ensureDirectories();
  }

  private async ensureDirectories(): Promise<void> {
    try {
      await fs.mkdir(this.todosDir, { recursive: true });
    } catch (error) {
      console.warn('Failed to create todos directory:', error);
    }
  }

  /**
   * Create new todo item with structured tracking
   */
  async createTodo(todo: Partial<TodoItem>): Promise<TodoItem> {
    const todoItem: TodoItem = {
      id: todo.id || this.generateId(),
      content: todo.content || '',
      status: todo.status || 'pending',
      activeForm: todo.activeForm || todo.content || '',
      priority: todo.priority || 'medium',
      assignee: todo.assignee || 'system',
      terminal: todo.terminal || process.env.TERMINAL_SESSION || 'default',
      project: todo.project || 'default',
      dependencies: todo.dependencies || [],
      createdAt: new Date(),
      updatedAt: new Date(),
      estimatedHours: todo.estimatedHours,
      actualHours: todo.actualHours,
      tags: todo.tags || []
    };

    await this.saveTodo(todoItem);
    this.emit('todo:created', todoItem);
    
    console.log(`📝 Todo Created: ${todoItem.content}`);
    console.log(`   Status: ${todoItem.status} | Priority: ${todoItem.priority} | Terminal: ${todoItem.terminal}`);
    
    return todoItem;
  }

  /**
   * Update todo status with automatic progress tracking
   */
  async updateTodoStatus(id: string, status: TodoItem['status'], actualHours?: number): Promise<TodoItem | null> {
    const todo = await this.getTodo(id);
    if (!todo) return null;

    const oldStatus = todo.status;
    todo.status = status;
    todo.updatedAt = new Date();
    
    if (actualHours !== undefined) {
      todo.actualHours = actualHours;
    }

    // Auto-track time for in_progress items
    if (status === 'in_progress' && oldStatus !== 'in_progress') {
      (todo as any).startedAt = new Date();
      console.log(`⚡ Started: ${todo.content}`);
    }
    
    if (status === 'completed' && oldStatus === 'in_progress') {
      const startedAt = (todo as any).startedAt;
      if (startedAt) {
        const duration = (Date.now() - new Date(startedAt).getTime()) / (1000 * 60 * 60); // hours
        todo.actualHours = Math.round(duration * 100) / 100;
        console.log(`✅ Completed: ${todo.content} (${todo.actualHours}h)`);
      }
    }

    await this.saveTodo(todo);
    this.emit('todo:updated', todo, oldStatus);
    
    return todo;
  }

  /**
   * Get all todos for current terminal session
   */
  async getTerminalTodos(terminal?: string): Promise<TodoItem[]> {
    const currentTerminal = terminal || process.env.TERMINAL_SESSION || 'default';
    const allTodos = await this.getAllTodos();
    
    return allTodos.filter(todo => todo.terminal === currentTerminal);
  }

  /**
   * Get todos by project
   */
  async getProjectTodos(projectId: string): Promise<TodoItem[]> {
    const allTodos = await this.getAllTodos();
    return allTodos.filter(todo => todo.project === projectId);
  }

  /**
   * Display formatted todo list for terminal
   */
  async displayTodos(filter?: {
    status?: TodoItem['status'];
    priority?: TodoItem['priority'];
    project?: string;
    terminal?: string;
    assignee?: string;
  }): Promise<void> {
    const todos = await this.getAllTodos();
    let filteredTodos = todos;

    if (filter) {
      filteredTodos = todos.filter(todo => {
        return (!filter.status || todo.status === filter.status) &&
               (!filter.priority || todo.priority === filter.priority) &&
               (!filter.project || todo.project === filter.project) &&
               (!filter.terminal || todo.terminal === filter.terminal) &&
               (!filter.assignee || todo.assignee === filter.assignee);
      });
    }

    // Group by status
    const byStatus = filteredTodos.reduce((acc, todo) => {
      if (!acc[todo.status]) acc[todo.status] = [];
      acc[todo.status].push(todo);
      return acc;
    }, {} as Record<string, TodoItem[]>);

    console.log('\n📋 UNIVERSAL TODO SYSTEM DASHBOARD');
    console.log('=' .repeat(60));

    // Display statistics
    const stats = {
      total: filteredTodos.length,
      pending: byStatus.pending?.length || 0,
      in_progress: byStatus.in_progress?.length || 0,
      completed: byStatus.completed?.length || 0,
      blocked: byStatus.blocked?.length || 0
    };

    console.log(`📊 Stats: ${stats.total} total | ${stats.pending} pending | ${stats.in_progress} active | ${stats.completed} done | ${stats.blocked} blocked\n`);

    // Display todos by status
    const statusOrder: TodoItem['status'][] = ['in_progress', 'pending', 'blocked', 'completed'];
    const statusEmojis = {
      pending: '⏳',
      in_progress: '⚡',
      completed: '✅',
      blocked: '🚫',
      cancelled: '❌'
    };

    for (const status of statusOrder) {
      if (!byStatus[status] || byStatus[status].length === 0) continue;

      console.log(`${statusEmojis[status]} ${status.toUpperCase().replace('_', ' ')} (${byStatus[status].length})`);
      
      byStatus[status].forEach((todo, index) => {
        const priorityEmoji = {
          low: '🔵',
          medium: '🟡', 
          high: '🟠',
          critical: '🔴'
        }[todo.priority];

        const timeInfo = todo.actualHours ? ` (${todo.actualHours}h)` : 
                        todo.estimatedHours ? ` (~${todo.estimatedHours}h)` : '';
        
        console.log(`   ${index + 1}. ${priorityEmoji} ${todo.content}${timeInfo}`);
        
        if (todo.dependencies && todo.dependencies.length > 0) {
          console.log(`      Dependencies: ${todo.dependencies.join(', ')}`);
        }
        
        if (todo.tags && todo.tags.length > 0) {
          console.log(`      Tags: ${todo.tags.join(', ')}`);
        }
      });
      
      console.log();
    }

    // Display project breakdown
    const projects = [...new Set(filteredTodos.map(t => t.project))];
    if (projects.length > 1) {
      console.log('🏗️  PROJECT BREAKDOWN:');
      projects.forEach(project => {
        const projectTodos = filteredTodos.filter(t => t.project === project);
        const completedCount = projectTodos.filter(t => t.status === 'completed').length;
        const totalCount = projectTodos.length;
        const percentage = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;
        
        console.log(`   ${project}: ${completedCount}/${totalCount} (${percentage}%)`);
      });
      console.log();
    }
  }

  /**
   * Save todo to persistent storage
   */
  private async saveTodo(todo: TodoItem): Promise<void> {
    const todoFile = path.join(this.todosDir, `${todo.id}.json`);
    try {
      await fs.writeFile(todoFile, JSON.stringify(todo, null, 2));
    } catch (error) {
      console.error('Failed to save todo:', error);
    }
  }

  /**
   * Get single todo by ID
   */
  private async getTodo(id: string): Promise<TodoItem | null> {
    const todoFile = path.join(this.todosDir, `${id}.json`);
    try {
      const content = await fs.readFile(todoFile, 'utf-8');
      return JSON.parse(content);
    } catch (error) {
      return null;
    }
  }

  /**
   * Get all todos from storage
   */
  private async getAllTodos(): Promise<TodoItem[]> {
    try {
      const files = await fs.readdir(this.todosDir);
      const todoFiles = files.filter(f => f.endsWith('.json') && !f.includes('projects'));
      
      const todos: TodoItem[] = [];
      for (const file of todoFiles) {
        try {
          const content = await fs.readFile(path.join(this.todosDir, file), 'utf-8');
          const todo = JSON.parse(content);
          todos.push(todo);
        } catch (error) {
          console.warn(`Failed to load todo from ${file}:`, error);
        }
      }
      
      // Sort by priority and updated date
      return todos.sort((a, b) => {
        const priorityOrder = { critical: 4, high: 3, medium: 2, low: 1 };
        const priorityDiff = priorityOrder[b.priority] - priorityOrder[a.priority];
        if (priorityDiff !== 0) return priorityDiff;
        
        return new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime();
      });
    } catch (error) {
      console.warn('Failed to load todos:', error);
      return [];
    }
  }

  /**
   * Generate unique ID for todos
   */
  private generateId(): string {
    return `todo-${Date.now()}-${Math.random().toString(36).substr(2, 6)}`;
  }

  /**
   * Create terminal session integration
   */
  async createTerminalSession(sessionId: string, projectId?: string): Promise<void> {
    process.env.TERMINAL_SESSION = sessionId;
    
    console.log(`🖥️  Terminal Session Started: ${sessionId}`);
    if (projectId) {
      console.log(`📁 Project: ${projectId}`);
    }
    
    // Display current todos for this session
    await this.displayTodos({ terminal: sessionId });
  }

  /**
   * CLI command handler for terminal integration
   */
  async handleCliCommand(command: string, args: string[]): Promise<void> {
    switch (command) {
      case 'add':
        const content = args.join(' ');
        await this.createTodo({ content, status: 'pending' });
        break;
        
      case 'start':
        const startId = args[0];
        await this.updateTodoStatus(startId, 'in_progress');
        break;
        
      case 'done':
        const doneId = args[0];
        await this.updateTodoStatus(doneId, 'completed');
        break;
        
      case 'list':
        const filter = args[0] ? { status: args[0] as TodoItem['status'] } : undefined;
        await this.displayTodos(filter);
        break;
        
      case 'stats':
        await this.displayStats();
        break;
        
      default:
        console.log('Available commands: add, start, done, list, stats');
    }
  }

  /**
   * Display comprehensive statistics
   */
  private async displayStats(): Promise<void> {
    const todos = await this.getAllTodos();
    const terminals = [...new Set(todos.map(t => t.terminal))];
    const projects = [...new Set(todos.map(t => t.project))];
    
    console.log('\n📈 TODO SYSTEM STATISTICS');
    console.log('=' .repeat(40));
    console.log(`Total Todos: ${todos.length}`);
    console.log(`Active Terminals: ${terminals.length}`);
    console.log(`Active Projects: ${projects.length}`);
    
    const totalHours = todos.reduce((sum, t) => sum + (t.actualHours || 0), 0);
    console.log(`Total Hours Tracked: ${totalHours.toFixed(1)}h`);
    
    const avgCompletionTime = todos.filter(t => t.actualHours)
      .reduce((sum, t) => sum + (t.actualHours || 0), 0) / 
      todos.filter(t => t.actualHours).length;
    
    if (!isNaN(avgCompletionTime)) {
      console.log(`Avg Completion Time: ${avgCompletionTime.toFixed(1)}h`);
    }
  }
}

// Export singleton instance
export const universalTodos = new UniversalTodoSystem();

// CLI integration
export async function todoMain(): Promise<void> {
  const [command, ...args] = process.argv.slice(2);
  
  if (!command) {
    await universalTodos.displayTodos();
    return;
  }
  
  await universalTodos.handleCliCommand(command, args);
}