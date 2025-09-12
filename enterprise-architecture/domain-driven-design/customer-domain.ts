/**
 * Customer Domain Implementation
 * Based on Salesforce and HubSpot CRM patterns
 * Implements Domain-Driven Design for enterprise microservices
 */

import { EventStore, DomainEvent } from '../event-driven-microservices/event-store';
import { Command, BaseCommandHandler, CommandResult } from '../cqrs/command-handler';
import { Query, BaseQueryHandler, QueryResult } from '../cqrs/query-handler';

// Domain Events
export interface CustomerCreatedEvent extends DomainEvent {
  type: 'CustomerCreated';
  data: {
    customerId: string;
    firstName: string;
    lastName: string;
    email: string;
    phone?: string;
    company?: string;
    source: string;
  };
}

export interface CustomerUpdatedEvent extends DomainEvent {
  type: 'CustomerUpdated';
  data: {
    customerId: string;
    changes: Partial<CustomerData>;
  };
}

export interface CustomerDeletedEvent extends DomainEvent {
  type: 'CustomerDeleted';
  data: {
    customerId: string;
    reason: string;
  };
}

export interface CustomerStatusChangedEvent extends DomainEvent {
  type: 'CustomerStatusChanged';
  data: {
    customerId: string;
    oldStatus: CustomerStatus;
    newStatus: CustomerStatus;
    reason: string;
  };
}

// Value Objects
export interface CustomerData {
  firstName: string;
  lastName: string;
  email: string;
  phone?: string;
  company?: string;
  address?: Address;
  preferences?: CustomerPreferences;
  tags: string[];
  source: string;
  status: CustomerStatus;
  createdAt: Date;
  updatedAt: Date;
}

export interface Address {
  street: string;
  city: string;
  state: string;
  zipCode: string;
  country: string;
}

export interface CustomerPreferences {
  communicationMethod: 'email' | 'phone' | 'sms';
  timezone: string;
  language: string;
  marketingOptIn: boolean;
}

export enum CustomerStatus {
  ACTIVE = 'active',
  INACTIVE = 'inactive',
  SUSPENDED = 'suspended',
  DELETED = 'deleted'
}

// Aggregate Root
export class Customer {
  private id: string;
  private data: CustomerData;
  private version: number;
  private uncommittedEvents: DomainEvent[] = [];

  constructor(id: string, data: CustomerData, version: number = 0) {
    this.id = id;
    this.data = data;
    this.version = version;
  }

  static create(
    id: string,
    firstName: string,
    lastName: string,
    email: string,
    source: string,
    phone?: string,
    company?: string
  ): Customer {
    const customer = new Customer(id, {
      firstName,
      lastName,
      email,
      phone,
      company,
      source,
      status: CustomerStatus.ACTIVE,
      tags: [],
      createdAt: new Date(),
      updatedAt: new Date()
    });

    customer.addEvent({
      id: '',
      type: 'CustomerCreated',
      aggregateId: id,
      aggregateType: 'Customer',
      version: 0,
      timestamp: new Date(),
      data: {
        customerId: id,
        firstName,
        lastName,
        email,
        phone,
        company,
        source
      },
      metadata: {
        correlationId: '',
        source: 'CustomerDomain'
      }
    });

    return customer;
  }

  update(changes: Partial<CustomerData>): void {
    const oldData = { ...this.data };
    this.data = { ...this.data, ...changes, updatedAt: new Date() };

    this.addEvent({
      id: '',
      type: 'CustomerUpdated',
      aggregateId: this.id,
      aggregateType: 'Customer',
      version: this.version + 1,
      timestamp: new Date(),
      data: {
        customerId: this.id,
        changes
      },
      metadata: {
        correlationId: '',
        source: 'CustomerDomain'
      }
    });
  }

  changeStatus(newStatus: CustomerStatus, reason: string): void {
    const oldStatus = this.data.status;
    this.data.status = newStatus;
    this.data.updatedAt = new Date();

    this.addEvent({
      id: '',
      type: 'CustomerStatusChanged',
      aggregateId: this.id,
      aggregateType: 'Customer',
      version: this.version + 1,
      timestamp: new Date(),
      data: {
        customerId: this.id,
        oldStatus,
        newStatus,
        reason
      },
      metadata: {
        correlationId: '',
        source: 'CustomerDomain'
      }
    });
  }

