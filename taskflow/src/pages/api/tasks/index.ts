import { NextApiRequest, NextApiResponse } from 'next';
import { PrismaClient } from '@prisma/client';
import { PrismaTaskRepository } from '@/infrastructure/repositories/PrismaTaskRepository';
import { CreateTaskUseCase } from '@/application/useCases/CreateTaskUseCase';
import { GetTasksByUserUseCase } from '@/application/useCases/GetTasksByUserUseCase';
import { TaskSchedulingService } from '@/domain/services/TaskSchedulingService';

const prisma = new PrismaClient();
const taskRepository = new PrismaTaskRepository(prisma);
const schedulingService = new TaskSchedulingService();
const createTaskUseCase = new CreateTaskUseCase(taskRepository);
const getTasksByUserUseCase = new GetTasksByUserUseCase(taskRepository, schedulingService);

export default async function handler(
  req: NextApiRequest,
  res: NextApiResponse
) {
  try {
    switch (req.method) {
      case 'GET':
        return await handleGetTasks(req, res);
      case 'POST':
        return await handleCreateTask(req, res);
      default:
        res.setHeader('Allow', ['GET', 'POST']);
        return res.status(405).json({ error: 'Method not allowed' });
    }
  } catch (error) {
    console.error('API Error:', error);
    return res.status(500).json({ 
      error: 'Internal server error',
      message: error instanceof Error ? error.message : 'Unknown error'
    });
  } finally {
    await prisma.$disconnect();
  }
}

async function handleGetTasks(req: NextApiRequest, res: NextApiResponse) {
  const { userId, includeCompleted, sortByPriority } = req.query;
  
  if (!userId || typeof userId !== 'string') {
    return res.status(400).json({ error: 'User ID is required' });
  }
  
  const result = await getTasksByUserUseCase.execute({
    userId,
    includeCompleted: includeCompleted === 'true',
    sortByPriority: sortByPriority !== 'false', // Default to true
  });
  
  // Convert domain entities to plain objects for JSON serialization
  const serializedResult = {
    tasks: result.tasks.map(task => ({
      id: task.id,
      title: task.title,
      description: task.description,
      status: task.status.value,
      priority: task.priority.value,
      dueDate: task.dueDate,
      userId: task.userId,
      projectId: task.projectId,
      tagIds: task.tagIds,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
      isOverdue: task.isOverdue(),
      isUrgent: task.isUrgent(),
    })),
    total: result.total,
    overdueTasks: result.overdueTasks.map(task => task.id),
    urgentTasks: result.urgentTasks.map(task => task.id),
  };
  
  return res.status(200).json(serializedResult);
}

async function handleCreateTask(req: NextApiRequest, res: NextApiResponse) {
  const taskData = req.body;
  
  try {
    const task = await createTaskUseCase.execute({
      title: taskData.title,
      description: taskData.description,
      priority: taskData.priority,
      dueDate: taskData.dueDate,
      userId: taskData.userId,
      projectId: taskData.projectId,
      tagIds: taskData.tagIds,
    });
    
    // Convert domain entity to plain object
    const serializedTask = {
      id: task.id,
      title: task.title,
      description: task.description,
      status: task.status.value,
      priority: task.priority.value,
      dueDate: task.dueDate,
      userId: task.userId,
      projectId: task.projectId,
      tagIds: task.tagIds,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    };
    
    return res.status(201).json({ task: serializedTask });
  } catch (error) {
    if (error instanceof Error && error.message.includes('required')) {
      return res.status(400).json({ error: error.message });
    }
    throw error;
  }
}