import { 
  TaskMetrics, 
  ProductivityReport, 
  TeamInsights, 
  DateRange,
  TrendData,
  ChartData,
  WorkloadData,
  CollaborationMetrics,
  SkillGap,
  DeliveryPrediction,
  TeamHealthScore,
  Risk,
  Recommendation
} from '@/types/analytics';
import { Task, TaskStatus, TaskPriority } from '@/types/task';
import { ITaskRepository } from '../repositories/ITaskRepository';

export class AnalyticsService {
  constructor(
    private taskRepository: ITaskRepository,
    private aiService: IAIService
  ) {}

  async calculateTaskMetrics(userId: string, period: DateRange): Promise<TaskMetrics> {
    const tasks = await this.getTasksInPeriod(userId, period);
    
    const completedTasks = tasks.filter(t => t.status === TaskStatus.DONE);
    const totalTasks = tasks.length;
    
    const averageCompletionTime = this.calculateAverageCompletionTime(completedTasks);
    const onTimeDeliveryRate = this.calculateOnTimeDeliveryRate(completedTasks);
    const velocityTrend = await this.calculateVelocityTrend(userId, period);
    
    const tasksByStatus = this.groupTasksByStatus(tasks);
    const tasksByPriority = this.groupTasksByPriority(tasks);

    return {
      completedTasks: completedTasks.length,
      totalTasks,
      averageCompletionTime,
      onTimeDeliveryRate,
      velocityTrend,
      tasksByStatus,
      tasksByPriority
    };
  }

  async generateProductivityReport(userId: string, period: DateRange): Promise<ProductivityReport> {
    const metrics = await this.calculateTaskMetrics(userId, period);
    const productivityScore = await this.calculateProductivityScore(userId, metrics);
    const burndownChart = await this.generateBurndownChart(userId, period);
    const velocityChart = await this.generateVelocityChart(userId, period);
    const bottlenecks = await this.identifyBottlenecks(userId, period);
    const recommendations = await this.generateRecommendations(userId, metrics, bottlenecks);

    return {
      userId,
      period,
      tasksCompleted: metrics.completedTasks,
      averageCompletionTime: metrics.averageCompletionTime,
      productivityScore,
      productivityTrend: metrics.velocityTrend,
      burndownChart,
      velocityChart,
      bottlenecks,
      recommendations
    };
  }

  async generateTeamInsights(teamId: string): Promise<TeamInsights> {
    const teamMembers = await this.getTeamMembers(teamId);
    const workloadDistribution = await this.calculateWorkloadDistribution(teamMembers);
    const collaborationMetrics = await this.calculateCollaborationMetrics(teamId);
    const skillGaps = await this.identifySkillGaps(teamId);
    const predictedDelivery = await this.predictProjectDelivery(teamId);
    const teamHealth = await this.calculateTeamHealth(teamId);

    return {
      teamId,
      workloadDistribution,
      collaborationMetrics,
      skillGaps,
      predictedDelivery,
      teamHealth
    };
  }

  private async calculateProductivityScore(userId: string, metrics: TaskMetrics): Promise<number> {
    const weights = {
      completionRate: 0.3,
      onTimeDelivery: 0.25,
      velocity: 0.25,
      consistency: 0.2
    };

    const completionRate = metrics.totalTasks > 0 
      ? metrics.completedTasks / metrics.totalTasks 
      : 0;

    const velocityScore = this.normalizeVelocity(metrics.velocityTrend);
    const consistencyScore = this.calculateConsistency(metrics.velocityTrend);

    const score = 
      (completionRate * weights.completionRate) +
      (metrics.onTimeDeliveryRate * weights.onTimeDelivery) +
      (velocityScore * weights.velocity) +
      (consistencyScore * weights.consistency);

    return Math.round(score * 100);
  }

