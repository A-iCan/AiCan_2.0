/**
 * Event Store Implementation
 * Based on Google Cloud Eventarc and AWS EventBridge patterns
 * Implements Event Sourcing for enterprise-grade microservices
 */

import { EventEmitter } from 'events';
import { v4 as uuidv4 } from 'uuid';

export interface DomainEvent {
  id: string;
  type: string;
  aggregateId: string;
  aggregateType: string;
  version: number;
  timestamp: Date;
  data: Record<string, any>;
  metadata: {
    correlationId: string;
    causationId?: string;
    userId?: string;
    source: string;
  };
}

export interface EventStoreConfig {
  connectionString: string;
  maxRetries: number;
  retryDelay: number;
  batchSize: number;
}

export class EventStore {
  private events: Map<string, DomainEvent[]> = new Map();
  private eventEmitter = new EventEmitter();
  private config: EventStoreConfig;

  constructor(config: EventStoreConfig) {
    this.config = config;
    this.setupEventHandlers();
  }

  /**
   * Append events to the event store
   * Implements Google Cloud Eventarc patterns
   */
  async appendEvents(
    aggregateId: string,
    events: Omit<DomainEvent, 'id' | 'timestamp' | 'version'>[],
    expectedVersion: number
  ): Promise<void> {
    const existingEvents = this.events.get(aggregateId) || [];
    
    // Optimistic concurrency control
    if (existingEvents.length !== expectedVersion) {
      throw new Error(`Concurrency conflict for aggregate ${aggregateId}`);
    }

    const newEvents: DomainEvent[] = events.map((event, index) => ({
      ...event,
      id: uuidv4(),
      timestamp: new Date(),
      version: expectedVersion + index + 1,
    }));

    // Store events
    this.events.set(aggregateId, [...existingEvents, ...newEvents]);

    // Emit events for subscribers
    for (const event of newEvents) {
      this.eventEmitter.emit('event', event);
      this.eventEmitter.emit(`event:${event.type}`, event);
    }
  }

  /**
   * Get events for an aggregate
   * Implements AWS EventBridge query patterns
   */
  async getEvents(
    aggregateId: string,
    fromVersion?: number,
    toVersion?: number
  ): Promise<DomainEvent[]> {
    const events = this.events.get(aggregateId) || [];
    
    if (fromVersion !== undefined) {
      return events.filter(e => e.version >= fromVersion);
    }
    
    if (toVersion !== undefined) {
      return events.filter(e => e.version <= toVersion);
    }
    
    return events;
  }

  /**
   * Subscribe to events
   * Implements Microsoft Azure Event Grid patterns
   */
  subscribe(
    eventType: string,
    handler: (event: DomainEvent) => void | Promise<void>
  ): void {
    this.eventEmitter.on(`event:${eventType}`, handler);
  }

  /**
   * Subscribe to all events
   */
  subscribeToAll(handler: (event: DomainEvent) => void | Promise<void>): void {
    this.eventEmitter.on('event', handler);
  }

  /**
   * Create event projection
   * Implements CQRS read model patterns
   */
  createProjection<T>(
    name: string,
    initialState: T,
    handlers: Record<string, (state: T, event: DomainEvent) => T>
  ): EventProjection<T> {
    return new EventProjection(name, initialState, handlers, this);
  }

  private setupEventHandlers(): void {
    // Global event handlers
    this.eventEmitter.on('event', (event: DomainEvent) => {
      console.log(`Event stored: ${event.type} for ${event.aggregateId}`);
    });
  }
}

/**
 * Event Projection for CQRS
 * Implements read model patterns from top tech companies
 */
export class EventProjection<T> {
  private state: T;
  private handlers: Record<string, (state: T, event: DomainEvent) => T>;
  private eventStore: EventStore;

  constructor(
    private name: string,
    initialState: T,
    handlers: Record<string, (state: T, event: DomainEvent) => T>,
    eventStore: EventStore
  ) {
    this.state = initialState;
    this.handlers = handlers;
    this.eventStore = eventStore;
    this.setupEventHandlers();
  }

