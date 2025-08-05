import { NextApiRequest, NextApiResponse } from 'next';
import { PrismaClient } from '@prisma/client';
import { PrismaTaskRepository } from '@/lib/repositories/PrismaTaskRepository';
import { TaskService } from '@/lib/services/TaskService';
import { CreateTaskInput } from '@/types/task';

const prisma = new PrismaClient();
const taskRepository = new PrismaTaskRepository(prisma);
const taskService = new TaskService(taskRepository);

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
  const { userId } = req.query;
  
  if (!userId || typeof userId !== 'string') {
    return res.status(400).json({ error: 'User ID is required' });
  }
  
  const tasks = await taskService.getUserTasks(userId);
  return res.status(200).json({ tasks });
}

async function handleCreateTask(req: NextApiRequest, res: NextApiResponse) {
  const { userId } = req.query;
  const taskData: CreateTaskInput = req.body;
  
  if (!userId || typeof userId !== 'string') {
    return res.status(400).json({ error: 'User ID is required' });
  }
  
  if (!taskData.title) {
    return res.status(400).json({ error: 'Task title is required' });
  }
  
  const task = await taskService.createTask(userId, taskData);
  return res.status(201).json({ task });
}