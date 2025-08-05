import { TaskPriority } from '../TaskPriority';

describe('TaskPriority', () => {
  describe('create', () => {
    it('should create valid priorities', () => {
      expect(TaskPriority.create('LOW').value).toBe('LOW');
      expect(TaskPriority.create('MEDIUM').value).toBe('MEDIUM');
      expect(TaskPriority.create('HIGH').value).toBe('HIGH');
      expect(TaskPriority.create('URGENT').value).toBe('URGENT');
    });

    it('should throw error for invalid priority', () => {
      expect(() => TaskPriority.create('INVALID' as any)).toThrow(
        'Invalid task priority: INVALID'
      );
    });

    it('should assign correct weights', () => {
      expect(TaskPriority.create('LOW').weight).toBe(1);
      expect(TaskPriority.create('MEDIUM').weight).toBe(2);
      expect(TaskPriority.create('HIGH').weight).toBe(3);
      expect(TaskPriority.create('URGENT').weight).toBe(4);
    });
  });

  describe('factory methods', () => {
    it('should create priorities with correct weights', () => {
      expect(TaskPriority.LOW().weight).toBe(1);
      expect(TaskPriority.MEDIUM().weight).toBe(2);
      expect(TaskPriority.HIGH().weight).toBe(3);
      expect(TaskPriority.URGENT().weight).toBe(4);
    });
  });

  describe('comparison methods', () => {
    it('should correctly compare priorities', () => {
      const low = TaskPriority.LOW();
      const medium = TaskPriority.MEDIUM();
      const high = TaskPriority.HIGH();
      const urgent = TaskPriority.URGENT();

      expect(medium.isHigherThan(low)).toBe(true);
      expect(high.isHigherThan(medium)).toBe(true);
      expect(urgent.isHigherThan(high)).toBe(true);

      expect(low.isLowerThan(medium)).toBe(true);
      expect(medium.isLowerThan(high)).toBe(true);
      expect(high.isLowerThan(urgent)).toBe(true);
    });

    it('should return false when comparing equal priorities', () => {
      const medium1 = TaskPriority.MEDIUM();
      const medium2 = TaskPriority.MEDIUM();

      expect(medium1.isHigherThan(medium2)).toBe(false);
      expect(medium1.isLowerThan(medium2)).toBe(false);
    });
  });

  describe('equals', () => {
    it('should return true for equal priorities', () => {
      const priority1 = TaskPriority.HIGH();
      const priority2 = TaskPriority.HIGH();
      expect(priority1.equals(priority2)).toBe(true);
    });

    it('should return false for different priorities', () => {
      const priority1 = TaskPriority.LOW();
      const priority2 = TaskPriority.HIGH();
      expect(priority1.equals(priority2)).toBe(false);
    });
  });
});