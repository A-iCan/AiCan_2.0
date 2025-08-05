import { Task as PrismaTask, Prisma } from '@prisma/client';
import { Task } from '../../domain/entities/Task';
import { TaskStatus } from '../../domain/valueObjects/TaskStatus';
import { TaskPriority } from '../../domain/valueObjects/TaskPriority';

export class TaskMapper {
  static toDomain(prismaTask: PrismaTask & { tags?: { id: string }[] }): Task {
    const status = TaskStatus.create(prismaTask.status);
    const priority = TaskPriority.create(prismaTask.priority);
    const tagIds = prismaTask.tags?.map((tag) => tag.id) || [];

    return Task.create(
      {
        title: prismaTask.title,
        description: prismaTask.description || undefined,
        status,
        priority,
        dueDate: prismaTask.dueDate || undefined,
        userId: prismaTask.userId,
        projectId: prismaTask.projectId || undefined,
        tagIds,
      },
      prismaTask.id
    );
  }

  static toPersistence(task: Task): Prisma.TaskCreateInput {
    return {
      id: task.id,
      title: task.title,
      description: task.description,
      status: task.status.value,
      priority: task.priority.value,
      dueDate: task.dueDate,
      user: {
        connect: { id: task.userId },
      },
      project: task.projectId
        ? { connect: { id: task.projectId } }
        : undefined,
      tags: {
        connect: task.tagIds.map((id) => ({ id })),
      },
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    };
  }

  static toUpdatePersistence(task: Task): Prisma.TaskUpdateInput {
    return {
      title: task.title,
      description: task.description,
      status: task.status.value,
      priority: task.priority.value,
      dueDate: task.dueDate,
      project: task.projectId
        ? { connect: { id: task.projectId } }
        : { disconnect: true },
      tags: {
        set: task.tagIds.map((id) => ({ id })),
      },
      updatedAt: task.updatedAt,
    };
  }
}