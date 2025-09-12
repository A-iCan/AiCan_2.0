/**
 * CQRS Query Handler Implementation
 * Based on Google Cloud BigQuery and AWS Redshift patterns
 * Implements read model optimization for enterprise microservices
 */

import { EventStore, EventProjection, DomainEvent } from '../event-driven-microservices/event-store';

export interface Query {
  id: string;
  type: string;
  parameters: Record<string, any>;
  metadata: {
    correlationId: string;
    userId?: string;
    timestamp: Date;
  };
}

export interface QueryHandler<TQuery extends Query, TResult> {
  handle(query: TQuery): Promise<TResult>;
}

export interface QueryResult<T> {
  data: T;
  totalCount?: number;
  page?: number;
  pageSize?: number;
  hasMore?: boolean;
  metadata: {
    queryId: string;
    executionTime: number;
    cacheHit: boolean;
  };
}

/**
 * Base Query Handler
 * Implements Google Cloud Functions and AWS Lambda patterns
 */
export abstract class BaseQueryHandler<TQuery extends Query, TResult> implements QueryHandler<TQuery, TResult> {
  protected eventStore: EventStore;
  protected cache: Map<string, any> = new Map();
  protected cacheExpiry: Map<string, number> = new Map();
  protected defaultCacheTTL: number = 300000; // 5 minutes

  constructor(eventStore: EventStore) {
    this.eventStore = eventStore;
  }

  abstract handle(query: TQuery): Promise<QueryResult<TResult>>;

  protected async getFromCache<T>(key: string): Promise<T | null> {
    const expiry = this.cacheExpiry.get(key);
    if (expiry && Date.now() > expiry) {
      this.cache.delete(key);
      this.cacheExpiry.delete(key);
      return null;
    }
    return this.cache.get(key) || null;
  }

  protected async setCache<T>(key: string, value: T, ttl?: number): Promise<void> {
    this.cache.set(key, value);
    this.cacheExpiry.set(key, Date.now() + (ttl || this.defaultCacheTTL));
  }

  protected generateCacheKey(query: TQuery): string {
    return `${query.type}:${JSON.stringify(query.parameters)}`;
  }
}

/**
 * Query Bus
 * Implements AWS API Gateway and Google Cloud Endpoints patterns
 */
export class QueryBus {
  private handlers: Map<string, QueryHandler<any, any>> = new Map();
  private middleware: QueryMiddleware[] = [];

  register<TQuery extends Query, TResult>(
    queryType: string,
    handler: QueryHandler<TQuery, TResult>
  ): void {
    this.handlers.set(queryType, handler);
  }

  addMiddleware(middleware: QueryMiddleware): void {
    this.middleware.push(middleware);
  }

  async execute<TQuery extends Query, TResult>(query: TQuery): Promise<QueryResult<TResult>> {
    const handler = this.handlers.get(query.type);
    if (!handler) {
      throw new Error(`No handler found for query type: ${query.type}`);
    }

    const startTime = Date.now();

    // Execute middleware
    for (const middleware of this.middleware) {
      await middleware.before(query);
    }

    try {
      const result = await handler.handle(query);
      
      // Execute after middleware
      for (const middleware of this.middleware) {
        await middleware.after(query, result);
      }

      return {
        ...result,
        metadata: {
          ...result.metadata,
          executionTime: Date.now() - startTime
        }
      };
    } catch (error) {
      // Execute error middleware
      for (const middleware of this.middleware) {
        await middleware.onError(query, error as Error);
      }
      throw error;
    }
  }
}

export interface QueryMiddleware {
  before(query: Query): Promise<void>;
  after(query: Query, result: QueryResult<any>): Promise<void>;
  onError(query: Query, error: Error): Promise<void>;
}

/**
 * Caching Middleware
 * Implements Redis and Memcached patterns
 */
export class CachingMiddleware implements QueryMiddleware {
  private cache: Map<string, { data: any; expiry: number }> = new Map();
  private defaultTTL: number = 300000; // 5 minutes

  constructor(defaultTTL?: number) {
    this.defaultTTL = defaultTTL || this.defaultTTL;
  }

  async before(query: Query): Promise<void> {
    // Check cache before execution
    const cacheKey = this.generateCacheKey(query);
    const cached = this.cache.get(cacheKey);
    
    if (cached && Date.now() < cached.expiry) {
      // Return cached result
      throw new Error('CACHE_HIT'); // Special error to indicate cache hit
    }
  }

  async after(query: Query, result: QueryResult<any>): Promise<void> {
    // Cache the result
    const cacheKey = this.generateCacheKey(query);
    this.cache.set(cacheKey, {
      data: result,
      expiry: Date.now() + this.defaultTTL
    });
  }

  async onError(query: Query, error: Error): Promise<void> {
    if (error.message === 'CACHE_HIT') {
      // Handle cache hit
      const cacheKey = this.generateCacheKey(query);
      const cached = this.cache.get(cacheKey);
      if (cached) {
        // Return cached result
        return;
      }
    }
    console.error(`Caching error for query ${query.type}:`, error);
  }

  private generateCacheKey(query: Query): string {
    return `${query.type}:${JSON.stringify(query.parameters)}`;
  }
}

