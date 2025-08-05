import { Task } from '../../domain/entities/Task';
import { ITaskRepository } from '../../domain/interfaces/ITaskRepository';
import { TaskSchedulingService } from '../../domain/services/TaskSchedulingService';

export interface GetTasksByUserDTO {
  userId: string;
  includeCompleted?: boolean;
  sortByPriority?: boolean;
}

export interface TaskListResult {
  tasks: Task[];
  total: number;
  overdueTasks: Task[];
  urgentTasks: Task[];
}

export class GetTasksByUserUseCase {
  constructor(
    private readonly taskRepository: ITaskRepository,
    private readonly schedulingService: TaskSchedulingService
  ) {}

  async execute(dto: GetTasksByUserDTO): Promise<TaskListResult> {
    // Fetch all tasks for the user
    const allTasks = await this.taskRepository.findByQuery({
      userId: dto.userId,
    });

    // Filter tasks based on completion status
    let tasks = dto.includeCompleted
      ? allTasks
      : allTasks.filter((task) => !task.status.isCompleted());

    // Sort tasks if requested
    if (dto.sortByPriority) {
      tasks = this.schedulingService.suggestTaskOrder(tasks);
    }

    // Identify special task categories
    const overdueTasks = tasks.filter((task) => task.isOverdue());
    const urgentTasks = tasks.filter((task) => task.isUrgent());

    return {
      tasks,
      total: tasks.length,
      overdueTasks,
      urgentTasks,
    };
  }
}