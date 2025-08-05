import { TaskService } from '../TaskService';
import { ITaskRepository } from '../../repositories/ITaskRepository';
import { Task, TaskStatus, TaskPriority, CreateTaskInput, UpdateTaskInput } from '@/types/task';

describe('TaskService', () => {
  let taskService: TaskService;
  let mockRepository: jest.Mocked<ITaskRepository>;

  const mockTask: Task = {
    id: '1',
    title: 'Test Task',
    description: 'Test Description',
    status: TaskStatus.TODO,
    priority: TaskPriority.MEDIUM,
    userId: 'user1',
    createdAt: new Date(),
    updatedAt: new Date(),
  };

  beforeEach(() => {
    mockRepository = {
      findAll: jest.fn(),
      findById: jest.fn(),
      findByProject: jest.fn(),
      create: jest.fn(),
      update: jest.fn(),
      delete: jest.fn(),
    };
    taskService = new TaskService(mockRepository);
  });

  describe('getUserTasks', () => {
    it('should return all tasks for a user', async () => {
      const tasks = [mockTask];
      mockRepository.findAll.mockResolvedValue(tasks);

      const result = await taskService.getUserTasks('user1');

      expect(result).toEqual(tasks);
      expect(mockRepository.findAll).toHaveBeenCalledWith('user1');
    });
  });

  describe('getTaskById', () => {
    it('should return a task by id', async () => {
      mockRepository.findById.mockResolvedValue(mockTask);

      const result = await taskService.getTaskById('1');

      expect(result).toEqual(mockTask);
      expect(mockRepository.findById).toHaveBeenCalledWith('1');
    });

    it('should return null if task not found', async () => {
      mockRepository.findById.mockResolvedValue(null);

      const result = await taskService.getTaskById('999');

      expect(result).toBeNull();
    });
  });

  describe('createTask', () => {
    it('should create a task with valid input', async () => {
      const input: CreateTaskInput = {
        title: 'New Task',
        description: 'New Description',
        priority: TaskPriority.HIGH,
      };
      mockRepository.create.mockResolvedValue({ ...mockTask, ...input });

      const result = await taskService.createTask('user1', input);

      expect(result.title).toBe(input.title);
      expect(mockRepository.create).toHaveBeenCalledWith('user1', input);
    });

    it('should throw error if title is empty', async () => {
      const input: CreateTaskInput = {
        title: '',
      };

      await expect(taskService.createTask('user1', input)).rejects.toThrow(
        'Task title is required'
      );
    });

    it('should throw error if title is too long', async () => {
      const input: CreateTaskInput = {
        title: 'a'.repeat(201),
      };

      await expect(taskService.createTask('user1', input)).rejects.toThrow(
        'Task title must be less than 200 characters'
      );
    });

    it('should throw error if description is too long', async () => {
      const input: CreateTaskInput = {
        title: 'Valid Title',
        description: 'a'.repeat(1001),
      };

      await expect(taskService.createTask('user1', input)).rejects.toThrow(
        'Task description must be less than 1000 characters'
      );
    });

    it('should throw error if due date is in the past', async () => {
      const yesterday = new Date();
      yesterday.setDate(yesterday.getDate() - 1);
      
      const input: CreateTaskInput = {
        title: 'Valid Title',
        dueDate: yesterday,
      };

      await expect(taskService.createTask('user1', input)).rejects.toThrow(
        'Due date cannot be in the past'
      );
    });
  });

  describe('updateTask', () => {
    it('should update a task with valid input', async () => {
      const input: UpdateTaskInput = {
        title: 'Updated Title',
        status: TaskStatus.IN_PROGRESS,
      };
      const updatedTask = { ...mockTask, ...input };
      
      mockRepository.findById.mockResolvedValue(mockTask);
      mockRepository.update.mockResolvedValue(updatedTask);

      const result = await taskService.updateTask('1', input);

      expect(result).toEqual(updatedTask);
      expect(mockRepository.update).toHaveBeenCalledWith('1', input);
    });

    it('should throw error if task not found', async () => {
      mockRepository.findById.mockResolvedValue(null);

      await expect(
        taskService.updateTask('999', { title: 'Updated' })
      ).rejects.toThrow('Task not found');
    });

    it('should throw error if updating to empty title', async () => {
      mockRepository.findById.mockResolvedValue(mockTask);

      await expect(
        taskService.updateTask('1', { title: '' })
      ).rejects.toThrow('Task title cannot be empty');
    });

    it('should throw error if marking as done without review', async () => {
      mockRepository.findById.mockResolvedValue(mockTask);

      await expect(
        taskService.updateTask('1', { status: TaskStatus.DONE })
      ).rejects.toThrow('Task must be in review before marking as done');
    });
  });

  describe('deleteTask', () => {
    it('should delete a task', async () => {
      mockRepository.findById.mockResolvedValue(mockTask);

      await taskService.deleteTask('1');

      expect(mockRepository.delete).toHaveBeenCalledWith('1');
    });

    it('should throw error if task not found', async () => {
      mockRepository.findById.mockResolvedValue(null);

      await expect(taskService.deleteTask('999')).rejects.toThrow(
        'Task not found'
      );
    });
  });

  describe('moveTaskToStatus', () => {
    it('should update task status', async () => {
      const reviewTask = { ...mockTask, status: TaskStatus.REVIEW };
      mockRepository.findById.mockResolvedValue(reviewTask);
      mockRepository.update.mockResolvedValue({
        ...reviewTask,
        status: TaskStatus.DONE,
      });

      const result = await taskService.moveTaskToStatus('1', TaskStatus.DONE);

      expect(result.status).toBe(TaskStatus.DONE);
      expect(mockRepository.update).toHaveBeenCalledWith('1', {
        status: TaskStatus.DONE,
      });
    });
  });
});