  private calculateAverageCompletionTime(completedTasks: Task[]): number {
    if (completedTasks.length === 0) return 0;

    const totalTime = completedTasks.reduce((sum, task) => {
      const createdAt = new Date(task.createdAt);
      const updatedAt = new Date(task.updatedAt);
      const timeInHours = (updatedAt.getTime() - createdAt.getTime()) / (1000 * 60 * 60);
      return sum + timeInHours;
    }, 0);

    return totalTime / completedTasks.length;
  }

  private calculateOnTimeDeliveryRate(completedTasks: Task[]): number {
    const tasksWithDueDate = completedTasks.filter(t => t.dueDate);
    if (tasksWithDueDate.length === 0) return 1.0;

    const onTimeTasks = tasksWithDueDate.filter(task => {
      const dueDate = new Date(task.dueDate!);
      const completedDate = new Date(task.updatedAt);
      return completedDate <= dueDate;
    });

    return onTimeTasks.length / tasksWithDueDate.length;
  }

  private async calculateVelocityTrend(userId: string, period: DateRange): Promise<TrendData[]> {
    const dailyData: TrendData[] = [];
    const currentDate = new Date(period.start);
    const endDate = new Date(period.end);

    while (currentDate <= endDate) {
      const dayStart = new Date(currentDate);
      dayStart.setHours(0, 0, 0, 0);
      
      const dayEnd = new Date(currentDate);
      dayEnd.setHours(23, 59, 59, 999);

      const tasksCompleted = await this.getCompletedTasksCount(userId, {
        start: dayStart,
        end: dayEnd
      });

      dailyData.push({
        date: new Date(currentDate),
        value: tasksCompleted,
        label: currentDate.toLocaleDateString()
      });

      currentDate.setDate(currentDate.getDate() + 1);
    }

    return dailyData;
  }

  private async generateBurndownChart(userId: string, period: DateRange): Promise<ChartData> {
    const tasks = await this.getTasksInPeriod(userId, period);
    const totalTasks = tasks.length;
    const labels: string[] = [];
    const idealData: number[] = [];
    const actualData: number[] = [];

    const currentDate = new Date(period.start);
    const endDate = new Date(period.end);
    const totalDays = Math.ceil((endDate.getTime() - currentDate.getTime()) / (1000 * 60 * 60 * 24));
    
    let remainingTasks = totalTasks;
    let dayIndex = 0;

    while (currentDate <= endDate) {
      labels.push(currentDate.toLocaleDateString());
      
      // Ideal burndown
      const idealRemaining = totalTasks * (1 - (dayIndex / totalDays));
      idealData.push(Math.round(idealRemaining));

      // Actual burndown
      const completedByDate = tasks.filter(t => 
        t.status === TaskStatus.DONE && 
        new Date(t.updatedAt) <= currentDate
      ).length;
      actualData.push(totalTasks - completedByDate);

      currentDate.setDate(currentDate.getDate() + 1);
      dayIndex++;
    }

    return {
      labels,
      datasets: [
        {
          label: 'Ideal Progress',
          data: idealData,
          color: '#94a3b8',
          type: 'line'
        },
        {
          label: 'Actual Progress',
          data: actualData,
          color: '#3b82f6',
          type: 'line'
        }
      ]
    };
  }

  private async generateVelocityChart(userId: string, period: DateRange): Promise<ChartData> {
    const velocityData = await this.calculateVelocityTrend(userId, period);
    
    return {
      labels: velocityData.map(d => d.label || ''),
      datasets: [{
        label: 'Tasks Completed',
        data: velocityData.map(d => d.value),
        color: '#10b981',
        type: 'bar'
      }]
    };
  }

