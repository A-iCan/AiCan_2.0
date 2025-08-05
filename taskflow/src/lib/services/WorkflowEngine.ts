import { 
  WorkflowConfiguration, 
  AutomationRule, 
  Action, 
  Condition,
  TaskDependency,
  CriticalPathResult,
  Bottleneck
} from '@/types/workflow';
import { Task, TaskStatus } from '@/types/task';
import { ITaskRepository } from '../repositories/ITaskRepository';

export class WorkflowEngine {
  constructor(
    private taskRepository: ITaskRepository,
    private notificationService: INotificationService,
    private analyticsService: IAnalyticsService
  ) {}

  async executeAutomationRules(
    task: Task,
    workflow: WorkflowConfiguration,
    trigger: string
  ): Promise<void> {
    const applicableRules = workflow.automationRules.filter(
      rule => rule.trigger === trigger && rule.enabled
    );

    for (const rule of applicableRules) {
      if (await this.evaluateConditions(task, rule.conditions)) {
        await this.executeActions(task, rule.actions);
      }
    }
  }

  private async evaluateConditions(task: Task, conditions: Condition[]): Promise<boolean> {
    for (const condition of conditions) {
      const fieldValue = this.getFieldValue(task, condition.field);
      
      switch (condition.operator) {
        case 'equals':
          if (fieldValue !== condition.value) return false;
          break;
        case 'not_equals':
          if (fieldValue === condition.value) return false;
          break;
        case 'contains':
          if (!String(fieldValue).includes(condition.value)) return false;
          break;
        case 'greater_than':
          if (fieldValue <= condition.value) return false;
          break;
        case 'less_than':
          if (fieldValue >= condition.value) return false;
          break;
        case 'in':
          if (!condition.value.includes(fieldValue)) return false;
          break;
        case 'not_in':
          if (condition.value.includes(fieldValue)) return false;
          break;
      }
    }
    
    return true;
  }

  private async executeActions(task: Task, actions: Action[]): Promise<void> {
    for (const action of actions) {
      switch (action.type) {
        case 'notify':
          await this.notificationService.send({
            userId: action.parameters.userId || task.userId,
            message: action.parameters.message,
            taskId: task.id
          });
          break;
          
        case 'assign':
          // TODO: Implement assignment logic when repository supports it
          // await this.taskRepository.update(task.id, {
          //   userId: action.parameters.userId
          // });
          break;
          
        case 'move_status':
          await this.taskRepository.update(task.id, {
            status: action.parameters.status as TaskStatus
          });
          break;
          
        case 'create_subtask':
          await this.taskRepository.create(task.userId, {
            title: action.parameters.title,
            description: action.parameters.description
            // TODO: Add parent task support when repository supports it
            // parentTaskId: task.id
          });
          break;
          
        case 'update_field':
          await this.taskRepository.update(task.id, {
            [action.parameters.field]: action.parameters.value
          });
          break;
      }
    }
  }

  async calculateCriticalPath(projectId: string): Promise<CriticalPathResult> {
    const tasks = await this.taskRepository.findByProject(projectId);
    const dependencies = await this.getDependencies(projectId);
    
    const graph = this.buildDependencyGraph(tasks, dependencies);
    const { earliestStart, latestStart, earliestFinish, latestFinish } = 
      this.calculateSchedule(graph, tasks);
    
    const criticalTasks = tasks
      .filter(task => earliestStart[task.id] === latestStart[task.id])
      .map(task => task.id);
    
    const projectDuration = Math.max(
      ...Object.values(earliestFinish).filter(v => v !== Infinity)
    );
    
    const bottlenecks = this.identifyBottlenecks(tasks, dependencies, criticalTasks);
    
    const slack: Record<string, number> = {};
    tasks.forEach(task => {
      slack[task.id] = latestStart[task.id] - earliestStart[task.id];
    });
    
    return {
      criticalTasks,
      projectDuration,
      bottlenecks,
      slack
    };
  }

  private buildDependencyGraph(
    tasks: Task[], 
    dependencies: TaskDependency[]
  ): Map<string, string[]> {
    const graph = new Map<string, string[]>();
    
    tasks.forEach(task => {
      graph.set(task.id, []);
    });
    
    dependencies.forEach(dep => {
      const successors = graph.get(dep.predecessorId) || [];
      successors.push(dep.successorId);
      graph.set(dep.predecessorId, successors);
    });
    
    return graph;
  }

