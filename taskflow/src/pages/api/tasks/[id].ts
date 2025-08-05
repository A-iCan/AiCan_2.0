import { NextApiRequest, NextApiResponse } from 'next';
import { PrismaClient } from '@prisma/client';
import { PrismaTaskRepository } from '@/infrastructure/repositories/PrismaTaskRepository';
import { UpdateTaskStatusUseCase } from '@/application/useCases/UpdateTaskStatusUseCase';
import { TaskNotFoundError, UnauthorizedTaskAccessError } from '@/domain/errors/TaskErrors';

const prisma = new PrismaClient();
const taskRepository = new PrismaTaskRepository(prisma);
const updateTaskStatusUseCase = new UpdateTaskStatusUseCase(taskRepository);

export default async function handler(
  req: NextApiRequest,
  res: NextApiResponse
) {
  try {
    const { id } = req.query;
    
    if (!id || typeof id !== 'string') {
      return res.status(400).json({ error: 'Task ID is required' });
    }

    switch (req.method) {
      case 'GET':
        return await handleGetTask(id, res);
      case 'PUT':
        return await handleUpdateTask(id, req, res);
      case 'DELETE':
        return await handleDeleteTask(id, res);
      default:
        res.setHeader('Allow', ['GET', 'PUT', 'DELETE']);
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

async function handleGetTask(id: string, res: NextApiResponse) {
  const task = await taskRepository.findById(id);
  
  if (!task) {
    return res.status(404).json({ error: 'Task not found' });
  }
  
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
    isOverdue: task.isOverdue(),
    isUrgent: task.isUrgent(),
  };
  
  return res.status(200).json({ task: serializedTask });
}

async function handleUpdateTask(
  id: string,
  req: NextApiRequest,
  res: NextApiResponse
) {
  const { status, userId } = req.body;
  
  try {
    // For now, we only support status updates via this endpoint
    if (status && userId) {
      const task = await updateTaskStatusUseCase.execute({
        taskId: id,
        status,
        userId,
      });
      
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
      
      return res.status(200).json({ task: serializedTask });
    }
    
    // For other updates, we would need more use cases
    return res.status(400).json({ error: 'Only status updates are currently supported' });
  } catch (error) {
    if (error instanceof TaskNotFoundError) {
      return res.status(404).json({ error: error.message });
    }
    if (error instanceof UnauthorizedTaskAccessError) {
      return res.status(403).json({ error: error.message });
    }
    throw error;
  }
}

async function handleDeleteTask(id: string, res: NextApiResponse) {
  try {
    // Check if task exists first
    const task = await taskRepository.findById(id);
    if (!task) {
      return res.status(404).json({ error: 'Task not found' });
    }
    
    await taskRepository.delete(id);
    return res.status(204).end();
  } catch (error) {
    if (error instanceof Error && error.message.includes('not found')) {
      return res.status(404).json({ error: 'Task not found' });
    }
    throw error;
  }
}