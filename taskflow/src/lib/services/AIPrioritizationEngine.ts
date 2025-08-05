import { Task, TaskPriority } from '@/types/task';
import { TaskMetrics } from '@/types/analytics';

export interface PriorityScore {
  score: number; // 0-100
  reasoning: string[];
  confidence: number; // 0-1
  suggestedActions: string[];
  factors: PriorityFactors;
}

export interface PriorityFactors {
  urgency: number;
  importance: number;
  effort: number;
  impact: number;
  dependencies: number;
  userWorkload: number;
}

export interface TaskContext {
  userCurrentTasks: Task[];
  teamWorkload: number;
  projectDeadline?: Date;
  historicalMetrics: TaskMetrics;
  dependencies: string[];
}

export class AIPrioritizationEngine {
  private weights = {
    urgency: 0.3,
    importance: 0.25,
    impact: 0.2,
    effort: 0.1,
    dependencies: 0.1,
    userWorkload: 0.05
  };

  async calculatePriority(task: Task, context: TaskContext): Promise<PriorityScore> {
    const factors = await this.extractFeatures(task, context);
    const weightedScore = this.calculateWeightedScore(factors);
    const reasoning = this.generateReasoning(factors, task);
    const suggestedActions = this.generateSuggestions(factors, task, context);

    return {
      score: Math.round(weightedScore * 100),
      reasoning,
      confidence: this.calculateConfidence(factors),
      suggestedActions,
      factors
    };
  }

  private async extractFeatures(task: Task, context: TaskContext): Promise<PriorityFactors> {
    return {
      urgency: this.calculateUrgency(task),
      importance: this.calculateImportance(task, context),
      effort: this.estimateEffort(task),
      impact: this.assessImpact(task, context),
      dependencies: this.analyzeDependencies(task, context),
      userWorkload: this.assessUserWorkload(context)
    };
  }

  private calculateUrgency(task: Task): number {
    if (!task.dueDate) return 0.3;

    const now = new Date();
    const dueDate = new Date(task.dueDate);
    const daysUntilDue = (dueDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24);

    if (daysUntilDue < 0) return 1.0; // Overdue
    if (daysUntilDue <= 1) return 0.9;
    if (daysUntilDue <= 3) return 0.7;
    if (daysUntilDue <= 7) return 0.5;
    if (daysUntilDue <= 14) return 0.3;
    return 0.1;
  }

  private calculateImportance(task: Task, context: TaskContext): number {
    let importance = 0.5;

    // Adjust based on task priority
    switch (task.priority) {
      case TaskPriority.URGENT:
        importance = 0.9;
        break;
      case TaskPriority.HIGH:
        importance = 0.7;
        break;
      case TaskPriority.MEDIUM:
        importance = 0.5;
        break;
      case TaskPriority.LOW:
        importance = 0.3;
        break;
    }

    // Adjust based on project context
    if (context.projectDeadline) {
      const projectUrgency = this.calculateUrgency({ 
        ...task, 
        dueDate: context.projectDeadline 
      });
      importance = (importance + projectUrgency) / 2;
    }

    return importance;
  }

  private estimateEffort(task: Task): number {
    // Estimate based on task description length and complexity
    const descriptionLength = task.description?.length || 0;
    const titleComplexity = task.title.split(' ').length;

    let effortScore = 0.5;

    if (descriptionLength > 500) effortScore += 0.2;
    if (descriptionLength > 1000) effortScore += 0.1;
    if (titleComplexity > 10) effortScore += 0.1;

    // Check for complexity indicators
    const complexityKeywords = ['implement', 'design', 'architecture', 'refactor', 'optimize'];
    const hasComplexity = complexityKeywords.some(keyword => 
      task.title.toLowerCase().includes(keyword) || 
      task.description?.toLowerCase().includes(keyword)
    );

    if (hasComplexity) effortScore += 0.2;

    return Math.min(effortScore, 1.0);
  }

  private assessImpact(task: Task, context: TaskContext): number {
    let impact = 0.5;

    // Check for high-impact keywords
    const highImpactKeywords = ['critical', 'blocker', 'urgent', 'customer', 'production', 'security'];
    const hasHighImpact = highImpactKeywords.some(keyword => 
      task.title.toLowerCase().includes(keyword) || 
      task.description?.toLowerCase().includes(keyword)
    );

    if (hasHighImpact) impact += 0.3;

    // Consider dependencies
    if (context.dependencies.length > 0) {
      impact += Math.min(context.dependencies.length * 0.1, 0.3);
    }

    return Math.min(impact, 1.0);
  }

  private analyzeDependencies(task: Task, context: TaskContext): number {
    const dependencyCount = context.dependencies.length;
    
    if (dependencyCount === 0) return 0.0;
    if (dependencyCount === 1) return 0.3;
    if (dependencyCount === 2) return 0.5;
    if (dependencyCount === 3) return 0.7;
    return 0.9;
  }

