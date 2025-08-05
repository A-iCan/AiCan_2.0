import { Task } from '../../../domain/entities/Task';

export interface ITaskCardProps {
  task: Task;
  onStatusChange?: (taskId: string, newStatus: string) => void;
  onPriorityChange?: (taskId: string, newPriority: string) => void;
  onEdit?: (taskId: string) => void;
  onDelete?: (taskId: string) => void;
  isCompact?: boolean;
}