/**
 * Pagination Middleware
 * Implements pagination patterns
 */
export class PaginationMiddleware implements QueryMiddleware {
  private defaultPageSize: number = 20;
  private maxPageSize: number = 100;

  constructor(defaultPageSize?: number, maxPageSize?: number) {
    this.defaultPageSize = defaultPageSize || this.defaultPageSize;
    this.maxPageSize = maxPageSize || this.maxPageSize;
  }

  async before(query: Query): Promise<void> {
    // Validate pagination parameters
    const page = query.parameters.page || 1;
    const pageSize = Math.min(query.parameters.pageSize || this.defaultPageSize, this.maxPageSize);
    
    query.parameters.page = page;
    query.parameters.pageSize = pageSize;
    query.parameters.offset = (page - 1) * pageSize;
  }

  async after(query: Query, result: QueryResult<any>): Promise<void> {
    // Add pagination metadata
    const page = query.parameters.page || 1;
    const pageSize = query.parameters.pageSize || this.defaultPageSize;
    
    result.page = page;
    result.pageSize = pageSize;
    result.hasMore = result.totalCount ? (page * pageSize) < result.totalCount : false;
  }

  async onError(query: Query, error: Error): Promise<void> {
    console.error(`Pagination error for query ${query.type}:`, error);
  }
}

/**
 * Authorization Middleware for Queries
 * Implements security patterns
 */
export class QueryAuthorizationMiddleware implements QueryMiddleware {
  private permissions: Map<string, string[]> = new Map();

  addPermission(queryType: string, requiredPermissions: string[]): void {
    this.permissions.set(queryType, requiredPermissions);
  }

  async before(query: Query): Promise<void> {
    const requiredPermissions = this.permissions.get(query.type);
    if (requiredPermissions) {
      const userPermissions = query.metadata.userId ? await this.getUserPermissions(query.metadata.userId) : [];
      const hasPermission = requiredPermissions.every(permission => 
        userPermissions.includes(permission)
      );
      
      if (!hasPermission) {
        throw new Error(`Insufficient permissions for query: ${query.type}`);
      }
    }
  }

  async after(query: Query, result: QueryResult<any>): Promise<void> {
    // Filter sensitive data based on user permissions
    if (query.metadata.userId) {
      result.data = await this.filterSensitiveData(result.data, query.metadata.userId);
    }
  }

  async onError(query: Query, error: Error): Promise<void> {
    console.error(`Authorization error for query ${query.type}:`, error);
  }

  private async getUserPermissions(userId: string): Promise<string[]> {
    // Implementation would check user permissions from database
    return ['read']; // Placeholder
  }

  private async filterSensitiveData(data: any, userId: string): Promise<any> {
    // Implementation would filter sensitive data based on user permissions
    return data; // Placeholder
  }
}

/**
 * Query Factory
 * Implements factory pattern for query creation
 */
export class QueryFactory {
  static create<TQuery extends Query>(
    type: string,
    parameters: Record<string, any>,
    metadata: Partial<Query['metadata']> = {}
  ): TQuery {
    return {
      id: this.generateId(),
      type,
      parameters,
      metadata: {
        correlationId: this.generateId(),
        timestamp: new Date(),
        ...metadata
      }
    } as TQuery;
  }

  private static generateId(): string {
    return Math.random().toString(36).substr(2, 9);
  }
}

/**
 * Read Model Projection
 * Implements CQRS read model patterns
 */
export class ReadModelProjection<T> {
  private projection: EventProjection<T>;
  private cache: Map<string, T> = new Map();

  constructor(
    name: string,
    initialState: T,
    handlers: Record<string, (state: T, event: DomainEvent) => T>,
    eventStore: EventStore
  ) {
    this.projection = eventStore.createProjection(name, initialState, handlers);
  }

  async getState(key?: string): Promise<T> {
    if (key) {
      const cached = this.cache.get(key);
      if (cached) {
        return cached;
      }
    }

    const state = this.projection.getState();
    if (key) {
      this.cache.set(key, state);
    }
    return state;
  }

  async rebuild(): Promise<void> {
    await this.projection.rebuild();
    this.cache.clear();
  }
}

/**
 * Query Optimizer
 * Implements query optimization patterns
 */
export class QueryOptimizer {
  private queryStats: Map<string, { count: number; avgTime: number }> = new Map();

  async optimizeQuery(query: Query): Promise<Query> {
    // Analyze query patterns and optimize
    const stats = this.queryStats.get(query.type);
    if (stats) {
      stats.count++;
      // Implement optimization logic based on statistics
    }

    return query;
  }

  recordQueryExecution(queryType: string, executionTime: number): void {
    const stats = this.queryStats.get(queryType) || { count: 0, avgTime: 0 };
    stats.count++;
    stats.avgTime = (stats.avgTime + executionTime) / 2;
    this.queryStats.set(queryType, stats);
  }
}

// Export all types and classes
export {
  Query,
  QueryHandler,
  QueryResult,
  BaseQueryHandler,
  QueryBus,
  QueryMiddleware,
  CachingMiddleware,
  PaginationMiddleware,
  QueryAuthorizationMiddleware,
  QueryFactory,
  ReadModelProjection,
  QueryOptimizer
};
