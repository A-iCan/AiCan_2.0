/**
 * S2 Terminal Framework Integration for Universal Todo System
 * Provides seamless task coordination and monitoring across S2 terminals
 * Following enterprise patterns from Google, AWS, Microsoft, Salesforce
 */

import { EventEmitter } from 'events';
import { universalTodos, TodoItem, UniversalTodoSystem } from './universal-todo-system';
import WebSocket, { WebSocketServer } from 'ws';
import * as http from 'http';

export interface S2TerminalSession {
  id: string;
  name: string;
  userId: string;
  projectId: string;
  status: 'active' | 'inactive' | 'suspended';
  lastActivity: Date;
  todos: TodoItem[];
  websocket?: WebSocket;
}

export interface S2TodoMessage {
  type: 'todo_update' | 'todo_create' | 'todo_complete' | 'session_sync' | 'broadcast';
  sessionId: string;
  payload: any;
  timestamp: Date;
}

export class S2TodoIntegration extends EventEmitter {
  private sessions: Map<string, S2TerminalSession> = new Map();
  private server!: http.Server;
  private wss!: WebSocketServer;
  private port: number;

  constructor(port: number = 8080) {
    super();
    this.port = port;
    this.initializeWebSocketServer();
    this.setupTodoEventHandlers();
  }

  /**
   * Initialize WebSocket server for S2 terminal communication
   */
  private initializeWebSocketServer(): void {
    this.server = http.createServer();
    this.wss = new WebSocketServer({ server: this.server });

    this.wss.on('connection', (ws: WebSocket, req: http.IncomingMessage) => {
      const sessionId = this.extractSessionId(req.url || '');
      console.log(`🔌 S2 Terminal connected: ${sessionId}`);

      ws.on('message', (message: string) => {
        try {
          const todoMessage: S2TodoMessage = JSON.parse(message);
          this.handleS2TodoMessage(todoMessage, ws);
        } catch (error) {
          console.error('Invalid S2 todo message:', error);
        }
      });

      ws.on('close', () => {
        console.log(`🔌 S2 Terminal disconnected: ${sessionId}`);
        this.handleSessionDisconnect(sessionId);
      });

      // Register session
      this.registerS2Session(sessionId, ws);
    });

    this.server.listen(this.port, () => {
      console.log(`🚀 S2 Todo Integration Server running on port ${this.port}`);
    });
  }

  /**
   * Setup todo event handlers for real-time synchronization
   */
  private setupTodoEventHandlers(): void {
    universalTodos.on('todo:created', (todo: TodoItem) => {
      this.broadcastTodoUpdate('todo_create', todo);
    });

    universalTodos.on('todo:updated', (todo: TodoItem) => {
      this.broadcastTodoUpdate('todo_update', todo);
    });

    // Custom S2 events
    this.on('session:registered', (session: S2TerminalSession) => {
      this.syncSessionTodos(session.id);
    });
  }

  /**
   * Register new S2 terminal session
   */
  private async registerS2Session(sessionId: string, websocket: WebSocket): Promise<void> {
    const session: S2TerminalSession = {
      id: sessionId,
      name: `S2-${sessionId}`,
      userId: process.env.USER || 'unknown',
      projectId: process.env.PWD?.split('/').pop() || 'default',
      status: 'active',
      lastActivity: new Date(),
      todos: [],
      websocket
    };

    this.sessions.set(sessionId, session);
    
    // Load existing todos for this session
    session.todos = await universalTodos.getTerminalTodos(sessionId);
    
    this.emit('session:registered', session);
    console.log(`✅ S2 Session registered: ${sessionId} (${session.todos.length} todos)`);
  }

  /**
   * Handle incoming S2 todo messages
   */
  private async handleS2TodoMessage(message: S2TodoMessage, ws: WebSocket): Promise<void> {
    const session = this.sessions.get(message.sessionId);
    if (!session) {
      console.warn(`Unknown S2 session: ${message.sessionId}`);
      return;
    }

    switch (message.type) {
      case 'todo_create':
        await this.handleS2TodoCreate(message.payload, session);
        break;
        
      case 'todo_update':
        await this.handleS2TodoUpdate(message.payload, session);
        break;
        
      case 'todo_complete':
        await this.handleS2TodoComplete(message.payload, session);
        break;
        
      case 'session_sync':
        await this.syncSessionTodos(session.id);
        break;
        
      default:
        console.warn(`Unknown S2 todo message type: ${message.type}`);
    }

    // Update last activity
    session.lastActivity = new Date();
  }

  /**
   * Handle S2 todo creation
   */
  private async handleS2TodoCreate(payload: any, session: S2TerminalSession): Promise<void> {
    const todo = await universalTodos.createTodo({
      content: payload.content,
      status: 'pending',
      priority: payload.priority || 'medium',
      terminal: session.id,
      project: session.projectId,
      tags: payload.tags || ['s2-created']
    });

    session.todos.push(todo);
    
    // Send confirmation back to S2 terminal
    if (session.websocket) {
      session.websocket.send(JSON.stringify({
        type: 'todo_created',
        payload: todo,
        timestamp: new Date()
      }));
    }

    console.log(`📝 S2 Todo created: ${todo.content} (Session: ${session.id})`);
  }