  delete(reason: string): void {
    this.data.status = CustomerStatus.DELETED;
    this.data.updatedAt = new Date();

    this.addEvent({
      id: '',
      type: 'CustomerDeleted',
      aggregateId: this.id,
      aggregateType: 'Customer',
      version: this.version + 1,
      timestamp: new Date(),
      data: {
        customerId: this.id,
        reason
      },
      metadata: {
        correlationId: '',
        source: 'CustomerDomain'
      }
    });
  }

  addTag(tag: string): void {
    if (!this.data.tags.includes(tag)) {
      this.data.tags.push(tag);
      this.data.updatedAt = new Date();
    }
  }

  removeTag(tag: string): void {
    this.data.tags = this.data.tags.filter(t => t !== tag);
    this.data.updatedAt = new Date();
  }

  private addEvent(event: DomainEvent): void {
    this.uncommittedEvents.push(event);
  }

  getUncommittedEvents(): DomainEvent[] {
    return [...this.uncommittedEvents];
  }

  markEventsAsCommitted(): void {
    this.uncommittedEvents = [];
    this.version += this.uncommittedEvents.length;
  }

  // Getters
  getId(): string { return this.id; }
  getData(): CustomerData { return { ...this.data }; }
  getVersion(): number { return this.version; }
  getStatus(): CustomerStatus { return this.data.status; }
  getEmail(): string { return this.data.email; }
  getFullName(): string { return `${this.data.firstName} ${this.data.lastName}`; }
}

// Commands
export interface CreateCustomerCommand extends Command {
  type: 'CreateCustomer';
  data: {
    customerId: string;
    firstName: string;
    lastName: string;
    email: string;
    phone?: string;
    company?: string;
    source: string;
  };
}

export interface UpdateCustomerCommand extends Command {
  type: 'UpdateCustomer';
  data: {
    customerId: string;
    changes: Partial<CustomerData>;
  };
}

export interface DeleteCustomerCommand extends Command {
  type: 'DeleteCustomer';
  data: {
    customerId: string;
    reason: string;
  };
}

export interface ChangeCustomerStatusCommand extends Command {
  type: 'ChangeCustomerStatus';
  data: {
    customerId: string;
    status: CustomerStatus;
    reason: string;
  };
}

// Command Handlers
export class CreateCustomerCommandHandler extends BaseCommandHandler<CreateCustomerCommand> {
  async handle(command: CreateCustomerCommand): Promise<CommandResult> {
    const { customerId, firstName, lastName, email, phone, company, source } = command.data;

    // Validate email uniqueness
    const existingCustomer = await this.findCustomerByEmail(email);
    if (existingCustomer) {
      throw new Error(`Customer with email ${email} already exists`);
    }

    // Create customer aggregate
    const customer = Customer.create(
      customerId,
      firstName,
      lastName,
      email,
      source,
      phone,
      company
    );

    // Append events
    const events = customer.getUncommittedEvents();
    await this.appendEvents(customerId, events);
    customer.markEventsAsCommitted();

    return {
      success: true,
      aggregateId: customerId,
      version: customer.getVersion(),
      events
    };
  }

  private async findCustomerByEmail(email: string): Promise<Customer | null> {
    // Implementation would query the database
    return null; // Placeholder
  }
}

export class UpdateCustomerCommandHandler extends BaseCommandHandler<UpdateCustomerCommand> {
  async handle(command: UpdateCustomerCommand): Promise<CommandResult> {
    const { customerId, changes } = command.data;

    // Load customer aggregate
    const customer = await this.loadCustomer(customerId);
    if (!customer) {
      throw new Error(`Customer ${customerId} not found`);
    }

    // Update customer
    customer.update(changes);

    // Append events
    const events = customer.getUncommittedEvents();
    await this.appendEvents(customerId, events);
    customer.markEventsAsCommitted();

    return {
      success: true,
      aggregateId: customerId,
      version: customer.getVersion(),
      events
    };
  }

  private async loadCustomer(customerId: string): Promise<Customer | null> {
    // Implementation would load from event store
    return null; // Placeholder
  }
}

// Queries
export interface GetCustomerQuery extends Query {
  type: 'GetCustomer';
  parameters: {
    customerId: string;
  };
}

export interface SearchCustomersQuery extends Query {
  type: 'SearchCustomers';
  parameters: {
    searchTerm?: string;
    status?: CustomerStatus;
    tags?: string[];
    page?: number;
    pageSize?: number;
  };
}

export interface GetCustomerByEmailQuery extends Query {
  type: 'GetCustomerByEmail';
  parameters: {
    email: string;
  };
}

