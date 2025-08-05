import { Task } from '../entities/Task';
import { TaskStatus } from '../valueObjects/TaskStatus';
import { TaskPriority } from '../valueObjects/TaskPriority';

export interface ITaskQuery {
  userId?: string;
  projectId?: string;
  status?: TaskStatus;
  priority?: TaskPriority;
  tagIds?: string[];
  dueBefore?: Date;
  dueAfter?: Date;
}

export interface ITaskRepository {
  findById(id: string): Promise<Task | null>;
  findByQuery(query: ITaskQuery): Promise<Task[]>;
  save(task: Task): Promise<Task>;
  delete(id: string): Promise<void>;
}