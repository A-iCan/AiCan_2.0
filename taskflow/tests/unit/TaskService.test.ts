import { TaskService } from '@/lib/services/TaskService';
import { ITaskRepository } from '@/lib/repositories/ITaskRepository';
import { Task, TaskStatus, TaskPriority, CreateTaskInput, UpdateTaskInput } from '@/types/task';

// Mock repository implementation
class MockTaskRepository implements ITaskRepository {
  private tasks: Task[] = [];
  private nextId = 1;

  async findAll(userId: string): Promise<Task[]> {
    return this.tasks.filter(task => task.userId === userId);
  }

  async findById(id: string): Promise<Task | null> {
    return this.tasks.find(task => task.id === id) || null;
  }

  async findByProject(projectId: string): Promise<Task[]> {
    return this.tasks.filter(task => task.projectId === projectId);
  }

  async create(userId: string, data: CreateTaskInput): Promise<Task> {
    const task: Task = {
      id: `task-${this.nextId++}`,
      title: data.title,
      description: data.description,
      status: TaskStatus.TODO,
      priority: data.priority || TaskPriority.MEDIUM,
      dueDate: data.dueDate,
      userId,
      projectId: data.projectId,
      createdAt: new Date(),
      updatedAt: new Date(),
      tags: [],
    };
    this.tasks.push(task);
    return task;
  }

  async update(id: string, data: UpdateTaskInput): Promise<Task> {
    const taskIndex = this.tasks.findIndex(task => task.id === id);
    if (taskIndex === -1) {
      throw new Error('Task not found');
    }

    const updatedTask = {
      ...this.tasks[taskIndex],
      ...data,
      updatedAt: new Date(),
    };
    this.tasks[taskIndex] = updatedTask;
    return updatedTask;
  }

  async delete(id: string): Promise<void> {
    const taskIndex = this.tasks.findIndex(task => task.id === id);
    if (taskIndex === -1) {
      throw new Error('Task not found');
    }
    this.tasks.splice(taskIndex, 1);
  }

  // Test helper methods
  clear() {
    this.tasks = [];
    this.nextId = 1;
  }

  addTask(task: Task) {
    this.tasks.push(task);
  }
}

describe('TaskService', () => {
  let taskService: TaskService;
  let mockRepository: MockTaskRepository;

  beforeEach(() => {
    mockRepository = new MockTaskRepository();
    taskService = new TaskService(mockRepository);
  });

  afterEach(() => {
    mockRepository.clear();
  });

  describe('createTask', () => {
    it('should create a task with valid input', async () => {
      const userId = 'user-1';
      const input: CreateTaskInput = {
        title: 'Test Task',
        description: 'Test Description',
        priority: TaskPriority.HIGH,
      };

      const result = await taskService.createTask(userId, input);

      expect(result.title).toBe(input.title);
      expect(result.description).toBe(input.description);
      expect(result.priority).toBe(input.priority);
      expect(result.userId).toBe(userId);
      expect(result.status).toBe(TaskStatus.TODO);
    });

    it('should throw error for empty title', async () => {
      const userId = 'user-1';
      const input: CreateTaskInput = {
        title: '',
        priority: TaskPriority.MEDIUM,
      };

      await expect(taskService.createTask(userId, input)).rejects.toThrow('Task title is required');
    });

    it('should throw error for title too long', async () => {
      const userId = 'user-1';
      const input: CreateTaskInput = {
        title: 'a'.repeat(201),
        priority: TaskPriority.MEDIUM,
      };

      await expect(taskService.createTask(userId, input)).rejects.toThrow('Task title must be less than 200 characters');
    });

    it('should throw error for due date in the past', async () => {
      const userId = 'user-1';
      const yesterday = new Date();
      yesterday.setDate(yesterday.getDate() - 1);

      const input: CreateTaskInput = {
        title: 'Test Task',
        dueDate: yesterday,
        priority: TaskPriority.MEDIUM,
      };

      await expect(taskService.createTask(userId, input)).rejects.toThrow('Due date cannot be in the past');
    });
  });

  describe('updateTask', () => {
    it('should update task successfully', async () => {
      const task: Task = {
        id: 'task-1',
        title: 'Original Title',
        status: TaskStatus.TODO,
        priority: TaskPriority.MEDIUM,
        userId: 'user-1',
        createdAt: new Date(),
        updatedAt: new Date(),
      };
      mockRepository.addTask(task);

      const update: UpdateTaskInput = {
        title: 'Updated Title',
        status: TaskStatus.IN_PROGRESS,
      };

      const result = await taskService.updateTask('task-1', update);

      expect(result.title).toBe('Updated Title');
      expect(result.status).toBe(TaskStatus.IN_PROGRESS);
    });

    it('should throw error when task not found', async () => {
      const update: UpdateTaskInput = {
        title: 'Updated Title',
      };

      await expect(taskService.updateTask('non-existent', update)).rejects.toThrow('Task not found');
    });

    it('should throw error when trying to mark task as done without review', async () => {
      const task: Task = {
        id: 'task-1',
        title: 'Test Task',
        status: TaskStatus.IN_PROGRESS,
        priority: TaskPriority.MEDIUM,
        userId: 'user-1',
        createdAt: new Date(),
        updatedAt: new Date(),
      };
      mockRepository.addTask(task);

      const update: UpdateTaskInput = {
        status: TaskStatus.DONE,
      };

      await expect(taskService.updateTask('task-1', update)).rejects.toThrow('Task must be in review before marking as done');
    });
  });

  describe('moveTaskToStatus', () => {
    it('should update task status', async () => {
      const task: Task = {
        id: 'task-1',
        title: 'Test Task',
        status: TaskStatus.TODO,
        priority: TaskPriority.MEDIUM,
        userId: 'user-1',
        createdAt: new Date(),
        updatedAt: new Date(),
      };
      mockRepository.addTask(task);

      const result = await taskService.moveTaskToStatus('task-1', TaskStatus.IN_PROGRESS);

      expect(result.status).toBe(TaskStatus.IN_PROGRESS);
    });
  });

  describe('deleteTask', () => {
    it('should delete task successfully', async () => {
      const task: Task = {
        id: 'task-1',
        title: 'Test Task',
        status: TaskStatus.TODO,
        priority: TaskPriority.MEDIUM,
        userId: 'user-1',
        createdAt: new Date(),
        updatedAt: new Date(),
      };
      mockRepository.addTask(task);

      await taskService.deleteTask('task-1');

      const found = await mockRepository.findById('task-1');
      expect(found).toBeNull();
    });

    it('should throw error when task not found', async () => {
      await expect(taskService.deleteTask('non-existent')).rejects.toThrow('Task not found');
    });
  });
});