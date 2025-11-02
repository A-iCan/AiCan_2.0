/**
 * Enterprise Database Connection Manager
 * Implements connection pooling, health monitoring, and failover
 * Follows SOLID principles for scalable database layer
 */
import Redis from 'redis';

export interface IConnectionManager {
  getConnection(): Promise<any>;
  closeConnection(connection: any): Promise<void>;
  getHealthStats(): ConnectionHealthStats;
  shutdown(): Promise<void>;
}

export interface ConnectionPoolConfig {
  maxConnections: number;
  minConnections: number;
  acquireTimeoutMillis: number;
  idleTimeoutMillis: number;
  reconnectOnFailure: boolean;
  healthCheckInterval: number;
}

export interface ConnectionHealthStats {
  activeConnections: number;
  idleConnections: number;
  totalConnections: number;
  failedConnections: number;
  averageResponseTime: number;
  uptime: number;
  lastHealthCheck: Date;
}

/**
 * Redis Connection Pool Manager
 * Implements connection pooling with automatic failover and health monitoring
 */
export class RedisConnectionManager implements IConnectionManager {
  private connectionPool: any[] = [];
  private activeConnections = new Set<any>();
  private healthStats: ConnectionHealthStats;
  private config: ConnectionPoolConfig;
  private healthCheckTimer: NodeJS.Timeout | null = null;
  private startTime = Date.now();

  constructor(config: Partial<ConnectionPoolConfig> = {}) {
    this.config = {
      maxConnections: 10,
      minConnections: 2,
      acquireTimeoutMillis: 5000,
      idleTimeoutMillis: 30000,
      reconnectOnFailure: true,
      healthCheckInterval: 30000, // 30 seconds
      ...config
    };

    this.healthStats = {
      activeConnections: 0,
      idleConnections: 0,
      totalConnections: 0,
      failedConnections: 0,
      averageResponseTime: 0,
      uptime: 0,
      lastHealthCheck: new Date()
    };

    this.initialize();
  }

  private async initialize(): Promise<void> {
    console.log('[ConnectionManager] Initializing Redis connection pool...');
    
    // Create minimum connections
    for (let i = 0; i < this.config.minConnections; i++) {
      try {
        await this.createConnection();
      } catch (error) {
        console.error(`[ConnectionManager] Failed to create initial connection ${i + 1}:`, error);
      }
    }

    // Start health check monitoring
    this.startHealthCheckMonitoring();
    
    console.log(`[ConnectionManager] Pool initialized with ${this.connectionPool.length} connections`);
  }

  private async createConnection(): Promise<any> {
    try {
      const client = Redis.createClient({
        url: process.env.REDIS_URL || 'redis://localhost:6379',
        socket: {
          connectTimeout: 5000,
          lazyConnect: true,
          reconnectStrategy: this.config.reconnectOnFailure 
            ? (retries) => Math.min(retries * 100, 3000)
            : false
        }
      });

      // Setup connection event handlers
      client.on('error', (error) => {
        console.error('[ConnectionManager] Redis connection error:', error);
        this.healthStats.failedConnections++;
      });

      client.on('connect', () => {
        console.log('[ConnectionManager] Redis connection established');
      });

      client.on('ready', () => {
        console.log('[ConnectionManager] Redis connection ready');
      });

      await client.connect();
      
      // Add connection metadata
      (client as any).createdAt = Date.now();
      (client as any).lastUsed = Date.now();
      (client as any).inUse = false;
      
      this.connectionPool.push(client);
      this.healthStats.totalConnections++;
      
      return client;
    } catch (error) {
      this.healthStats.failedConnections++;
      throw new Error(`Failed to create Redis connection: ${error}`);
    }
  }

  async getConnection(): Promise<any> {
    const startTime = Date.now();
    const timeoutTime = startTime + this.config.acquireTimeoutMillis;

    while (Date.now() < timeoutTime) {
      // Find idle connection
      const connection = this.findIdleConnection();
      if (connection) {
        (connection as any).inUse = true;
        (connection as any).lastUsed = Date.now();
        this.activeConnections.add(connection);
        
        // Update response time stats
        const responseTime = Date.now() - startTime;
        this.updateAverageResponseTime(responseTime);
        
        return connection;
      }

      // Create new connection if pool not at max
      if (this.connectionPool.length < this.config.maxConnections) {
        try {
          const newConnection = await this.createConnection();
          (newConnection as any).inUse = true;
          (newConnection as any).lastUsed = Date.now();
          this.activeConnections.add(newConnection);
          
          const responseTime = Date.now() - startTime;
          this.updateAverageResponseTime(responseTime);
          
          return newConnection;
        } catch (error) {
          console.error('[ConnectionManager] Failed to create new connection:', error);
        }
      }

      // Wait and retry
      await new Promise(resolve => setTimeout(resolve, 100));
    }

    throw new Error(`Connection acquisition timeout after ${this.config.acquireTimeoutMillis}ms`);
  }

