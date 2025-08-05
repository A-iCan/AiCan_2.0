import { ValueObject } from './ValueObject';

export type TaskPriorityType = 'LOW' | 'MEDIUM' | 'HIGH' | 'URGENT';

interface TaskPriorityProps {
  value: TaskPriorityType;
  weight: number;
}

export class TaskPriority extends ValueObject<TaskPriorityProps> {
  private static readonly priorities = {
    LOW: { value: 'LOW' as TaskPriorityType, weight: 1 },
    MEDIUM: { value: 'MEDIUM' as TaskPriorityType, weight: 2 },
    HIGH: { value: 'HIGH' as TaskPriorityType, weight: 3 },
    URGENT: { value: 'URGENT' as TaskPriorityType, weight: 4 },
  };

  private constructor(props: TaskPriorityProps) {
    super(props);
  }

  get value(): TaskPriorityType {
    return this.props.value;
  }

  get weight(): number {
    return this.props.weight;
  }

  public static create(priority: TaskPriorityType): TaskPriority {
    const priorityData = this.priorities[priority];
    if (!priorityData) {
      throw new Error(`Invalid task priority: ${priority}`);
    }
    return new TaskPriority(priorityData);
  }

  public static LOW(): TaskPriority {
    return new TaskPriority(this.priorities.LOW);
  }

  public static MEDIUM(): TaskPriority {
    return new TaskPriority(this.priorities.MEDIUM);
  }

  public static HIGH(): TaskPriority {
    return new TaskPriority(this.priorities.HIGH);
  }

  public static URGENT(): TaskPriority {
    return new TaskPriority(this.priorities.URGENT);
  }

  public isHigherThan(other: TaskPriority): boolean {
    return this.weight > other.weight;
  }

  public isLowerThan(other: TaskPriority): boolean {
    return this.weight < other.weight;
  }
}