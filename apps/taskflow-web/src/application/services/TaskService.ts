import { Task, CreateTaskRequest, UpdateTaskRequest, TaskStatus } from '../../domain/models/Task';
import { TaskRepository, TaskFilters, TaskSearchOptions } from '../../domain/interfaces/TaskRepository';

export class TaskService {
  constructor(private readonly taskRepository: TaskRepository) {}

  async getTaskById(id: string): Promise<Task | null> {
    return await this.taskRepository.findById(id);
  }

  async getAllTasks(): Promise<Task[]> {
    return await this.taskRepository.findAll();
  }

  async getTasksByProject(projectId: string): Promise<Task[]> {
    return await this.taskRepository.findByProjectId(projectId);
  }

  async getTasksByAssignee(assigneeId: string): Promise<Task[]> {
    return await this.taskRepository.findByAssigneeId(assigneeId);
  }

  async getTasksByStatus(status: TaskStatus): Promise<Task[]> {
    return await this.taskRepository.findByStatus(status);
  }

  async createTask(request: CreateTaskRequest): Promise<Task> {
    this.validateCreateTaskRequest(request);
    return await this.taskRepository.create(request);
  }

  async updateTask(request: UpdateTaskRequest): Promise<Task> {
    this.validateUpdateTaskRequest(request);
    const existingTask = await this.taskRepository.findById(request.id);
    if (!existingTask) {
      throw new Error(`Task with id ${request.id} not found`);
    }
    return await this.taskRepository.update(request);
  }

  async deleteTask(id: string): Promise<void> {
    const existingTask = await this.taskRepository.findById(id);
    if (!existingTask) {
      throw new Error(`Task with id ${id} not found`);
    }
    await this.taskRepository.delete(id);
  }

  async searchTasks(query: string): Promise<Task[]> {
    if (!query.trim()) {
      return [];
    }
    return await this.taskRepository.search(query);
  }

  private validateCreateTaskRequest(request: CreateTaskRequest): void {
    if (!request.title.trim()) {
      throw new Error('Task title is required');
    }
    if (!request.projectId.trim()) {
      throw new Error('Project ID is required');
    }
  }

  private validateUpdateTaskRequest(request: UpdateTaskRequest): void {
    if (!request.id.trim()) {
      throw new Error('Task ID is required');
    }
    if (request.title !== undefined && !request.title.trim()) {
      throw new Error('Task title cannot be empty');
    }
  }
}