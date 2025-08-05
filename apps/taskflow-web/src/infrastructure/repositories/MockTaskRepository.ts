import { Task, CreateTaskRequest, UpdateTaskRequest, TaskStatus, TaskPriority } from '../../domain/models/Task';
import { TaskRepository } from '../../domain/interfaces/TaskRepository';

export class MockTaskRepository implements TaskRepository {
  private tasks: Task[] = [
    {
      id: '1',
      title: 'Design TaskFlow UI',
      description: 'Create wireframes and mockups for the TaskFlow application',
      status: TaskStatus.IN_PROGRESS,
      priority: TaskPriority.HIGH,
      assigneeId: 'user1',
      projectId: 'proj1',
      createdAt: new Date('2024-01-01'),
      updatedAt: new Date('2024-01-02'),
      dueDate: new Date('2024-01-15'),
      tags: ['design', 'ui', 'frontend']
    },
    {
      id: '2',
      title: 'Implement Task CRUD API',
      description: 'Build REST API endpoints for task management operations',
      status: TaskStatus.TODO,
      priority: TaskPriority.MEDIUM,
      assigneeId: 'user2',
      projectId: 'proj1',
      createdAt: new Date('2024-01-01'),
      updatedAt: new Date('2024-01-01'),
      dueDate: new Date('2024-01-20'),
      tags: ['backend', 'api', 'development']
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
      id: Math.random().toString(36).substr(2, 9),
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
      task.description.toLowerCase().includes(lowercaseQuery) ||
      task.tags.some(tag => tag.toLowerCase().includes(lowercaseQuery))
    );
  }
}