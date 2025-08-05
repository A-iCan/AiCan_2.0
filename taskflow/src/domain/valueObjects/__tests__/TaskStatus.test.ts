import { TaskStatus } from '../TaskStatus';

describe('TaskStatus', () => {
  describe('create', () => {
    it('should create a valid task status', () => {
      const status = TaskStatus.create('TODO');
      expect(status.value).toBe('TODO');
    });

    it('should throw error for invalid status', () => {
      expect(() => TaskStatus.create('INVALID' as any)).toThrow(
        'Invalid task status: INVALID'
      );
    });
  });

  describe('factory methods', () => {
    it('should create TODO status', () => {
      const status = TaskStatus.TODO();
      expect(status.value).toBe('TODO');
    });

    it('should create IN_PROGRESS status', () => {
      const status = TaskStatus.IN_PROGRESS();
      expect(status.value).toBe('IN_PROGRESS');
    });

    it('should create REVIEW status', () => {
      const status = TaskStatus.REVIEW();
      expect(status.value).toBe('REVIEW');
    });

    it('should create DONE status', () => {
      const status = TaskStatus.DONE();
      expect(status.value).toBe('DONE');
    });
  });

  describe('isCompleted', () => {
    it('should return true for DONE status', () => {
      const status = TaskStatus.DONE();
      expect(status.isCompleted()).toBe(true);
    });

    it('should return false for non-DONE statuses', () => {
      expect(TaskStatus.TODO().isCompleted()).toBe(false);
      expect(TaskStatus.IN_PROGRESS().isCompleted()).toBe(false);
      expect(TaskStatus.REVIEW().isCompleted()).toBe(false);
    });
  });

  describe('canTransitionTo', () => {
    it('should allow forward transitions', () => {
      const todo = TaskStatus.TODO();
      expect(todo.canTransitionTo(TaskStatus.IN_PROGRESS())).toBe(true);
      expect(todo.canTransitionTo(TaskStatus.REVIEW())).toBe(true);
      expect(todo.canTransitionTo(TaskStatus.DONE())).toBe(true);
    });

    it('should allow staying in the same status', () => {
      const inProgress = TaskStatus.IN_PROGRESS();
      expect(inProgress.canTransitionTo(TaskStatus.IN_PROGRESS())).toBe(true);
    });

    it('should not allow backward transitions', () => {
      const done = TaskStatus.DONE();
      expect(done.canTransitionTo(TaskStatus.TODO())).toBe(false);
      expect(done.canTransitionTo(TaskStatus.IN_PROGRESS())).toBe(false);
      expect(done.canTransitionTo(TaskStatus.REVIEW())).toBe(false);
    });
  });

  describe('equals', () => {
    it('should return true for equal statuses', () => {
      const status1 = TaskStatus.TODO();
      const status2 = TaskStatus.TODO();
      expect(status1.equals(status2)).toBe(true);
    });

    it('should return false for different statuses', () => {
      const status1 = TaskStatus.TODO();
      const status2 = TaskStatus.DONE();
      expect(status1.equals(status2)).toBe(false);
    });

    it('should handle null and undefined', () => {
      const status = TaskStatus.TODO();
      expect(status.equals(null as any)).toBe(false);
      expect(status.equals(undefined as any)).toBe(false);
    });
  });
});