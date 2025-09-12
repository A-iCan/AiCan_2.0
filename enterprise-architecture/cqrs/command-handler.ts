/**
 * CQRS Command Handler Implementation
 * Based on Microsoft Azure Service Fabric and AWS Lambda patterns
 * Implements Command Query Responsibility Segregation for enterprise microservices
 */

import { EventStore, DomainEvent } from '../event-driven-microservices/event-store';

export interface Command {
  id: string;
  type: string;
  aggregateId: string;
  data: Record<string, any>;
  metadata: {
    correlationId: string;
    causationId?: string;
    userId?: string;
    timestamp: Date;
  };
}

export interface CommandHandler<TCommand extends Command> {
  handle(command: TCommand): Promise<void>;
}

export interface CommandResult {
  success: boolean;
  aggregateId: string;
  version: number;
  events: DomainEvent[];
  error?: string;
}

/**
 * Base Command Handler
 * Implements Google Cloud Functions patterns
 */
export abstract class BaseCommandHandler<TCommand extends Command> implements CommandHandler<TCommand> {
  protected eventStore: EventStore;
  protected aggregateVersion: Map<string, number> = new Map();

  constructor(eventStore: EventStore) {
    this.eventStore = eventStore;
  }

  abstract handle(command: TCommand): Promise<CommandResult>;

  protected async getAggregateVersion(aggregateId: string): Promise<number> {
    const events = await this.eventStore.getEvents(aggregateId);
    return events.length;
  }

  protected async appendEvents(
    aggregateId: string,
    events: Omit<DomainEvent, 'id' | 'timestamp' | 'version'>[]
  ): Promise<void> {
    const currentVersion = await this.getAggregateVersion(aggregateId);
    await this.eventStore.appendEvents(aggregateId, events, currentVersion);
  }
}

/**
 * Command Bus
 * Implements AWS SQS and Google Cloud Tasks patterns
 */
export class CommandBus {
  private handlers: Map<string, CommandHandler<any>> = new Map();
  private middleware: CommandMiddleware[] = [];

  register<TCommand extends Command>(
    commandType: string,
    handler: CommandHandler<TCommand>
  ): void {
    this.handlers.set(commandType, handler);
  }

  addMiddleware(middleware: CommandMiddleware): void {
    this.middleware.push(middleware);
  }

  async execute<TCommand extends Command>(command: TCommand): Promise<CommandResult> {
    const handler = this.handlers.get(command.type);
    if (!handler) {
      throw new Error(`No handler found for command type: ${command.type}`);
    }

    // Execute middleware
    for (const middleware of this.middleware) {
      await middleware.before(command);
    }

    try {
      const result = await handler.handle(command);
      
      // Execute after middleware
      for (const middleware of this.middleware) {
        await middleware.after(command, result);
      }

      return result;
    } catch (error) {
      // Execute error middleware
      for (const middleware of this.middleware) {
        await middleware.onError(command, error as Error);
      }
      throw error;
    }
  }
}

export interface CommandMiddleware {
  before(command: Command): Promise<void>;
  after(command: Command, result: CommandResult): Promise<void>;
  onError(command: Command, error: Error): Promise<void>;
}

/**
 * Validation Middleware
 * Implements input validation patterns
 */
export class ValidationMiddleware implements CommandMiddleware {
  private validators: Map<string, (command: Command) => Promise<void>> = new Map();

  addValidator(commandType: string, validator: (command: Command) => Promise<void>): void {
    this.validators.set(commandType, validator);
  }

  async before(command: Command): Promise<void> {
    const validator = this.validators.get(command.type);
    if (validator) {
      await validator(command);
    }
  }

  async after(command: Command, result: CommandResult): Promise<void> {
    // No action needed
  }

  async onError(command: Command, error: Error): Promise<void> {
    console.error(`Validation error for command ${command.type}:`, error);
  }
}

/**
 * Logging Middleware
 * Implements observability patterns
 */