// Query Handlers
export class GetCustomerQueryHandler extends BaseQueryHandler<GetCustomerQuery, CustomerData> {
  async handle(query: GetCustomerQuery): Promise<QueryResult<CustomerData>> {
    const { customerId } = query.parameters;
    
    // Check cache first
    const cacheKey = this.generateCacheKey(query);
    const cached = await this.getFromCache<CustomerData>(cacheKey);
    if (cached) {
      return {
        data: cached,
        metadata: {
          queryId: query.id,
          executionTime: 0,
          cacheHit: true
        }
      };
    }

    // Load customer from database
    const customer = await this.loadCustomer(customerId);
    if (!customer) {
      throw new Error(`Customer ${customerId} not found`);
    }

    const customerData = customer.getData();
    
    // Cache the result
    await this.setCache(cacheKey, customerData);

    return {
      data: customerData,
      metadata: {
        queryId: query.id,
        executionTime: 0,
        cacheHit: false
      }
    };
  }

  private async loadCustomer(customerId: string): Promise<Customer | null> {
    // Implementation would load from database
    return null; // Placeholder
  }
}

export class SearchCustomersQueryHandler extends BaseQueryHandler<SearchCustomersQuery, CustomerData[]> {
  async handle(query: SearchCustomersQuery): Promise<QueryResult<CustomerData[]>> {
    const { searchTerm, status, tags, page = 1, pageSize = 20 } = query.parameters;
    
    // Check cache first
    const cacheKey = this.generateCacheKey(query);
    const cached = await this.getFromCache<CustomerData[]>(cacheKey);
    if (cached) {
      return {
        data: cached,
        totalCount: cached.length,
        page,
        pageSize,
        hasMore: false,
        metadata: {
          queryId: query.id,
          executionTime: 0,
          cacheHit: true
        }
      };
    }

    // Search customers in database
    const customers = await this.searchCustomers(searchTerm, status, tags, page, pageSize);
    const totalCount = await this.getCustomerCount(searchTerm, status, tags);
    
    // Cache the result
    await this.setCache(cacheKey, customers);

    return {
      data: customers,
      totalCount,
      page,
      pageSize,
      hasMore: (page * pageSize) < totalCount,
      metadata: {
        queryId: query.id,
        executionTime: 0,
        cacheHit: false
      }
    };
  }

  private async searchCustomers(
    searchTerm?: string,
    status?: CustomerStatus,
    tags?: string[],
    page?: number,
    pageSize?: number
  ): Promise<CustomerData[]> {
    // Implementation would search database
    return []; // Placeholder
  }

  private async getCustomerCount(
    searchTerm?: string,
    status?: CustomerStatus,
    tags?: string[]
  ): Promise<number> {
    // Implementation would count in database
    return 0; // Placeholder
  }
}

// Domain Service
export class CustomerDomainService {
  private eventStore: EventStore;

  constructor(eventStore: EventStore) {
    this.eventStore = eventStore;
  }

  async isEmailUnique(email: string): Promise<boolean> {
    // Implementation would check email uniqueness
    return true; // Placeholder
  }

  async getCustomerStats(): Promise<{
    total: number;
    active: number;
    inactive: number;
    suspended: number;
  }> {
    // Implementation would calculate statistics
    return {
      total: 0,
      active: 0,
      inactive: 0,
      suspended: 0
    };
  }

  async getCustomersBySource(source: string): Promise<CustomerData[]> {
    // Implementation would query by source
    return [];
  }
}

// Repository Interface
export interface CustomerRepository {
  save(customer: Customer): Promise<void>;
  findById(id: string): Promise<Customer | null>;
  findByEmail(email: string): Promise<Customer | null>;
  search(criteria: SearchCriteria): Promise<Customer[]>;
  delete(id: string): Promise<void>;
}

export interface SearchCriteria {
  searchTerm?: string;
  status?: CustomerStatus;
  tags?: string[];
  source?: string;
  page?: number;
  pageSize?: number;
}

// Export all types and classes
export {
  Customer,
  CustomerData,
  CustomerStatus,
  CustomerCreatedEvent,
  CustomerUpdatedEvent,
  CustomerDeletedEvent,
  CustomerStatusChangedEvent,
  CreateCustomerCommand,
  UpdateCustomerCommand,
  DeleteCustomerCommand,
  ChangeCustomerStatusCommand,
  CreateCustomerCommandHandler,
  UpdateCustomerCommandHandler,
  GetCustomerQuery,
  SearchCustomersQuery,
  GetCustomerByEmailQuery,
  GetCustomerQueryHandler,
  SearchCustomersQueryHandler,
  CustomerDomainService,
  CustomerRepository,
  SearchCriteria
};
