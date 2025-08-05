import { Task } from '../../domain/entities/Task';
import { TaskStatus } from '../../domain/valueObjects/TaskStatus';
import { TaskPriority } from '../../domain/valueObjects/TaskPriority';
import { ITaskRepository } from '../../domain/interfaces/ITaskRepository';
import { TaskValidationError } from '../../domain/errors/TaskErrors';

export interface CreateTaskDTO {
  title: string;
  description?: string;
  priority?: string;
  dueDate?: string;
  userId: string;
  projectId?: string;
  tagIds?: string[];
}

export class CreateTaskUseCase {
  constructor(private readonly taskRepository: ITaskRepository) {}

  async execute(dto: CreateTaskDTO): Promise<Task> {
    // Validate input
    if (!dto.title || dto.title.trim().length === 0) {
      throw new TaskValidationError('Task title is required');
    }

    if (!dto.userId) {
      throw new TaskValidationError('User ID is required');
    }

    // Create value objects
    const status = TaskStatus.TODO();
    const priority = dto.priority
      ? TaskPriority.create(dto.priority as any)
      : TaskPriority.MEDIUM();

    // Parse due date if provided
    const dueDate = dto.dueDate ? new Date(dto.dueDate) : undefined;
    if (dueDate && isNaN(dueDate.getTime())) {
      throw new TaskValidationError('Invalid due date format');
    }

    // Create task entity
    const task = Task.create({
      title: dto.title.trim(),
      description: dto.description?.trim(),
      status,
      priority,
      dueDate,
      userId: dto.userId,
      projectId: dto.projectId,
      tagIds: dto.tagIds || [],
    });

    // Save to repository
    return await this.taskRepository.save(task);
  }
}