  private async identifyBottlenecks(userId: string, period: DateRange): Promise<any[]> {
    const tasks = await this.getTasksInPeriod(userId, period);
    const bottlenecks: any[] = [];

    // Long-running tasks
    const longRunningTasks = tasks.filter(task => {
      if (task.status !== TaskStatus.DONE) {
        const age = (Date.now() - new Date(task.createdAt).getTime()) / (1000 * 60 * 60);
        return age > 72; // Tasks older than 3 days
      }
      return false;
    });

    longRunningTasks.forEach(task => {
      bottlenecks.push({
        taskId: task.id,
        taskTitle: task.title,
        impact: 0.8,
        duration: (Date.now() - new Date(task.createdAt).getTime()) / (1000 * 60 * 60),
        recommendations: [
          'Consider breaking this task into smaller subtasks',
          'Review if the task is blocked by dependencies',
          'Check if additional resources or clarification is needed'
        ]
      });
    });

    // High priority tasks not started
    const highPriorityNotStarted = tasks.filter(
      t => t.priority === TaskPriority.URGENT && t.status === TaskStatus.TODO
    );

    highPriorityNotStarted.forEach(task => {
      bottlenecks.push({
        taskId: task.id,
        taskTitle: task.title,
        impact: 0.9,
        duration: 0,
        recommendations: [
          'This urgent task should be started immediately',
          'Consider reassigning if current assignee is overloaded',
          'Verify that all prerequisites are met'
        ]
      });
    });

    return bottlenecks;
  }

  private async generateRecommendations(
    userId: string,
    metrics: TaskMetrics,
    bottlenecks: any[]
  ): Promise<Recommendation[]> {
    const recommendations: Recommendation[] = [];

    // Productivity recommendations
    if (metrics.onTimeDeliveryRate < 0.7) {
      recommendations.push({
        id: '1',
        type: 'warning',
        title: 'Improve On-Time Delivery',
        description: 'Your on-time delivery rate is below 70%. Consider better time estimation.',
        impact: 'high',
        actionItems: [
          'Review and adjust time estimates for tasks',
          'Break down large tasks into smaller, manageable pieces',
          'Use historical data to improve estimation accuracy'
        ]
      });
    }

    // Workload recommendations
    if (metrics.velocityTrend.length > 7) {
      const recentVelocity = metrics.velocityTrend.slice(-7);
      const avgVelocity = recentVelocity.reduce((sum, d) => sum + d.value, 0) / 7;
      
      if (avgVelocity > 10) {
        recommendations.push({
          id: '2',
          type: 'optimization',
          title: 'High Velocity Detected',
          description: 'You\'re completing many tasks. Ensure quality isn\'t compromised.',
          impact: 'medium',
          actionItems: [
            'Schedule regular breaks to prevent burnout',
            'Review completed tasks for quality assurance',
            'Consider if tasks are appropriately sized'
          ]
        });
      }
    }

    // Bottleneck recommendations
    if (bottlenecks.length > 0) {
      recommendations.push({
        id: '3',
        type: 'warning',
        title: 'Address Task Bottlenecks',
        description: `${bottlenecks.length} tasks are causing delays in your workflow.`,
        impact: 'high',
        actionItems: bottlenecks.slice(0, 3).map(b => 
          `Review and unblock task: ${b.taskTitle}`
        )
      });
    }

    return recommendations;
  }

  private async calculateWorkloadDistribution(teamMembers: string[]): Promise<WorkloadData[]> {
    const workloadData: WorkloadData[] = [];

    for (const userId of teamMembers) {
      const tasks = await this.taskRepository.findAll(userId);
      const activeTasks = tasks.filter(t => 
        t.status === TaskStatus.IN_PROGRESS || t.status === TaskStatus.REVIEW
      );
      const completedTasks = tasks.filter(t => t.status === TaskStatus.DONE);

      const workloadScore = this.calculateWorkloadScore(activeTasks);
      const capacity = 40; // Default 40 hours per week

      workloadData.push({
        userId,
        userName: await this.getUserName(userId),
        assignedTasks: tasks.length,
        completedTasks: completedTasks.length,
        workloadScore,
        capacity
      });
    }

    return workloadData;
  }

