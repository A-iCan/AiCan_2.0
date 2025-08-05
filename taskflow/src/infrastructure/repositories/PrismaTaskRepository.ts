import { PrismaClient } from '@prisma/client';
import { Task } from '../../domain/entities/Task';
import { ITaskRepository, ITaskQuery } from '../../domain/interfaces/ITaskRepository';
import { TaskMapper } from '../mappers/TaskMapper';

export class PrismaTaskRepository implements ITaskRepository {
  constructor(private readonly prisma: PrismaClient) {}

  async findById(id: string): Promise<Task | null> {
    const prismaTask = await this.prisma.task.findUnique({
      where: { id },
      include: { tags: true },
    });

    if (!prismaTask) {
      return null;
    }

    return TaskMapper.toDomain(prismaTask);
  }

  async findByQuery(query: ITaskQuery): Promise<Task[]> {
    const whereClause: any = {};

    if (query.userId) {
      whereClause.userId = query.userId;
    }

    if (query.projectId) {
      whereClause.projectId = query.projectId;
    }

    if (query.status) {
      whereClause.status = query.status.value;
    }

    if (query.priority) {
      whereClause.priority = query.priority.value;
    }

    if (query.tagIds && query.tagIds.length > 0) {
      whereClause.tags = {
        some: {
          id: {
            in: query.tagIds,
          },
        },
      };
    }

    if (query.dueBefore || query.dueAfter) {
      whereClause.dueDate = {};
      if (query.dueBefore) {
        whereClause.dueDate.lte = query.dueBefore;
      }
      if (query.dueAfter) {
        whereClause.dueDate.gte = query.dueAfter;
      }
    }

    const prismaTasks = await this.prisma.task.findMany({
      where: whereClause,
      include: { tags: true },
      orderBy: { createdAt: 'desc' },
    });

    return prismaTasks.map((task) => TaskMapper.toDomain(task));
  }

  async save(task: Task): Promise<Task> {
    const existingTask = await this.prisma.task.findUnique({
      where: { id: task.id },
    });

    if (existingTask) {
      // Update existing task
      const updated = await this.prisma.task.update({
        where: { id: task.id },
        data: TaskMapper.toUpdatePersistence(task),
        include: { tags: true },
      });
      return TaskMapper.toDomain(updated);
    } else {
      // Create new task
      const created = await this.prisma.task.create({
        data: TaskMapper.toPersistence(task),
        include: { tags: true },
      });
      return TaskMapper.toDomain(created);
    }
  }

  async delete(id: string): Promise<void> {
    await this.prisma.task.delete({
      where: { id },
    });
  }
}