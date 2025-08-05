import { TaskService } from '../TaskService';
import { TaskRepository } from '../../../domain/interfaces/TaskRepository';
import { Task, TaskStatus, TaskPriority, CreateTaskRequest, UpdateTaskRequest } from '../../../domain/models/Task';

// Mock repository
class MockTaskRepository implements TaskRepository {
  private tasks: Task[] = [
    {
      id: '1',
      title: 'Test Task',
      description: 'Test description',
      status: TaskStatus.TODO,
      priority: TaskPriority.MEDIUM,
      assigneeId: 'user1',
      projectId: 'project1',
      createdAt: new Date('2024-01-01'),
      updatedAt: new Date('2024-01-01'),
      dueDate: new Date('2024-01-15'),
      tags: ['test']
    }
  ];

  async findById(id: string): Promise<Task | null> {
    return this.tasks.find(task => task.id === id) || null;
  }

  async findAll(): Promise<Task[]> {
    return [...this.tasks];
  }

  async findByProjectId(projectId: string): Promise<Task[]> {
    return this.tasks.filter(task => task.projectId === projectId);
  }

  async findByAssigneeId(assigneeId: string): Promise<Task[]> {
    return this.tasks.filter(task => task.assigneeId === assigneeId);
  }

  async findByStatus(status: TaskStatus): Promise<Task[]> {
    return this.tasks.filter(task => task.status === status);
  }

  async create(request: CreateTaskRequest): Promise<Task> {
    const newTask: Task = {
      id: 'new-id',
      title: request.title,
      description: request.description,
      status: TaskStatus.TODO,
      priority: request.priority,
      assigneeId: request.assigneeId || null,
      projectId: request.projectId,
      createdAt: new Date(),
      updatedAt: new Date(),
      dueDate: request.dueDate || null,
      tags: request.tags || []
    };
    this.tasks.push(newTask);
    return newTask;
  }

  async update(request: UpdateTaskRequest): Promise<Task> {
    const taskIndex = this.tasks.findIndex(task => task.id === request.id);
    if (taskIndex === -1) {
      throw new Error(`Task with id ${request.id} not found`);
    }

    const existingTask = this.tasks[taskIndex]!;
    const updatedTask: Task = {
      ...existingTask,
      title: request.title ?? existingTask.title,
      description: request.description ?? existingTask.description,
      status: request.status ?? existingTask.status,
      priority: request.priority ?? existingTask.priority,
      assigneeId: request.assigneeId ?? existingTask.assigneeId,
      dueDate: request.dueDate ?? existingTask.dueDate,
      tags: request.tags ?? existingTask.tags,
      updatedAt: new Date()
    };

    this.tasks[taskIndex] = updatedTask;
    return updatedTask;
  }

  async delete(id: string): Promise<void> {
    const taskIndex = this.tasks.findIndex(task => task.id === id);
    if (taskIndex === -1) {
      throw new Error(`Task with id ${id} not found`);
    }
    this.tasks.splice(taskIndex, 1);
  }

  async search(query: string): Promise<Task[]> {
    const lowercaseQuery = query.toLowerCase();
    return this.tasks.filter(task =>
      task.title.toLowerCase().includes(lowercaseQuery) ||
      task.description.toLowerCase().includes(lowercaseQuery)
    );
  }
}

describe('TaskService', () => {
  let taskService: TaskService;
  let mockRepository: MockTaskRepository;

  beforeEach(() => {
    mockRepository = new MockTaskRepository();
    taskService = new TaskService(mockRepository);
  });

  describe('getTaskById', () => {
    it('should return task when found', async () => {
      const task = await taskService.getTaskById('1');
      expect(task).toBeTruthy();
      expect(task?.id).toBe('1');
      expect(task?.title).toBe('Test Task');
    });

    it('should return null when task not found', async () => {
      const task = await taskService.getTaskById('non-existent');
      expect(task).toBeNull();
    });
  });

  describe('getAllTasks', () => {
    it('should return all tasks', async () => {
      const tasks = await taskService.getAllTasks();
      expect(tasks).toHaveLength(1);
      expect(tasks[0]?.title).toBe('Test Task');
    });
  });

  describe('getTasksByProject', () => {
    it('should return tasks for specific project', async () => {
      const tasks = await taskService.getTasksByProject('project1');
      expect(tasks).toHaveLength(1);
      expect(tasks[0]?.projectId).toBe('project1');
    });

    it('should return empty array for non-existent project', async () => {
      const tasks = await taskService.getTasksByProject('non-existent');
      expect(tasks).toHaveLength(0);
    });
  });

  describe('createTask', () => {
    it('should create task successfully', async () => {
      const request: CreateTaskRequest = {
        title: 'New Task',
        description: 'New description',
        priority: TaskPriority.HIGH,
        projectId: 'project1',
        assigneeId: 'user1',
        tags: ['new']
      };

      const task = await taskService.createTask(request);
      expect(task.title).toBe('New Task');
      expect(task.priority).toBe(TaskPriority.HIGH);
      expect(task.status).toBe(TaskStatus.TODO);
    });

    it('should throw error for empty title', async () => {
      const request: CreateTaskRequest = {
        title: '',
        description: 'Description',
        priority: TaskPriority.MEDIUM,
        projectId: 'project1'
      };

      await expect(taskService.createTask(request)).rejects.toThrow('Task title is required');
    });

    it('should throw error for empty project ID', async () => {
      const request: CreateTaskRequest = {
        title: 'Title',
        description: 'Description',
        priority: TaskPriority.MEDIUM,
        projectId: ''
      };

      await expect(taskService.createTask(request)).rejects.toThrow('Project ID is required');
    });
  });

  describe('updateTask', () => {
    it('should update task successfully', async () => {
      const request: UpdateTaskRequest = {
        id: '1',
        title: 'Updated Task',
        status: TaskStatus.IN_PROGRESS
      };

      const task = await taskService.updateTask(request);
      expect(task.title).toBe('Updated Task');
      expect(task.status).toBe(TaskStatus.IN_PROGRESS);
    });

    it('should throw error for non-existent task', async () => {
      const request: UpdateTaskRequest = {
        id: 'non-existent',
        title: 'Updated Task'
      };

      await expect(taskService.updateTask(request)).rejects.toThrow('Task with id non-existent not found');
    });

    it('should throw error for empty title update', async () => {
      const request: UpdateTaskRequest = {
        id: '1',
        title: ''
      };

      await expect(taskService.updateTask(request)).rejects.toThrow('Task title cannot be empty');
    });
  });

  describe('deleteTask', () => {
    it('should delete task successfully', async () => {
      await taskService.deleteTask('1');
      const task = await taskService.getTaskById('1');
      expect(task).toBeNull();
    });

    it('should throw error for non-existent task', async () => {
      await expect(taskService.deleteTask('non-existent')).rejects.toThrow('Task with id non-existent not found');
    });
  });

  describe('searchTasks', () => {
    it('should return matching tasks', async () => {
      const tasks = await taskService.searchTasks('Test');
      expect(tasks).toHaveLength(1);
      expect(tasks[0]?.title).toBe('Test Task');
    });

    it('should return empty array for empty query', async () => {
      const tasks = await taskService.searchTasks('');
      expect(tasks).toHaveLength(0);
    });

    it('should return empty array for no matches', async () => {
      const tasks = await taskService.searchTasks('NonExistent');
      expect(tasks).toHaveLength(0);
    });
  });
});