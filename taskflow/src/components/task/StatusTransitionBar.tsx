import React from 'react';
import { TaskStatus } from '@/domain/valueObjects/TaskStatus';

interface StatusTransitionBarProps {
  currentStatus: TaskStatus;
  onStatusChange: (status: string) => void;
  disabled?: boolean;
}

const statusOrder = ['TODO', 'IN_PROGRESS', 'REVIEW', 'DONE'];

const statusStyles: Record<string, string> = {
  'TODO': 'bg-gray-100 text-gray-800 hover:bg-gray-200',
  'IN_PROGRESS': 'bg-blue-100 text-blue-800 hover:bg-blue-200',
  'REVIEW': 'bg-yellow-100 text-yellow-800 hover:bg-yellow-200',
  'DONE': 'bg-green-100 text-green-800 hover:bg-green-200',
};

export const StatusTransitionBar: React.FC<StatusTransitionBarProps> = ({ 
  currentStatus, 
  onStatusChange,
  disabled = false 
}) => {
  const formatStatus = (status: string) => {
    return status.replace(/_/g, ' ').toLowerCase()
      .split(' ')
      .map(word => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ');
  };

  const canTransitionTo = (targetStatus: string): boolean => {
    const currentIndex = statusOrder.indexOf(currentStatus.value);
    const targetIndex = statusOrder.indexOf(targetStatus);
    return targetIndex >= currentIndex;
  };

  return (
    <div className="mt-3 pt-3 border-t border-gray-200">
      <div className="flex gap-1">
        {statusOrder.map((status) => {
          const isCurrent = currentStatus.value === status;
          const canTransition = canTransitionTo(status);
          
          return (
            <button
              key={status}
              onClick={(e) => {
                e.stopPropagation();
                if (canTransition && !isCurrent) {
                  onStatusChange(status);
                }
              }}
              disabled={disabled || !canTransition || isCurrent}
              className={`px-2 py-1 rounded text-xs transition-colors ${
                isCurrent
                  ? statusStyles[status]
                  : canTransition
                  ? 'bg-gray-200 text-gray-600 hover:bg-gray-300 cursor-pointer'
                  : 'bg-gray-100 text-gray-400 cursor-not-allowed'
              }`}
            >
              {formatStatus(status)}
            </button>
          );
        })}
      </div>
    </div>
  );
};