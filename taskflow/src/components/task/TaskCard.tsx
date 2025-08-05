import React from 'react';
import { Task } from '@/domain/entities/Task';
import { TaskStatus } from '@/domain/valueObjects/TaskStatus';
import { TaskPriority } from '@/domain/valueObjects/TaskPriority';
import { ITaskCardProps } from './interfaces/ITaskCardProps';
import { StatusBadge } from './StatusBadge';
import { PriorityIndicator } from './PriorityIndicator';
import { DueDateDisplay } from './DueDateDisplay';
import { StatusTransitionBar } from './StatusTransitionBar';
import { CompactTaskCard } from './CompactTaskCard';

// Style mappings separated for Single Responsibility
const priorityStyles: Record<string, string> = {
  'LOW': 'border-green-200 bg-green-50',
  'MEDIUM': 'border-yellow-200 bg-yellow-50',
  'HIGH': 'border-orange-200 bg-orange-50',
  'URGENT': 'border-red-200 bg-red-50',
};

const statusStyles: Record<string, string> = {
  'TODO': 'bg-gray-100 text-gray-800',
  'IN_PROGRESS': 'bg-blue-100 text-blue-800',
  'REVIEW': 'bg-yellow-100 text-yellow-800',
  'DONE': 'bg-green-100 text-green-800',
};

export const TaskCard: React.FC<ITaskCardProps> = ({ 
  task, 
  onStatusChange, 
  onPriorityChange, 
  onEdit, 
  onDelete,
  isCompact = false 
}) => {
  const handleStatusChange = (newStatus: string) => {
    onStatusChange?.(task.id, newStatus);
  };

  const handleDelete = () => {
    if (window.confirm('Are you sure you want to delete this task?')) {
      onDelete?.(task.id);
    }
  };

  const handleCardClick = () => {
    onEdit?.(task.id);
  };

  const isOverdue = task.isOverdue();
  const isUrgent = task.isUrgent();

  if (isCompact) {
    return <CompactTaskCard task={task} onEdit={onEdit} />;
  }

  return (
    <div
      className={`p-4 rounded-lg border-2 cursor-pointer transition-all hover:shadow-md ${
        priorityStyles[task.priority.value]
      } ${isOverdue ? 'ring-2 ring-red-300' : ''}`}
      onClick={handleCardClick}
    >
      <div className="flex justify-between items-start mb-2">
        <h3 className="font-semibold text-lg text-gray-900 line-clamp-2">
          {task.title}
        </h3>
        <div className="flex gap-2">
          <StatusBadge status={task.status} />
          <button
            onClick={(e) => {
              e.stopPropagation();
              handleDelete();
            }}
            className="text-red-500 hover:text-red-700 text-sm"
            disabled={deleteTask.isPending}
          >
            ×
          </button>
        </div>
      </div>

      {task.description && (
        <p className="text-gray-600 text-sm mb-3 line-clamp-3">
          {task.description}
        </p>
      )}

      <div className="flex justify-between items-center">
        <PriorityIndicator priority={task.priority} />
        
        {task.dueDate && (
          <DueDateDisplay dueDate={task.dueDate} isOverdue={isOverdue} />
        )}
      </div>

      <StatusTransitionBar 
        currentStatus={task.status} 
        onStatusChange={handleStatusChange} 
      />
    </div>
  );
};