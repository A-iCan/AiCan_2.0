import { NextApiRequest, NextApiResponse } from 'next';
import { PrismaClient } from '@prisma/client';
import { PrismaTaskRepository } from '@/lib/repositories/PrismaTaskRepository';
import { TaskService } from '@/lib/services/TaskService';
import { UpdateTaskInput } from '@/types/task';

const prisma = new PrismaClient();
const taskRepository = new PrismaTaskRepository(prisma);
const taskService = new TaskService(taskRepository);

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
  const task = await taskService.getTaskById(id);
  
  if (!task) {
    return res.status(404).json({ error: 'Task not found' });
  }
  
  return res.status(200).json({ task });
}

async function handleUpdateTask(
  id: string,
  req: NextApiRequest,
  res: NextApiResponse
) {
  const updateData: UpdateTaskInput = req.body;
  
  try {
    const task = await taskService.updateTask(id, updateData);
    return res.status(200).json({ task });
  } catch (error) {
    if (error instanceof Error && error.message === 'Task not found') {
      return res.status(404).json({ error: 'Task not found' });
    }
    throw error;
  }
}

async function handleDeleteTask(id: string, res: NextApiResponse) {
  try {
    await taskService.deleteTask(id);
    return res.status(204).end();
  } catch (error) {
    if (error instanceof Error && error.message === 'Task not found') {
      return res.status(404).json({ error: 'Task not found' });
    }
    throw error;
  }
}