  private calculateWorkloadScore(activeTasks: Task[]): number {
    const baseScore = activeTasks.length * 10;
    const priorityMultiplier = activeTasks.reduce((sum, task) => {
      switch (task.priority) {
        case TaskPriority.URGENT: return sum + 3;
        case TaskPriority.HIGH: return sum + 2;
        case TaskPriority.MEDIUM: return sum + 1.5;
        case TaskPriority.LOW: return sum + 1;
        default: return sum + 1;
      }
    }, 0) / activeTasks.length || 1;

    return Math.min(baseScore * priorityMultiplier, 100);
  }

  // Helper methods
  private async getTasksInPeriod(userId: string, period: DateRange): Promise<Task[]> {
    const allTasks = await this.taskRepository.findAll(userId);
    return allTasks.filter(task => {
      const taskDate = new Date(task.createdAt);
      return taskDate >= period.start && taskDate <= period.end;
    });
  }

  private async getCompletedTasksCount(userId: string, period: DateRange): Promise<number> {
    const tasks = await this.getTasksInPeriod(userId, period);
    return tasks.filter(t => t.status === TaskStatus.DONE).length;
  }

  private normalizeVelocity(trend: TrendData[]): number {
    if (trend.length === 0) return 0;
    const avgVelocity = trend.reduce((sum, d) => sum + d.value, 0) / trend.length;
    return Math.min(avgVelocity / 10, 1); // Normalize to 0-1, assuming 10 tasks/day is max
  }

  private calculateConsistency(trend: TrendData[]): number {
    if (trend.length < 2) return 1;
    
    const values = trend.map(d => d.value);
    const mean = values.reduce((sum, v) => sum + v, 0) / values.length;
    const variance = values.reduce((sum, v) => sum + Math.pow(v - mean, 2), 0) / values.length;
    const stdDev = Math.sqrt(variance);
    
    // Lower standard deviation means more consistency
    const coefficientOfVariation = mean > 0 ? stdDev / mean : 1;
    return Math.max(0, 1 - coefficientOfVariation);
  }

  private groupTasksByStatus(tasks: Task[]): Record<string, number> {
    const grouped: Record<string, number> = {};
    tasks.forEach(task => {
      grouped[task.status] = (grouped[task.status] || 0) + 1;
    });
    return grouped;
  }

  private groupTasksByPriority(tasks: Task[]): Record<string, number> {
    const grouped: Record<string, number> = {};
    tasks.forEach(task => {
      grouped[task.priority] = (grouped[task.priority] || 0) + 1;
    });
    return grouped;
  }

  private async getTeamMembers(teamId: string): Promise<string[]> {
    // Placeholder - would fetch from team service
    return [];
  }

  private async getUserName(userId: string): Promise<string> {
    // Placeholder - would fetch from user service
    return `User ${userId}`;
  }

  private async calculateCollaborationMetrics(teamId: string): Promise<CollaborationMetrics> {
    // Placeholder implementation
    return {
      averageResponseTime: 2.5,
      collaborationIndex: 0.75,
      communicationFrequency: 15,
      knowledgeSharing: 0.8
    };
  }

  private async identifySkillGaps(teamId: string): Promise<SkillGap[]> {
    // Placeholder implementation
    return [];
  }

  private async predictProjectDelivery(teamId: string): Promise<DeliveryPrediction> {
    // Placeholder implementation
    return {
      projectId: teamId,
      predictedCompletionDate: new Date(),
      confidence: 0.8,
      risks: [],
      criticalPath: []
    };
  }

  private async calculateTeamHealth(teamId: string): Promise<TeamHealthScore> {
    // Placeholder implementation
    return {
      overall: 85,
      dimensions: {
        velocity: 80,
        quality: 90,
        morale: 85,
        collaboration: 88,
        efficiency: 82
      },
      trend: 'stable'
    };
  }
}

interface IAIService {
  predict(features: any): Promise<any>;
  analyze(data: any): Promise<any>;
}