import React from 'react';
import { TaskPriority } from '@/domain/valueObjects/TaskPriority';

interface PriorityIndicatorProps {
  priority: TaskPriority;
  showLabel?: boolean;
}

const priorityColors: Record<string, string> = {
  'LOW': 'text-green-600',
  'MEDIUM': 'text-yellow-600',
  'HIGH': 'text-orange-600',
  'URGENT': 'text-red-600',
};

const priorityIcons: Record<string, string> = {
  'LOW': '▽',
  'MEDIUM': '◇',
  'HIGH': '△',
  'URGENT': '⚠',
};

export const PriorityIndicator: React.FC<PriorityIndicatorProps> = ({ 
  priority, 
  showLabel = true 
}) => {
  return (
    <div className="flex items-center gap-2">
      <span className={`text-sm ${priorityColors[priority.value]}`}>
        {priorityIcons[priority.value]}
      </span>
      {showLabel && (
        <>
          <span className="text-xs text-gray-500">Priority:</span>
          <span className={`text-xs font-medium capitalize ${priorityColors[priority.value]}`}>
            {priority.value.toLowerCase()}
          </span>
        </>
      )}
    </div>
  );
};