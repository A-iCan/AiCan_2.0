import { Task } from '../Task';
import { TaskStatus } from '../../valueObjects/TaskStatus';
import { TaskPriority } from '../../valueObjects/TaskPriority';

describe('Task', () => {
  const createTestTask = (overrides?: Partial<Parameters<typeof Task.create>[0]>) => {
    return Task.create({
      title: 'Test Task',
      description: 'Test Description',
      status: TaskStatus.TODO(),
      priority: TaskPriority.MEDIUM(),
      userId: 'user123',
      tagIds: [],
      ...overrides,
    });
  };

  describe('create', () => {
    it('should create a task with all properties', () => {
      const now = new Date();
      const task = createTestTask({
        dueDate: now,
        projectId: 'project123',
        tagIds: ['tag1', 'tag2'],
      });

      expect(task.title).toBe('Test Task');
      expect(task.description).toBe('Test Description');
      expect(task.status.value).toBe('TODO');
      expect(task.priority.value).toBe('MEDIUM');
      expect(task.userId).toBe('user123');
      expect(task.projectId).toBe('project123');
      expect(task.tagIds).toEqual(['tag1', 'tag2']);
      expect(task.dueDate).toEqual(now);
      expect(task.createdAt).toBeInstanceOf(Date);
      expect(task.updatedAt).toBeInstanceOf(Date);
      expect(task.id).toBeTruthy();
    });

    it('should generate unique IDs for different tasks', () => {
      const task1 = createTestTask();
      const task2 = createTestTask();
      expect(task1.id).not.toBe(task2.id);
    });

    it('should use provided ID if given', () => {
      const customId = 'custom-id-123';
      const task = Task.create(
        {
          title: 'Test',
          status: TaskStatus.TODO(),
          priority: TaskPriority.LOW(),
          userId: 'user123',
          tagIds: [],
        },
        customId
      );
      expect(task.id).toBe(customId);
    });
  });

  describe('updateTitle', () => {
    it('should update task title', async () => {
      const task = createTestTask();
      // Add small delay to ensure different timestamps
      await new Promise(resolve => setTimeout(resolve, 10));
      const updatedTask = task.updateTitle('New Title');

      expect(updatedTask.title).toBe('New Title');
      expect(updatedTask.id).toBe(task.id);
      expect(updatedTask.updatedAt.getTime()).toBeGreaterThan(task.updatedAt.getTime());
    });

    it('should trim whitespace from title', () => {
      const task = createTestTask();
      const updatedTask = task.updateTitle('  New Title  ');
      expect(updatedTask.title).toBe('New Title');
    });

    it('should throw error for empty title', () => {
      const task = createTestTask();
      expect(() => task.updateTitle('')).toThrow('Task title cannot be empty');
      expect(() => task.updateTitle('   ')).toThrow('Task title cannot be empty');
    });
  });

  describe('updateStatus', () => {
    it('should update status when transition is valid', () => {
      const task = createTestTask({ status: TaskStatus.TODO() });
      const updatedTask = task.updateStatus(TaskStatus.IN_PROGRESS());

      expect(updatedTask.status.value).toBe('IN_PROGRESS');
      expect(updatedTask.updatedAt.getTime()).toBeGreaterThan(task.updatedAt.getTime());
    });

    it('should throw error for invalid status transition', () => {
      const task = createTestTask({ status: TaskStatus.DONE() });
      expect(() => task.updateStatus(TaskStatus.TODO())).toThrow(
        'Cannot transition from DONE to TODO'
      );
    });
  });

  describe('updatePriority', () => {
    it('should update task priority', () => {
      const task = createTestTask({ priority: TaskPriority.LOW() });
      const updatedTask = task.updatePriority(TaskPriority.HIGH());

      expect(updatedTask.priority.value).toBe('HIGH');
      expect(updatedTask.updatedAt.getTime()).toBeGreaterThan(task.updatedAt.getTime());
    });
  });

  describe('tag management', () => {
    it('should add a tag', () => {
      const task = createTestTask({ tagIds: ['tag1'] });
      const updatedTask = task.addTag('tag2');

      expect(updatedTask.tagIds).toEqual(['tag1', 'tag2']);
    });

    it('should not add duplicate tags', () => {
      const task = createTestTask({ tagIds: ['tag1'] });
      const updatedTask = task.addTag('tag1');

      expect(updatedTask.tagIds).toEqual(['tag1']);
      expect(updatedTask).toBe(task); // Should return the same instance
    });

    it('should remove a tag', () => {
      const task = createTestTask({ tagIds: ['tag1', 'tag2', 'tag3'] });
      const updatedTask = task.removeTag('tag2');

      expect(updatedTask.tagIds).toEqual(['tag1', 'tag3']);
    });
  });

  describe('isOverdue', () => {
    it('should return true for overdue tasks', () => {
      const yesterday = new Date();
      yesterday.setDate(yesterday.getDate() - 1);
      
      const task = createTestTask({
        dueDate: yesterday,
        status: TaskStatus.TODO(),
      });

      expect(task.isOverdue()).toBe(true);
    });

    it('should return false for completed tasks even if past due date', () => {
      const yesterday = new Date();
      yesterday.setDate(yesterday.getDate() - 1);
      
      const task = createTestTask({
        dueDate: yesterday,
        status: TaskStatus.DONE(),
      });

      expect(task.isOverdue()).toBe(false);
    });

    it('should return false for tasks without due date', () => {
      const task = createTestTask({ dueDate: undefined });
      expect(task.isOverdue()).toBe(false);
    });

    it('should return false for tasks due in the future', () => {
      const tomorrow = new Date();
      tomorrow.setDate(tomorrow.getDate() + 1);
      
      const task = createTestTask({ dueDate: tomorrow });
      expect(task.isOverdue()).toBe(false);
    });
  });

  describe('isUrgent', () => {
    it('should return true for URGENT priority tasks', () => {
      const task = createTestTask({ priority: TaskPriority.URGENT() });
      expect(task.isUrgent()).toBe(true);
    });

    it('should return true for overdue tasks', () => {
      const yesterday = new Date();
      yesterday.setDate(yesterday.getDate() - 1);
      
      const task = createTestTask({
        dueDate: yesterday,
        priority: TaskPriority.LOW(),
        status: TaskStatus.TODO(),
      });

      expect(task.isUrgent()).toBe(true);
    });

    it('should return false for non-urgent, non-overdue tasks', () => {
      const task = createTestTask({ priority: TaskPriority.MEDIUM() });
      expect(task.isUrgent()).toBe(false);
    });
  });

  describe('equals', () => {
    it('should return true for tasks with same ID', () => {
      const task1 = Task.create(
        {
          title: 'Task 1',
          status: TaskStatus.TODO(),
          priority: TaskPriority.LOW(),
          userId: 'user123',
          tagIds: [],
        },
        'same-id'
      );

      const task2 = Task.create(
        {
          title: 'Task 2',
          status: TaskStatus.DONE(),
          priority: TaskPriority.HIGH(),
          userId: 'user456',
          tagIds: [],
        },
        'same-id'
      );

      expect(task1.equals(task2)).toBe(true);
    });

    it('should return false for tasks with different IDs', () => {
      const task1 = createTestTask();
      const task2 = createTestTask();
      expect(task1.equals(task2)).toBe(false);
    });
  });
});