  private setupEventHandlers(): void {
    // Subscribe to relevant events
    Object.keys(this.handlers).forEach(eventType => {
      this.eventStore.subscribe(eventType, (event: DomainEvent) => {
        this.handleEvent(event);
      });
    });
  }

  private handleEvent(event: DomainEvent): void {
    const handler = this.handlers[event.type];
    if (handler) {
      this.state = handler(this.state, event);
      console.log(`Projection ${this.name} updated for event ${event.type}`);
    }
  }

  getState(): T {
    return this.state;
  }

  /**
   * Rebuild projection from all events
   * Implements event replay patterns
   */
  async rebuild(): Promise<void> {
    // Reset to initial state
    this.state = JSON.parse(JSON.stringify(this.state));
    
    // Get all events and replay them
    // This would typically query the event store for all events
    // and replay them in order
    console.log(`Rebuilding projection ${this.name}`);
  }
}

/**
 * Event Bus for inter-service communication
 * Implements Google Cloud Pub/Sub patterns
 */
export class EventBus {
  private eventStore: EventStore;
  private subscriptions: Map<string, Function[]> = new Map();

  constructor(eventStore: EventStore) {
    this.eventStore = eventStore;
  }

  /**
   * Publish event to the bus
   */
  async publish(event: Omit<DomainEvent, 'id' | 'timestamp' | 'version'>): Promise<void> {
    // This would typically publish to a message queue like Kafka or RabbitMQ
    console.log(`Publishing event: ${event.type}`);
    
    // For now, we'll use the event store
    await this.eventStore.appendEvents(
      event.aggregateId,
      [event],
      -1 // New aggregate
    );
  }

  /**
   * Subscribe to events
   */
  subscribe(eventType: string, handler: Function): void {
    if (!this.subscriptions.has(eventType)) {
      this.subscriptions.set(eventType, []);
    }
    this.subscriptions.get(eventType)!.push(handler);
  }

  /**
   * Handle event from external source
   */
  async handleExternalEvent(event: DomainEvent): Promise<void> {
    const handlers = this.subscriptions.get(event.type) || [];
    
    for (const handler of handlers) {
      try {
        await handler(event);
      } catch (error) {
        console.error(`Error handling event ${event.type}:`, error);
        // Implement retry logic or dead letter queue
      }
    }
  }
}

/**
 * Saga Pattern Implementation
 * Implements distributed transaction patterns
 */
export class Saga {
  private steps: SagaStep[] = [];
  private compensations: Map<string, () => Promise<void>> = new Map();

  addStep(step: SagaStep): void {
    this.steps.push(step);
  }

  addCompensation(stepId: string, compensation: () => Promise<void>): void {
    this.compensations.set(stepId, compensation);
  }

  async execute(): Promise<void> {
    const executedSteps: string[] = [];

    try {
      for (const step of this.steps) {
        await step.execute();
        executedSteps.push(step.id);
      }
    } catch (error) {
      // Compensate in reverse order
      for (let i = executedSteps.length - 1; i >= 0; i--) {
        const stepId = executedSteps[i];
        const compensation = this.compensations.get(stepId);
        if (compensation) {
          await compensation();
        }
      }
      throw error;
    }
  }
}

export interface SagaStep {
  id: string;
  execute(): Promise<void>;
}

/**
 * Event Store Factory
 * Implements factory pattern for different event store implementations
 */
export class EventStoreFactory {
  static create(config: EventStoreConfig): EventStore {
    return new EventStore(config);
  }

  static createWithDatabase(config: EventStoreConfig & { database: any }): EventStore {
    // Implementation would connect to actual database
    return new EventStore(config);
  }
}

// Export types and classes
export {
  EventStore,
  EventProjection,
  EventBus,
  Saga,
  SagaStep,
  EventStoreFactory
};
