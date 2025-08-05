import { Task } from '../entities/Task';
import { TaskPriority } from '../valueObjects/TaskPriority';

export class TaskSchedulingService {
  /**
   * Calculates a priority score for task scheduling based on multiple factors
   */
  public calculatePriorityScore(task: Task): number {
    let score = 0;

    // Base priority weight
    score += task.priority.weight * 100;

    // Urgency bonus for overdue tasks
    if (task.isOverdue()) {
      const daysOverdue = this.calculateDaysOverdue(task);
      score += Math.min(daysOverdue * 50, 500); // Max 500 points for overdue
    }

    // Due date proximity bonus
    if (task.dueDate && !task.isOverdue()) {
      const daysUntilDue = this.calculateDaysUntilDue(task);
      if (daysUntilDue <= 1) {
        score += 300;
      } else if (daysUntilDue <= 3) {
        score += 200;
      } else if (daysUntilDue <= 7) {
        score += 100;
      }
    }

    // Age of task bonus (older tasks get slight priority)
    const taskAge = this.calculateTaskAge(task);
    score += Math.min(taskAge * 5, 100); // Max 100 points for age

    return score;
  }

  /**
   * Suggests tasks in order of priority for a user
   */
  public suggestTaskOrder(tasks: Task[]): Task[] {
    return tasks
      .filter((task) => !task.status.isCompleted())
      .sort((a, b) => {
        const scoreA = this.calculatePriorityScore(a);
        const scoreB = this.calculatePriorityScore(b);
        return scoreB - scoreA;
      });
  }

  /**
   * Determines if a task should be auto-escalated to higher priority
   */
  public shouldAutoEscalate(task: Task): boolean {
    if (task.priority.value === 'URGENT') {
      return false; // Already at highest priority
    }

    if (task.isOverdue()) {
      return true;
    }

    if (task.dueDate) {
      const daysUntilDue = this.calculateDaysUntilDue(task);
      const currentPriority = task.priority.value;

      if (currentPriority === 'LOW' && daysUntilDue <= 3) {
        return true;
      }
      if (currentPriority === 'MEDIUM' && daysUntilDue <= 1) {
        return true;
      }
      if (currentPriority === 'HIGH' && daysUntilDue <= 0) {
        return true;
      }
    }

    return false;
  }

  /**
   * Suggests the next priority level for auto-escalation
   */
  public suggestEscalatedPriority(task: Task): TaskPriority {
    const currentPriority = task.priority.value;

    switch (currentPriority) {
      case 'LOW':
        return TaskPriority.MEDIUM();
      case 'MEDIUM':
        return TaskPriority.HIGH();
      case 'HIGH':
        return TaskPriority.URGENT();
      case 'URGENT':
        return TaskPriority.URGENT(); // Already at max
      default:
        return task.priority;
    }
  }

  private calculateDaysOverdue(task: Task): number {
    if (!task.dueDate || !task.isOverdue()) {
      return 0;
    }
    const now = new Date();
    const diffMs = now.getTime() - task.dueDate.getTime();
    return Math.floor(diffMs / (1000 * 60 * 60 * 24));
  }

  private calculateDaysUntilDue(task: Task): number {
    if (!task.dueDate) {
      return Infinity;
    }
    const now = new Date();
    const diffMs = task.dueDate.getTime() - now.getTime();
    return Math.floor(diffMs / (1000 * 60 * 60 * 24));
  }

  private calculateTaskAge(task: Task): number {
    const now = new Date();
    const diffMs = now.getTime() - task.createdAt.getTime();
    return Math.floor(diffMs / (1000 * 60 * 60 * 24));
  }
}