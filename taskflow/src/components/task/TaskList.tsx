import React, { useMemo } from 'react';
import { TaskPriority } from '@/types/task';
import { useTasks } from '@/lib/hooks/useTasks';
import { useTaskStore } from '@/lib/stores/taskStore';
import { TaskCard } from './TaskCard';

interface TaskListProps {
  userId: string;
}

export const TaskList: React.FC<TaskListProps> = ({ userId }) => {
  const { data: tasks = [], isLoading, error } = useTasks(userId);
  const { filters, sortBy, sortOrder } = useTaskStore();

  const filteredAndSortedTasks = useMemo(() => {
    let result = [...tasks];

    // Apply filters
    if (filters.status) {
      result = result.filter((task) => task.status === filters.status);
    }

    if (filters.priority) {
      result = result.filter((task) => task.priority === filters.priority);
    }

    if (filters.projectId) {
      result = result.filter((task) => task.projectId === filters.projectId);
    }

    if (filters.searchQuery) {
      const query = filters.searchQuery.toLowerCase();
      result = result.filter(
        (task) =>
          task.title.toLowerCase().includes(query) ||
          task.description?.toLowerCase().includes(query)
      );
    }

    // Apply sorting
    result.sort((a, b) => {
      let compareValue = 0;

      switch (sortBy) {
        case 'title':
          compareValue = a.title.localeCompare(b.title);
          break;
        case 'createdAt':
          compareValue = new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime();
          break;
        case 'dueDate': {
          const aDue = a.dueDate ? new Date(a.dueDate).getTime() : Infinity;
          const bDue = b.dueDate ? new Date(b.dueDate).getTime() : Infinity;
          compareValue = aDue - bDue;
          break;
        }
        case 'priority': {
          const priorityOrder = {
            [TaskPriority.LOW]: 1,
            [TaskPriority.MEDIUM]: 2,
            [TaskPriority.HIGH]: 3,
            [TaskPriority.URGENT]: 4,
          };
          compareValue = priorityOrder[a.priority] - priorityOrder[b.priority];
          break;
        }
      }

      return sortOrder === 'asc' ? compareValue : -compareValue;
    });

    return result;
  }, [tasks, filters, sortBy, sortOrder]);

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <div className="text-red-600 mb-2">Failed to load tasks</div>
        <div className="text-gray-500 text-sm">
          {error instanceof Error ? error.message : 'Unknown error occurred'}
        </div>
      </div>
    );
  }

  if (filteredAndSortedTasks.length === 0) {
    return (
      <div className="text-center py-12">
        <div className="text-gray-500 mb-2">No tasks found</div>
        <div className="text-gray-400 text-sm">
          {tasks.length === 0
            ? 'Create your first task to get started'
            : 'Try adjusting your filters'}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="text-sm text-gray-500 mb-4">
        Showing {filteredAndSortedTasks.length} of {tasks.length} tasks
      </div>
      
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {filteredAndSortedTasks.map((task) => (
          <TaskCard 
            key={task.id} 
            task={task as any} 
          />
        ))}
      </div>
    </div>
  );
};