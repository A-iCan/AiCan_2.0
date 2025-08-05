import { CreateTaskUseCase } from '../CreateTaskUseCase';
import { ITaskRepository } from '../../../domain/interfaces/ITaskRepository';
import { Task } from '../../../domain/entities/Task';
import { TaskValidationError } from '../../../domain/errors/TaskErrors';

describe('CreateTaskUseCase', () => {
  let mockRepository: jest.Mocked<ITaskRepository>;
  let useCase: CreateTaskUseCase;

  beforeEach(() => {
    mockRepository = {
      findById: jest.fn(),
      findByQuery: jest.fn(),
      save: jest.fn(),
      delete: jest.fn(),
    };
    useCase = new CreateTaskUseCase(mockRepository);
  });

  it('should create a task with valid data', async () => {
    const taskData = {
      title: 'New Task',
      description: 'Task description',
      priority: 'HIGH',
      dueDate: '2024-12-31',
      userId: 'user123',
      projectId: 'project123',
      tagIds: ['tag1', 'tag2'],
    };

    mockRepository.save.mockImplementation(async (task) => task);

    const result = await useCase.execute(taskData);

    expect(result).toBeInstanceOf(Task);
    expect(result.title).toBe('New Task');
    expect(result.description).toBe('Task description');
    expect(result.priority.value).toBe('HIGH');
    expect(result.status.value).toBe('TODO');
    expect(result.userId).toBe('user123');
    expect(result.projectId).toBe('project123');
    expect(result.tagIds).toEqual(['tag1', 'tag2']);
    expect(mockRepository.save).toHaveBeenCalledTimes(1);
  });

  it('should create task with default priority when not specified', async () => {
    const taskData = {
      title: 'New Task',
      userId: 'user123',
    };

    mockRepository.save.mockImplementation(async (task) => task);

    const result = await useCase.execute(taskData);

    expect(result.priority.value).toBe('MEDIUM');
  });

  it('should trim title and description', async () => {
    const taskData = {
      title: '  New Task  ',
      description: '  Description  ',
      userId: 'user123',
    };

    mockRepository.save.mockImplementation(async (task) => task);

    const result = await useCase.execute(taskData);

    expect(result.title).toBe('New Task');
    expect(result.description).toBe('Description');
  });

  it('should throw error for empty title', async () => {
    const taskData = {
      title: '',
      userId: 'user123',
    };

    await expect(useCase.execute(taskData)).rejects.toThrow(TaskValidationError);
    await expect(useCase.execute(taskData)).rejects.toThrow('Task title is required');
  });

  it('should throw error for missing userId', async () => {
    const taskData = {
      title: 'New Task',
      userId: '',
    };

    await expect(useCase.execute(taskData)).rejects.toThrow(TaskValidationError);
    await expect(useCase.execute(taskData)).rejects.toThrow('User ID is required');
  });

  it('should throw error for invalid due date', async () => {
    const taskData = {
      title: 'New Task',
      userId: 'user123',
      dueDate: 'invalid-date',
    };

    await expect(useCase.execute(taskData)).rejects.toThrow(TaskValidationError);
    await expect(useCase.execute(taskData)).rejects.toThrow('Invalid due date format');
  });

  it('should throw error for invalid priority', async () => {
    const taskData = {
      title: 'New Task',
      userId: 'user123',
      priority: 'INVALID',
    };

    await expect(useCase.execute(taskData)).rejects.toThrow('Invalid task priority: INVALID');
  });

  it('should handle repository errors', async () => {
    const taskData = {
      title: 'New Task',
      userId: 'user123',
    };

    const error = new Error('Database connection failed');
    mockRepository.save.mockRejectedValue(error);

    await expect(useCase.execute(taskData)).rejects.toThrow('Database connection failed');
  });
});