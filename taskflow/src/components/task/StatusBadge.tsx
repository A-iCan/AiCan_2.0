import React from 'react';
import { TaskStatus } from '@/domain/valueObjects/TaskStatus';

interface StatusBadgeProps {
  status: TaskStatus;
  size?: 'sm' | 'md' | 'lg';
}

const statusStyles: Record<string, string> = {
  'TODO': 'bg-gray-100 text-gray-800',
  'IN_PROGRESS': 'bg-blue-100 text-blue-800',
  'REVIEW': 'bg-yellow-100 text-yellow-800',
  'DONE': 'bg-green-100 text-green-800',
};

const sizeStyles = {
  sm: 'px-1.5 py-0.5 text-xs',
  md: 'px-2 py-1 text-xs',
  lg: 'px-3 py-1.5 text-sm',
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, size = 'md' }) => {
  const formatStatus = (value: string) => {
    return value.replace(/_/g, ' ').toLowerCase()
      .split(' ')
      .map(word => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ');
  };

  return (
    <span
      className={`rounded-full font-medium ${statusStyles[status.value]} ${sizeStyles[size]}`}
    >
      {formatStatus(status.value)}
    </span>
  );
};