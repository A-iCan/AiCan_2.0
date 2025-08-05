import { TaskSchedulingService } from '../TaskSchedulingService';
import { Task } from '../../entities/Task';
import { TaskStatus } from '../../valueObjects/TaskStatus';
import { TaskPriority } from '../../valueObjects/TaskPriority';

describe('TaskSchedulingService', () => {
  let service: TaskSchedulingService;

  beforeEach(() => {
    service = new TaskSchedulingService();
  });

  const createTestTask = (overrides?: Partial<Parameters<typeof Task.create>[0]>) => {
    return Task.create({
      title: 'Test Task',
      status: TaskStatus.TODO(),
      priority: TaskPriority.MEDIUM(),
      userId: 'user123',
      tagIds: [],
      ...overrides,
    });
  };

  describe('calculatePriorityScore', () => {
    it('should calculate base score from priority weight', () => {
      const lowTask = createTestTask({ priority: TaskPriority.LOW() });
      const mediumTask = createTestTask({ priority: TaskPriority.MEDIUM() });
      const highTask = createTestTask({ priority: TaskPriority.HIGH() });
      const urgentTask = createTestTask({ priority: TaskPriority.URGENT() });

      expect(service.calculatePriorityScore(lowTask)).toBe(100);
      expect(service.calculatePriorityScore(mediumTask)).toBe(200);
      expect(service.calculatePriorityScore(highTask)).toBe(300);
      expect(service.calculatePriorityScore(urgentTask)).toBe(400);
    });

    it('should add bonus for overdue tasks', () => {
      const twoDaysAgo = new Date();
      twoDaysAgo.setDate(twoDaysAgo.getDate() - 2);

      const overdueTask = createTestTask({
        priority: TaskPriority.MEDIUM(),
        dueDate: twoDaysAgo,
        status: TaskStatus.TODO(),
      });

      const score = service.calculatePriorityScore(overdueTask);
      expect(score).toBe(200 + 100); // base 200 + 2 days * 50
    });

    it('should cap overdue bonus at 500', () => {
      const twentyDaysAgo = new Date();
      twentyDaysAgo.setDate(twentyDaysAgo.getDate() - 20);

      const veryOverdueTask = createTestTask({
        priority: TaskPriority.LOW(),
        dueDate: twentyDaysAgo,
        status: TaskStatus.TODO(),
      });

      const score = service.calculatePriorityScore(veryOverdueTask);
      expect(score).toBe(100 + 500); // base 100 + max 500
    });

    it('should add proximity bonus for tasks due soon', () => {
      const today = new Date();
      const tomorrow = new Date();
      tomorrow.setDate(tomorrow.getDate() + 1);
      const in3Days = new Date();
      in3Days.setDate(in3Days.getDate() + 3);
      const in7Days = new Date();
      in7Days.setDate(in7Days.getDate() + 7);
      const in14Days = new Date();
      in14Days.setDate(in14Days.getDate() + 14);

      const dueToday = createTestTask({ priority: TaskPriority.LOW(), dueDate: today });
      const dueTomorrow = createTestTask({ priority: TaskPriority.LOW(), dueDate: tomorrow });
      const dueIn3Days = createTestTask({ priority: TaskPriority.LOW(), dueDate: in3Days });
      const dueIn7Days = createTestTask({ priority: TaskPriority.LOW(), dueDate: in7Days });
      const dueIn14Days = createTestTask({ priority: TaskPriority.LOW(), dueDate: in14Days });

      expect(service.calculatePriorityScore(dueToday)).toBeGreaterThanOrEqual(100 + 300);
      expect(service.calculatePriorityScore(dueTomorrow)).toBe(100 + 300);
      expect(service.calculatePriorityScore(dueIn3Days)).toBe(100 + 200);
      expect(service.calculatePriorityScore(dueIn7Days)).toBe(100 + 100);
      expect(service.calculatePriorityScore(dueIn14Days)).toBe(100); // No bonus
    });
  });

  describe('suggestTaskOrder', () => {
    it('should filter out completed tasks', () => {
      const tasks = [
        createTestTask({ title: 'Task 1', status: TaskStatus.TODO() }),
        createTestTask({ title: 'Task 2', status: TaskStatus.DONE() }),
        createTestTask({ title: 'Task 3', status: TaskStatus.IN_PROGRESS() }),
      ];

      const ordered = service.suggestTaskOrder(tasks);
      expect(ordered).toHaveLength(2);
      expect(ordered.find(t => t.title === 'Task 2')).toBeUndefined();
    });

    it('should order tasks by priority score', () => {
      const yesterday = new Date();
      yesterday.setDate(yesterday.getDate() - 1);

      const tasks = [
        createTestTask({ title: 'Low Priority', priority: TaskPriority.LOW() }),
        createTestTask({ title: 'High Priority', priority: TaskPriority.HIGH() }),
        createTestTask({ title: 'Overdue Medium', priority: TaskPriority.MEDIUM(), dueDate: yesterday }),
      ];

      const ordered = service.suggestTaskOrder(tasks);
      expect(ordered[0].title).toBe('Overdue Medium'); // Highest score due to overdue
      expect(ordered[1].title).toBe('High Priority');
      expect(ordered[2].title).toBe('Low Priority');
    });
  });

  describe('shouldAutoEscalate', () => {
    it('should not escalate URGENT tasks', () => {
      const task = createTestTask({ priority: TaskPriority.URGENT() });
      expect(service.shouldAutoEscalate(task)).toBe(false);
    });

    it('should escalate overdue tasks', () => {
      const yesterday = new Date();
      yesterday.setDate(yesterday.getDate() - 1);

      const task = createTestTask({
        priority: TaskPriority.LOW(),
        dueDate: yesterday,
        status: TaskStatus.TODO(),
      });

      expect(service.shouldAutoEscalate(task)).toBe(true);
    });

    it('should escalate based on proximity to due date', () => {
      const tomorrow = new Date();
      tomorrow.setDate(tomorrow.getDate() + 1);

      const lowPriorityDueTomorrow = createTestTask({
        priority: TaskPriority.LOW(),
        dueDate: tomorrow,
      });

      const mediumPriorityDueToday = createTestTask({
        priority: TaskPriority.MEDIUM(),
        dueDate: new Date(),
      });

      expect(service.shouldAutoEscalate(lowPriorityDueTomorrow)).toBe(true);
      expect(service.shouldAutoEscalate(mediumPriorityDueToday)).toBe(true);
    });
  });

  describe('suggestEscalatedPriority', () => {
    it('should suggest next priority level', () => {
      const lowTask = createTestTask({ priority: TaskPriority.LOW() });
      const mediumTask = createTestTask({ priority: TaskPriority.MEDIUM() });
      const highTask = createTestTask({ priority: TaskPriority.HIGH() });
      const urgentTask = createTestTask({ priority: TaskPriority.URGENT() });

      expect(service.suggestEscalatedPriority(lowTask).value).toBe('MEDIUM');
      expect(service.suggestEscalatedPriority(mediumTask).value).toBe('HIGH');
      expect(service.suggestEscalatedPriority(highTask).value).toBe('URGENT');
      expect(service.suggestEscalatedPriority(urgentTask).value).toBe('URGENT');
    });
  });
});