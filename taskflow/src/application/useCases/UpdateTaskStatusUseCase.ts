import { Task } from '../../domain/entities/Task';
import { TaskStatus } from '../../domain/valueObjects/TaskStatus';
import { ITaskRepository } from '../../domain/interfaces/ITaskRepository';
import {
  TaskNotFoundError,
  InvalidTaskStateTransitionError,
  UnauthorizedTaskAccessError,
} from '../../domain/errors/TaskErrors';

export interface UpdateTaskStatusDTO {
  taskId: string;
  status: string;
  userId: string;
}

export class UpdateTaskStatusUseCase {
  constructor(private readonly taskRepository: ITaskRepository) {}

  async execute(dto: UpdateTaskStatusDTO): Promise<Task> {
    // Find the task
    const task = await this.taskRepository.findById(dto.taskId);
    if (!task) {
      throw new TaskNotFoundError(dto.taskId);
    }

    // Check authorization
    if (task.userId !== dto.userId) {
      throw new UnauthorizedTaskAccessError(dto.taskId, dto.userId);
    }

    // Create new status value object
    const newStatus = TaskStatus.create(dto.status as any);

    // Try to update status (will throw if transition is invalid)
    try {
      const updatedTask = task.updateStatus(newStatus);
      return await this.taskRepository.save(updatedTask);
    } catch (error) {
      if (error instanceof Error && error.message.includes('Cannot transition')) {
        throw new InvalidTaskStateTransitionError(
          task.status.value,
          newStatus.value
        );
      }
      throw error;
    }
  }
}