  private calculateSchedule(
    graph: Map<string, string[]>, 
    tasks: Task[]
  ): {
    earliestStart: Record<string, number>;
    latestStart: Record<string, number>;
    earliestFinish: Record<string, number>;
    latestFinish: Record<string, number>;
  } {
    const taskMap = new Map(tasks.map(t => [t.id, t]));
    const earliestStart: Record<string, number> = {};
    const earliestFinish: Record<string, number> = {};
    const latestStart: Record<string, number> = {};
    const latestFinish: Record<string, number> = {};
    
    // Forward pass - calculate earliest times
    const visited = new Set<string>();
    const calculateEarliest = (taskId: string): number => {
      if (visited.has(taskId)) return earliestFinish[taskId];
      visited.add(taskId);
      
      const task = taskMap.get(taskId);
      if (!task) return 0;
      
      const predecessors = Array.from(graph.entries())
        .filter(([_, successors]) => successors.includes(taskId))
        .map(([pred, _]) => pred);
      
      if (predecessors.length === 0) {
        earliestStart[taskId] = 0;
      } else {
        earliestStart[taskId] = Math.max(
          ...predecessors.map(pred => calculateEarliest(pred))
        );
      }
      
      const duration = 8; // Default 8 hours, TODO: add estimatedDuration to task model
      earliestFinish[taskId] = earliestStart[taskId] + duration;
      
      return earliestFinish[taskId];
    };
    
    tasks.forEach(task => calculateEarliest(task.id));
    
    // Backward pass - calculate latest times
    const projectDuration = Math.max(...Object.values(earliestFinish));
    
    const calculateLatest = (taskId: string): number => {
      if (latestStart[taskId] !== undefined) return latestStart[taskId];
      
      const task = taskMap.get(taskId);
      if (!task) return projectDuration;
      
      const successors = graph.get(taskId) || [];
      
      if (successors.length === 0) {
        latestFinish[taskId] = projectDuration;
      } else {
        latestFinish[taskId] = Math.min(
          ...successors.map(succ => {
            calculateLatest(succ);
            return latestStart[succ];
          })
        );
      }
      
      const duration = 8; // Default 8 hours
      latestStart[taskId] = latestFinish[taskId] - duration;
      
      return latestStart[taskId];
    };
    
    tasks.forEach(task => calculateLatest(task.id));
    
    return { earliestStart, latestStart, earliestFinish, latestFinish };
  }

  private identifyBottlenecks(
    tasks: Task[],
    dependencies: TaskDependency[],
    criticalTasks: string[]
  ): Bottleneck[] {
    const bottlenecks: Bottleneck[] = [];
    
    // Resource bottlenecks
    const resourceUtilization = new Map<string, number>();
    tasks.forEach(task => {
      const current = resourceUtilization.get(task.userId) || 0;
      resourceUtilization.set(task.userId, current + 8); // Default 8 hours
    });
    
    const avgUtilization = Array.from(resourceUtilization.values())
      .reduce((a, b) => a + b, 0) / resourceUtilization.size;
    
    resourceUtilization.forEach((utilization, userId) => {
      if (utilization > avgUtilization * 1.5) {
        const userTasks = tasks.filter(t => t.userId === userId && criticalTasks.includes(t.id));
        userTasks.forEach(task => {
          bottlenecks.push({
            taskId: task.id,
            impact: utilization / avgUtilization,
            recommendations: [
              'Consider reassigning some tasks from this resource',
              'Add additional resources with similar skills',
              'Extend timeline for non-critical tasks assigned to this resource'
            ]
          });
        });
      }
    });
    
    // Dependency bottlenecks
    const dependencyCount = new Map<string, number>();
    dependencies.forEach(dep => {
      const count = dependencyCount.get(dep.successorId) || 0;
      dependencyCount.set(dep.successorId, count + 1);
    });
    
    dependencyCount.forEach((count, taskId) => {
      if (count > 3 && criticalTasks.includes(taskId)) {
        bottlenecks.push({
          taskId,
          impact: count / 3,
          recommendations: [
            'Review if all dependencies are necessary',
            'Consider parallelizing some predecessor tasks',
            'Break down this task into smaller, independent subtasks'
          ]
        });
      }
    });
    
    return bottlenecks;
  }

  private getFieldValue(task: Task, field: string): any {
    const fields = field.split('.');
    let value: any = task;
    
    for (const f of fields) {
      value = value[f];
      if (value === undefined) break;
    }
    
    return value;
  }

  private async getDependencies(projectId: string): Promise<TaskDependency[]> {
    // This would fetch from the database
    // For now, returning a placeholder
    return [];
  }
}

interface INotificationService {
  send(notification: {
    userId: string;
    message: string;
    taskId?: string;
  }): Promise<void>;
}

interface IAnalyticsService {
  trackEvent(event: {
    type: string;
    userId: string;
    data: any;
  }): Promise<void>;
}