import { Task, CreateTaskRequest, UpdateTaskRequest, TaskStatus } from '../models/Task';

export interface TaskRepository {
  findById(id: string): Promise<Task | null>;
  findAll(): Promise<Task[]>;
  findByProjectId(projectId: string): Promise<Task[]>;
  findByAssigneeId(assigneeId: string): Promise<Task[]>;
  findByStatus(status: TaskStatus): Promise<Task[]>;
  create(request: CreateTaskRequest): Promise<Task>;
  update(request: UpdateTaskRequest): Promise<Task>;
  delete(id: string): Promise<void>;
  search(query: string): Promise<Task[]>;
}

export interface TaskFilters {
  readonly projectId?: string;
  readonly assigneeId?: string;
  readonly status?: TaskStatus;
  readonly priority?: string;
  readonly tags?: readonly string[];
  readonly dueDateFrom?: Date;
  readonly dueDateTo?: Date;
}

export interface TaskSearchOptions {
  readonly filters?: TaskFilters;
  readonly sortBy?: 'createdAt' | 'updatedAt' | 'dueDate' | 'priority';
  readonly sortOrder?: 'asc' | 'desc';
  readonly limit?: number;
  readonly offset?: number;
}