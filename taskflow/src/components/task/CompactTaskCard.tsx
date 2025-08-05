import React from 'react';
import { Task } from '@/domain/entities/Task';
import { StatusBadge } from './StatusBadge';
import { PriorityIndicator } from './PriorityIndicator';

interface CompactTaskCardProps {
  task: Task;
  onEdit?: (taskId: string) => void;
}

export const CompactTaskCard: React.FC<CompactTaskCardProps> = ({ task, onEdit }) => {
  return (
    <div 
      className="p-3 rounded border border-gray-200 hover:bg-gray-50 cursor-pointer transition-colors"
      onClick={() => onEdit?.(task.id)}
    >
      <div className="flex items-center justify-between gap-3">
        <div className="flex-1 min-w-0">
          <h4 className="text-sm font-medium text-gray-900 truncate">
            {task.title}
          </h4>
        </div>
        <div className="flex items-center gap-2 flex-shrink-0">
          <PriorityIndicator priority={task.priority} showLabel={false} />
          <StatusBadge status={task.status} size="sm" />
        </div>
      </div>
    </div>
  );
};