  /**
   * Handle S2 todo updates
   */
  private async handleS2TodoUpdate(payload: any, session: S2TerminalSession): Promise<void> {
    const updatedTodo = await universalTodos.updateTodoStatus(
      payload.id,
      payload.status,
      payload.actualHours
    );

    if (updatedTodo) {
      // Update session todos
      const index = session.todos.findIndex(t => t.id === payload.id);
      if (index >= 0) {
        session.todos[index] = updatedTodo;
      }

      console.log(`🔄 S2 Todo updated: ${updatedTodo.content} -> ${updatedTodo.status} (Session: ${session.id})`);
    }
  }

  /**
   * Handle S2 todo completion
   */
  private async handleS2TodoComplete(payload: any, session: S2TerminalSession): Promise<void> {
    await this.handleS2TodoUpdate({
      id: payload.id,
      status: 'completed',
      actualHours: payload.actualHours
    }, session);

    // Send completion celebration to S2 terminal
    if (session.websocket) {
      session.websocket.send(JSON.stringify({
        type: 'todo_celebration',
        payload: {
          message: '🎉 Todo completed! Great work!',
          todoId: payload.id
        },
        timestamp: new Date()
      }));
    }
  }

  /**
   * Synchronize todos for a specific session
   */
  private async syncSessionTodos(sessionId: string): Promise<void> {
    const session = this.sessions.get(sessionId);
    if (!session) return;

    session.todos = await universalTodos.getTerminalTodos(sessionId);

    if (session.websocket) {
      session.websocket.send(JSON.stringify({
        type: 'session_synced',
        payload: {
          todos: session.todos,
          sessionInfo: {
            id: session.id,
            name: session.name,
            projectId: session.projectId,
            lastActivity: session.lastActivity
          }
        },
        timestamp: new Date()
      }));
    }

    console.log(`🔄 S2 Session synced: ${sessionId} (${session.todos.length} todos)`);
  }

  /**
   * Broadcast todo updates to all active S2 sessions
   */
  private broadcastTodoUpdate(type: string, todo: TodoItem): void {
    const message = {
      type,
      payload: todo,
      timestamp: new Date()
    };

    this.sessions.forEach((session) => {
      if (session.websocket && session.status === 'active') {
        session.websocket.send(JSON.stringify(message));
      }
    });
  }

  /**
   * Handle session disconnect
   */
  private handleSessionDisconnect(sessionId: string): void {
    const session = this.sessions.get(sessionId);
    if (session) {
      session.status = 'inactive';
      session.websocket = undefined;
      
      // Keep session for potential reconnection
      setTimeout(() => {
        if (this.sessions.get(sessionId)?.status === 'inactive') {
          this.sessions.delete(sessionId);
          console.log(`🗑️  S2 Session cleaned up: ${sessionId}`);
        }
      }, 300000); // 5 minutes
    }
  }

  /**
   * Get S2 dashboard data for monitoring
   */
  getDashboardData(): any {
    const activeSessions = Array.from(this.sessions.values()).filter(s => s.status === 'active');
    const totalTodos = activeSessions.reduce((sum, s) => sum + s.todos.length, 0);
    const completedTodos = activeSessions.reduce((sum, s) => 
      sum + s.todos.filter(t => t.status === 'completed').length, 0);
    const activeTodos = activeSessions.reduce((sum, s) => 
      sum + s.todos.filter(t => t.status === 'in_progress').length, 0);

    return {
      sessions: {
        total: this.sessions.size,
        active: activeSessions.length,
        inactive: this.sessions.size - activeSessions.length
      },
      todos: {
        total: totalTodos,
        completed: completedTodos,
        active: activeTodos,
        completion_rate: totalTodos > 0 ? Math.round((completedTodos / totalTodos) * 100) : 0
      },
      projects: [...new Set(activeSessions.map(s => s.projectId))],
      lastActivity: activeSessions.reduce((latest, s) => 
        s.lastActivity > latest ? s.lastActivity : latest, new Date(0))
    };
  }

  /**
   * Extract session ID from WebSocket URL
   */
  private extractSessionId(url: string): string {
    const urlParams = new URLSearchParams(url.split('?')[1] || '');
    return urlParams.get('sessionId') || `s2-${Date.now()}-${Math.random().toString(36).substr(2, 6)}`;
  }

  /**
   * Shutdown S2 integration gracefully
   */
  async shutdown(): Promise<void> {
    console.log('🛑 Shutting down S2 Todo Integration...');
    
    // Notify all sessions
    this.sessions.forEach((session) => {
      if (session.websocket) {
        session.websocket.send(JSON.stringify({
          type: 'server_shutdown',
          payload: { message: 'Server shutting down. Reconnect in a few moments.' },
          timestamp: new Date()
        }));
      }
    });

    // Close WebSocket server
    this.wss.close();
    this.server.close();
    
    console.log('✅ S2 Todo Integration shutdown complete');
  }
}

