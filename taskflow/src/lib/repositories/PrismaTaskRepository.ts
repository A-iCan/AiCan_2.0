import { PrismaClient } from '@prisma/client';
import { ITaskRepository } from './ITaskRepository';
import { Task, CreateTaskInput, UpdateTaskInput } from '@/types/task';

export class PrismaTaskRepository implements ITaskRepository {
  constructor(private prisma: PrismaClient) {}

  async findAll(userId: string): Promise<Task[]> {
    const tasks = await this.prisma.task.findMany({
      where: { userId },
      include: { tags: true },
      orderBy: { createdAt: 'desc' },
    });
    return tasks.map(this.mapToTask);
  }

  async findById(id: string): Promise<Task | null> {
    const task = await this.prisma.task.findUnique({
      where: { id },
      include: { tags: true },
    });
    return task ? this.mapToTask(task) : null;
  }

  async findByProject(projectId: string): Promise<Task[]> {
    const tasks = await this.prisma.task.findMany({
      where: { projectId },
      include: { tags: true },
      orderBy: { createdAt: 'desc' },
    });
    return tasks.map(this.mapToTask);
  }

  async create(userId: string, data: CreateTaskInput): Promise<Task> {
    const { tagIds, ...taskData } = data;
    const task = await this.prisma.task.create({
      data: {
        ...taskData,
        userId,
        tags: tagIds ? {
          connect: tagIds.map(id => ({ id }))
        } : undefined,
      },
      include: { tags: true },
    });
    return this.mapToTask(task);
  }

  async update(id: string, data: UpdateTaskInput): Promise<Task> {
    const { tagIds, ...taskData } = data;
    const task = await this.prisma.task.update({
      where: { id },
      data: {
        ...taskData,
        tags: tagIds ? {
          set: tagIds.map(id => ({ id }))
        } : undefined,
      },
      include: { tags: true },
    });
    return this.mapToTask(task);
  }

  async delete(id: string): Promise<void> {
    await this.prisma.task.delete({
      where: { id },
    });
  }

  private mapToTask(prismaTask: any): Task {
    return {
      ...prismaTask,
      dueDate: prismaTask.dueDate ? new Date(prismaTask.dueDate) : undefined,
      createdAt: new Date(prismaTask.createdAt),
      updatedAt: new Date(prismaTask.updatedAt),
    };
  }
}