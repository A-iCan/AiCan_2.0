import { ValueObject } from './ValueObject';

export type TaskStatusType = 'TODO' | 'IN_PROGRESS' | 'REVIEW' | 'DONE';

interface TaskStatusProps {
  value: TaskStatusType;
}

export class TaskStatus extends ValueObject<TaskStatusProps> {
  private static readonly validStatuses: TaskStatusType[] = [
    'TODO',
    'IN_PROGRESS',
    'REVIEW',
    'DONE',
  ];

  private constructor(props: TaskStatusProps) {
    super(props);
  }

  get value(): TaskStatusType {
    return this.props.value;
  }

  public static create(status: TaskStatusType): TaskStatus {
    if (!this.validStatuses.includes(status)) {
      throw new Error(`Invalid task status: ${status}`);
    }
    return new TaskStatus({ value: status });
  }

  public static TODO(): TaskStatus {
    return new TaskStatus({ value: 'TODO' });
  }

  public static IN_PROGRESS(): TaskStatus {
    return new TaskStatus({ value: 'IN_PROGRESS' });
  }

  public static REVIEW(): TaskStatus {
    return new TaskStatus({ value: 'REVIEW' });
  }

  public static DONE(): TaskStatus {
    return new TaskStatus({ value: 'DONE' });
  }

  public isCompleted(): boolean {
    return this.props.value === 'DONE';
  }

  public canTransitionTo(newStatus: TaskStatus): boolean {
    const currentIndex = TaskStatus.validStatuses.indexOf(this.props.value);
    const newIndex = TaskStatus.validStatuses.indexOf(newStatus.value);
    
    // Can only move forward or stay in the same status
    return newIndex >= currentIndex;
  }
}