export class LoggingMiddleware implements CommandMiddleware {
  async before(command: Command): Promise<void> {
    console.log(`Executing command: ${command.type} for aggregate: ${command.aggregateId}`);
  }

  async after(command: Command, result: CommandResult): Promise<void> {
    console.log(`Command ${command.type} completed successfully`);
  }

  async onError(command: Command, error: Error): Promise<void> {
    console.error(`Command ${command.type} failed:`, error);
  }
}

/**
 * Authorization Middleware
 * Implements security patterns
 */
export class AuthorizationMiddleware implements CommandMiddleware {
  private permissions: Map<string, string[]> = new Map();

  addPermission(commandType: string, requiredPermissions: string[]): void {
    this.permissions.set(commandType, requiredPermissions);
  }

  async before(command: Command): Promise<void> {
    const requiredPermissions = this.permissions.get(command.type);
    if (requiredPermissions) {
      // Check if user has required permissions
      const userPermissions = command.metadata.userId ? await this.getUserPermissions(command.metadata.userId) : [];
      const hasPermission = requiredPermissions.every(permission => 
        userPermissions.includes(permission)
      );
      
      if (!hasPermission) {
        throw new Error(`Insufficient permissions for command: ${command.type}`);
      }
    }
  }

  async after(command: Command, result: CommandResult): Promise<void> {
    // No action needed
  }

  async onError(command: Command, error: Error): Promise<void> {
    console.error(`Authorization error for command ${command.type}:`, error);
  }

  private async getUserPermissions(userId: string): Promise<string[]> {
    // Implementation would check user permissions from database
    return ['read', 'write']; // Placeholder
  }
}

/**
 * Retry Middleware
 * Implements resilience patterns
 */
export class RetryMiddleware implements CommandMiddleware {
  private maxRetries: number;
  private retryDelay: number;

  constructor(maxRetries: number = 3, retryDelay: number = 1000) {
    this.maxRetries = maxRetries;
    this.retryDelay = retryDelay;
  }

  async before(command: Command): Promise<void> {
    // No action needed
  }

  async after(command: Command, result: CommandResult): Promise<void> {
    // No action needed
  }

  async onError(command: Command, error: Error): Promise<void> {
    // Implementation would retry the command
    console.log(`Retrying command ${command.type} after error:`, error);
  }
}

/**
 * Command Factory
 * Implements factory pattern for command creation
 */
export class CommandFactory {
  static create<TCommand extends Command>(
    type: string,
    aggregateId: string,
    data: Record<string, any>,
    metadata: Partial<Command['metadata']> = {}
  ): TCommand {
    return {
      id: this.generateId(),
      type,
      aggregateId,
      data,
      metadata: {
        correlationId: this.generateId(),
        timestamp: new Date(),
        ...metadata
      }
    } as TCommand;
  }

  private static generateId(): string {
    return Math.random().toString(36).substr(2, 9);
  }
}

/**
 * Command Dispatcher
 * Implements async command processing patterns
 */
export class CommandDispatcher {
  private commandBus: CommandBus;
  private queue: Command[] = [];
  private processing = false;

  constructor(commandBus: CommandBus) {
    this.commandBus = commandBus;
  }

  async dispatch(command: Command): Promise<void> {
    this.queue.push(command);
    if (!this.processing) {
      await this.processQueue();
    }
  }

  private async processQueue(): Promise<void> {
    this.processing = true;
    
    while (this.queue.length > 0) {
      const command = this.queue.shift();
      if (command) {
        try {
          await this.commandBus.execute(command);
        } catch (error) {
          console.error(`Failed to process command ${command.type}:`, error);
          // Implement dead letter queue or retry logic
        }
      }
    }
    
    this.processing = false;
  }
}

// Export all types and classes
export {
  Command,
  CommandHandler,
  CommandResult,
  BaseCommandHandler,
  CommandBus,
  CommandMiddleware,
  ValidationMiddleware,
  LoggingMiddleware,
  AuthorizationMiddleware,
  RetryMiddleware,
  CommandFactory,
  CommandDispatcher
};
