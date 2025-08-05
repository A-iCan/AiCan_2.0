import { Entity } from './Entity';
import { TaskStatus } from '../valueObjects/TaskStatus';
import { TaskPriority } from '../valueObjects/TaskPriority';

interface TaskProps {
  title: string;
  description?: string;
  status: TaskStatus;
  priority: TaskPriority;
  dueDate?: Date;
  userId: string;
  projectId?: string;
  tagIds: string[];
  createdAt: Date;
  updatedAt: Date;
}

export class Task extends Entity<TaskProps> {
  private constructor(props: TaskProps, id: string) {
    super(props, id);
  }

  get title(): string {
    return this.props.title;
  }

  get description(): string | undefined {
    return this.props.description;
  }

  get status(): TaskStatus {
    return this.props.status;
  }

  get priority(): TaskPriority {
    return this.props.priority;
  }

  get dueDate(): Date | undefined {
    return this.props.dueDate;
  }

  get userId(): string {
    return this.props.userId;
  }

  get projectId(): string | undefined {
    return this.props.projectId;
  }

  get tagIds(): string[] {
    return this.props.tagIds;
  }

  get createdAt(): Date {
    return this.props.createdAt;
  }

  get updatedAt(): Date {
    return this.props.updatedAt;
  }

  public static create(
    props: Omit<TaskProps, 'createdAt' | 'updatedAt'>,
    id?: string
  ): Task {
    const now = new Date();
    const taskId = id || this.generateId();
    
    return new Task(
      {
        ...props,
        createdAt: now,
        updatedAt: now,
      },
      taskId
    );
  }

  public updateTitle(title: string): Task {
    if (!title || title.trim().length === 0) {
      throw new Error('Task title cannot be empty');
    }
    
    return new Task(
      {
        ...this.props,
        title: title.trim(),
        updatedAt: new Date(),
      },
      this.id
    );
  }

  public updateDescription(description: string): Task {
    return new Task(
      {
        ...this.props,
        description: description.trim(),
        updatedAt: new Date(),
      },
      this.id
    );
  }

  public updateStatus(newStatus: TaskStatus): Task {
    if (!this.props.status.canTransitionTo(newStatus)) {
      throw new Error(
        `Cannot transition from ${this.props.status.value} to ${newStatus.value}`
      );
    }
    
    return new Task(
      {
        ...this.props,
        status: newStatus,
        updatedAt: new Date(),
      },
      this.id
    );
  }

  public updatePriority(priority: TaskPriority): Task {
    return new Task(
      {
        ...this.props,
        priority,
        updatedAt: new Date(),
      },
      this.id
    );
  }

  public updateDueDate(dueDate: Date | undefined): Task {
    return new Task(
      {
        ...this.props,
        dueDate,
        updatedAt: new Date(),
      },
      this.id
    );
  }

  public assignToProject(projectId: string | undefined): Task {
    return new Task(
      {
        ...this.props,
        projectId,
        updatedAt: new Date(),
      },
      this.id
    );
  }

  public addTag(tagId: string): Task {
    if (this.props.tagIds.includes(tagId)) {
      return this;
    }
    
    return new Task(
      {
        ...this.props,
        tagIds: [...this.props.tagIds, tagId],
        updatedAt: new Date(),
      },
      this.id
    );
  }

  public removeTag(tagId: string): Task {
    return new Task(
      {
        ...this.props,
        tagIds: this.props.tagIds.filter((id) => id !== tagId),
        updatedAt: new Date(),
      },
      this.id
    );
  }

  public isOverdue(): boolean {
    if (!this.props.dueDate) {
      return false;
    }
    
    return (
      this.props.dueDate < new Date() && !this.props.status.isCompleted()
    );
  }

  public isUrgent(): boolean {
    return this.props.priority.value === 'URGENT' || this.isOverdue();
  }

  private static generateId(): string {
    return `task_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }
}