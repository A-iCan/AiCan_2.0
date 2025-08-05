import { ITaskRepository } from '../repositories/ITaskRepository';
import { Task, CreateTaskInput, UpdateTaskInput, TaskStatus } from '@/types/task';

export class TaskService {
  constructor(private taskRepository: ITaskRepository) {}

  async getUserTasks(userId: string): Promise<Task[]> {
    return this.taskRepository.findAll(userId);
  }

  async getTaskById(taskId: string): Promise<Task | null> {
    return this.taskRepository.findById(taskId);
  }

  async createTask(userId: string, input: CreateTaskInput): Promise<Task> {
    this.validateTaskInput(input);
    return this.taskRepository.create(userId, input);
  }

  async updateTask(taskId: string, input: UpdateTaskInput): Promise<Task> {
    const existingTask = await this.taskRepository.findById(taskId);
    if (!existingTask) {
      throw new Error('Task not found');
    }
    
    this.validateTaskUpdate(existingTask, input);
    return this.taskRepository.update(taskId, input);
  }

  async deleteTask(taskId: string): Promise<void> {
    const task = await this.taskRepository.findById(taskId);
    if (!task) {
      throw new Error('Task not found');
    }
    
    return this.taskRepository.delete(taskId);
  }

  async moveTaskToStatus(taskId: string, status: TaskStatus): Promise<Task> {
    return this.updateTask(taskId, { status });
  }

  private validateTaskInput(input: CreateTaskInput): void {
    if (!input.title || input.title.trim().length === 0) {
      throw new Error('Task title is required');
    }
    
    if (input.title.length > 200) {
      throw new Error('Task title must be less than 200 characters');
    }
    
    if (input.description && input.description.length > 1000) {
      throw new Error('Task description must be less than 1000 characters');
    }
    
    if (input.dueDate && input.dueDate < new Date()) {
      throw new Error('Due date cannot be in the past');
    }
  }

  private validateTaskUpdate(existingTask: Task, input: UpdateTaskInput): void {
    if (input.title !== undefined) {
      if (!input.title || input.title.trim().length === 0) {
        throw new Error('Task title cannot be empty');
      }
      if (input.title.length > 200) {
        throw new Error('Task title must be less than 200 characters');
      }
    }
    
    if (input.description !== undefined && input.description.length > 1000) {
      throw new Error('Task description must be less than 1000 characters');
    }
    
    if (input.status === TaskStatus.DONE && existingTask.status !== TaskStatus.REVIEW) {
      throw new Error('Task must be in review before marking as done');
    }
  }
}