  async closeConnection(connection: any): Promise<void> {
    if (!connection) return;

    (connection as any).inUse = false;
    (connection as any).lastUsed = Date.now();
    this.activeConnections.delete(connection);

    // Check if connection should be cleaned up due to idle timeout
    const idleTime = Date.now() - (connection as any).lastUsed;
    const shouldCleanup = idleTime > this.config.idleTimeoutMillis && 
                         this.connectionPool.length > this.config.minConnections;

    if (shouldCleanup) {
      try {
        await connection.quit();
        const index = this.connectionPool.indexOf(connection);
        if (index > -1) {
          this.connectionPool.splice(index, 1);
          this.healthStats.totalConnections--;
        }
      } catch (error) {
        console.error('[ConnectionManager] Error closing connection:', error);
      }
    }
  }

  private findIdleConnection(): any | null {
    return this.connectionPool.find(conn => !(conn as any).inUse) || null;
  }

  private updateAverageResponseTime(responseTime: number): void {
    const currentAvg = this.healthStats.averageResponseTime;
    const totalRequests = this.healthStats.totalConnections + 1;
    this.healthStats.averageResponseTime = 
      (currentAvg * (totalRequests - 1) + responseTime) / totalRequests;
  }

  private startHealthCheckMonitoring(): void {
    this.healthCheckTimer = setInterval(() => {
      this.performHealthCheck();
    }, this.config.healthCheckInterval);
  }

  private async performHealthCheck(): Promise<void> {
    const idleConnections = this.connectionPool.filter(conn => !(conn as any).inUse);
    
    this.healthStats = {
      activeConnections: this.activeConnections.size,
      idleConnections: idleConnections.length,
      totalConnections: this.connectionPool.length,
      failedConnections: this.healthStats.failedConnections,
      averageResponseTime: this.healthStats.averageResponseTime,
      uptime: Date.now() - this.startTime,
      lastHealthCheck: new Date()
    };

    // Test connection health
    for (const connection of idleConnections.slice(0, 2)) { // Test max 2 connections
      try {
        const startTime = Date.now();
        await connection.ping();
        const latency = Date.now() - startTime;
        
        if (latency > 1000) { // High latency connection
          console.warn(`[ConnectionManager] High latency connection detected: ${latency}ms`);
        }
      } catch (error) {
        console.error('[ConnectionManager] Connection health check failed:', error);
        this.healthStats.failedConnections++;
        
        // Remove failed connection
        const index = this.connectionPool.indexOf(connection);
        if (index > -1) {
          this.connectionPool.splice(index, 1);
          this.healthStats.totalConnections--;
        }
      }
    }

    console.log(`[ConnectionManager] Health Check - Active: ${this.healthStats.activeConnections}, Idle: ${this.healthStats.idleConnections}, Total: ${this.healthStats.totalConnections}`);
  }

  getHealthStats(): ConnectionHealthStats {
    return { ...this.healthStats };
  }

  async shutdown(): Promise<void> {
    console.log('[ConnectionManager] Shutting down connection pool...');
    
    // Stop health checking
    if (this.healthCheckTimer) {
      clearInterval(this.healthCheckTimer);
      this.healthCheckTimer = null;
    }

    // Close all connections
    const closePromises = this.connectionPool.map(async (connection) => {
      try {
        await connection.quit();
      } catch (error) {
        console.error('[ConnectionManager] Error closing connection during shutdown:', error);
      }
    });

    await Promise.all(closePromises);
    
    this.connectionPool.length = 0;
    this.activeConnections.clear();
    
    console.log('[ConnectionManager] Connection pool shutdown complete');
  }
}

/**
 * Connection Manager Factory
 * Factory pattern for creating different types of connection managers
 */
export class ConnectionManagerFactory {
  static createRedisManager(config?: Partial<ConnectionPoolConfig>): IConnectionManager {
    return new RedisConnectionManager(config);
  }

  static createProductionRedisManager(): IConnectionManager {
    return new RedisConnectionManager({
      maxConnections: 20,
      minConnections: 5,
      acquireTimeoutMillis: 10000,
      idleTimeoutMillis: 60000,
      reconnectOnFailure: true,
      healthCheckInterval: 15000
    });
  }

  static createDevelopmentRedisManager(): IConnectionManager {
    return new RedisConnectionManager({
      maxConnections: 5,
      minConnections: 1,
      acquireTimeoutMillis: 5000,
      idleTimeoutMillis: 30000,
      reconnectOnFailure: true,
      healthCheckInterval: 30000
    });
  }
}

// Export singleton instance for application use
export const redisConnectionManager = ConnectionManagerFactory.createProductionRedisManager();

// Graceful shutdown handling
process.on('SIGTERM', async () => {
  console.log('[ConnectionManager] Received SIGTERM, shutting down gracefully...');
  await redisConnectionManager.shutdown();
  process.exit(0);
});

process.on('SIGINT', async () => {
  console.log('[ConnectionManager] Received SIGINT, shutting down gracefully...');
  await redisConnectionManager.shutdown();
  process.exit(0);
});