  private assessUserWorkload(context: TaskContext): number {
    const activeTasks = context.userCurrentTasks.filter(
      t => t.status === 'IN_PROGRESS' || t.status === 'REVIEW'
    ).length;

    if (activeTasks === 0) return 0.0;
    if (activeTasks <= 2) return 0.2;
    if (activeTasks <= 4) return 0.5;
    if (activeTasks <= 6) return 0.7;
    return 0.9;
  }

  private calculateWeightedScore(factors: PriorityFactors): number {
    return Object.entries(this.weights).reduce((score, [factor, weight]) => {
      return score + (factors[factor as keyof PriorityFactors] * weight);
    }, 0);
  }

  private calculateConfidence(factors: PriorityFactors): number {
    // Higher confidence when factors are more extreme (close to 0 or 1)
    const factorValues = Object.values(factors);
    const extremity = factorValues.reduce((sum, value) => {
      return sum + Math.abs(value - 0.5);
    }, 0) / factorValues.length;

    return 0.5 + (extremity * 0.5);
  }

  private generateReasoning(factors: PriorityFactors, task: Task): string[] {
    const reasoning: string[] = [];

    if (factors.urgency > 0.7) {
      reasoning.push(`High urgency: Task is due soon${task.dueDate ? ` (${this.formatDueDate(task.dueDate)})` : ''}`);
    }

    if (factors.importance > 0.7) {
      reasoning.push(`High importance: Task has ${task.priority} priority`);
    }

    if (factors.impact > 0.7) {
      reasoning.push('High impact: This task affects multiple stakeholders or systems');
    }

    if (factors.dependencies > 0.5) {
      reasoning.push('Multiple dependencies: Other tasks are waiting for this to complete');
    }

    if (factors.userWorkload > 0.7) {
      reasoning.push('High workload: User currently has many active tasks');
    }

    if (factors.effort > 0.7) {
      reasoning.push('High effort: This task requires significant time investment');
    }

    return reasoning;
  }

  private generateSuggestions(factors: PriorityFactors, task: Task, context: TaskContext): string[] {
    const suggestions: string[] = [];

    if (factors.urgency > 0.8 && factors.effort > 0.7) {
      suggestions.push('Consider breaking this task into smaller subtasks');
    }

    if (factors.userWorkload > 0.7) {
      suggestions.push('Delegate some tasks or postpone less critical work');
    }

    if (factors.dependencies > 0.7) {
      suggestions.push('Prioritize this task to unblock dependent work');
    }

    if (factors.importance < 0.3 && factors.effort > 0.7) {
      suggestions.push('Consider deferring this task or finding a simpler solution');
    }

    if (factors.urgency > 0.9) {
      suggestions.push('This task needs immediate attention');
    }

    return suggestions;
  }

  private formatDueDate(date: Date): string {
    const now = new Date();
    const dueDate = new Date(date);
    const diffDays = Math.ceil((dueDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24));

    if (diffDays < 0) return `${Math.abs(diffDays)} days overdue`;
    if (diffDays === 0) return 'due today';
    if (diffDays === 1) return 'due tomorrow';
    return `due in ${diffDays} days`;
  }

  async suggestNextTask(userId: string, context: TaskContext): Promise<Task | null> {
    const availableTasks = context.userCurrentTasks.filter(
      t => t.status === 'TODO' && t.userId === userId
    );

    if (availableTasks.length === 0) return null;

    const scoredTasks = await Promise.all(
      availableTasks.map(async task => ({
        task,
        score: await this.calculatePriority(task, context)
      }))
    );

    scoredTasks.sort((a, b) => b.score.score - a.score.score);

    return scoredTasks[0]?.task || null;
  }

  async optimizeTaskSchedule(tasks: Task[], constraints: any[]): Promise<Task[]> {
    // Group tasks by user
    const tasksByUser = new Map<string, Task[]>();
    tasks.forEach(task => {
      const userTasks = tasksByUser.get(task.userId) || [];
      userTasks.push(task);
      tasksByUser.set(task.userId, userTasks);
    });

    // Optimize each user's schedule
    const optimizedTasks: Task[] = [];
    for (const [userId, userTasks] of Array.from(tasksByUser.entries())) {
      const context: TaskContext = {
        userCurrentTasks: userTasks,
        teamWorkload: tasks.length,
        historicalMetrics: await this.getHistoricalMetrics(userId),
        dependencies: []
      };

      const scored = await Promise.all(
        userTasks.map(async task => ({
          task,
          priority: await this.calculatePriority(task, context)
        }))
      );

      scored.sort((a, b) => b.priority.score - a.priority.score);
      optimizedTasks.push(...scored.map(s => s.task));
    }

    return optimizedTasks;
  }

  private async getHistoricalMetrics(userId: string): Promise<TaskMetrics> {
    // This would fetch from the analytics service
    return {
      completedTasks: 0,
      totalTasks: 0,
      averageCompletionTime: 0,
      onTimeDeliveryRate: 0,
      velocityTrend: [],
      tasksByStatus: {},
      tasksByPriority: {}
    };
  }
}