// S2 Terminal Client Integration
export class S2TodoClient {
  private ws: WebSocket | null = null;
  private sessionId: string;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;

  constructor(private serverUrl: string, sessionId?: string) {
    this.sessionId = sessionId || `s2-client-${Date.now()}-${Math.random().toString(36).substr(2, 6)}`;
    this.connect();
  }

  /**
   * Connect to S2 Todo Integration server
   */
  private connect(): void {
    try {
      this.ws = new WebSocket(`${this.serverUrl}?sessionId=${this.sessionId}`);

      this.ws.on('open', () => {
        console.log(`🔌 Connected to S2 Todo Server (Session: ${this.sessionId})`);
        this.reconnectAttempts = 0;
        
        // Request initial sync
        this.send('session_sync', {});
      });

      this.ws.on('message', (data: string) => {
        try {
          const message = JSON.parse(data);
          this.handleServerMessage(message);
        } catch (error) {
          console.error('Invalid message from S2 Todo Server:', error);
        }
      });

      this.ws.on('close', () => {
        console.log('🔌 Disconnected from S2 Todo Server');
        this.attemptReconnect();
      });

      this.ws.on('error', (error) => {
        console.error('S2 Todo WebSocket error:', error);
      });

    } catch (error) {
      console.error('Failed to connect to S2 Todo Server:', error);
      this.attemptReconnect();
    }
  }

  /**
   * Handle messages from S2 Todo Integration server
   */
  private handleServerMessage(message: any): void {
    switch (message.type) {
      case 'session_synced':
        console.log(`🔄 Session synced: ${message.payload.todos.length} todos`);
        this.displayTodos(message.payload.todos);
        break;
        
      case 'todo_created':
        console.log(`📝 New todo: ${message.payload.content}`);
        break;
        
      case 'todo_update':
        console.log(`🔄 Todo updated: ${message.payload.content} -> ${message.payload.status}`);
        break;
        
      case 'todo_celebration':
        console.log(`🎉 ${message.payload.message}`);
        break;
        
      case 'server_shutdown':
        console.log(`🛑 ${message.payload.message}`);
        break;
        
      default:
        console.log('📨 S2 Todo message:', message);
    }
  }

  /**
   * Send message to S2 Todo Integration server
   */
  private send(type: string, payload: any): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({
        type,
        sessionId: this.sessionId,
        payload,
        timestamp: new Date()
      }));
    } else {
      console.warn('Cannot send message: S2 Todo WebSocket not connected');
    }
  }

  /**
   * Create new todo via S2 integration
   */
  createTodo(content: string, priority: string = 'medium', tags: string[] = []): void {
    this.send('todo_create', { content, priority, tags });
  }

  /**
   * Update todo status via S2 integration
   */
  updateTodo(id: string, status: string, actualHours?: number): void {
    this.send('todo_update', { id, status, actualHours });
  }

  /**
   * Complete todo via S2 integration
   */
  completeTodo(id: string, actualHours?: number): void {
    this.send('todo_complete', { id, actualHours });
  }

  /**
   * Display todos in S2 terminal format
   */
  private displayTodos(todos: TodoItem[]): void {
    console.log('\n📋 S2 TODO DASHBOARD');
    console.log('=' .repeat(50));
    
    const statusGroups = todos.reduce((groups, todo) => {
      if (!groups[todo.status]) groups[todo.status] = [];
      groups[todo.status].push(todo);
      return groups;
    }, {} as Record<string, TodoItem[]>);

    Object.entries(statusGroups).forEach(([status, items]) => {
      const emoji = { 
        pending: '⏳', 
        in_progress: '⚡', 
        completed: '✅', 
        blocked: '🚫' 
      }[status] || '📝';
      
      console.log(`\n${emoji} ${status.toUpperCase().replace('_', ' ')} (${items.length})`);
      items.forEach((todo, i) => {
        console.log(`   ${i + 1}. ${todo.content}`);
      });
    });
    
    console.log('\n💡 Use S2 todo commands: t.create, t.update, t.complete');
  }

  /**
   * Attempt to reconnect to S2 Todo Integration server
   */
  private attemptReconnect(): void {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.error('🚫 Max reconnection attempts reached for S2 Todo Server');
      return;
    }

    this.reconnectAttempts++;
    const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts), 30000);
    
    console.log(`🔄 Attempting to reconnect to S2 Todo Server in ${delay / 1000}s (attempt ${this.reconnectAttempts})`);
    
    setTimeout(() => {
      this.connect();
    }, delay);
  }

  /**
   * Disconnect from S2 Todo Integration server
   */
  disconnect(): void {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }
}

// Export singleton instances
export const s2TodoIntegration = new S2TodoIntegration();
export { universalTodos };