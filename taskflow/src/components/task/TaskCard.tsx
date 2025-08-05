import React from 'react';
import { Task, TaskStatus, TaskPriority } from '@/types/task';
import { useUpdateTask, useDeleteTask } from '@/lib/hooks/useTasks';
import { useTaskStore } from '@/lib/stores/taskStore';

interface TaskCardProps {
  task: Task;
  userId: string;
}

const priorityColors = {
  [TaskPriority.LOW]: 'border-green-200 bg-green-50',
  [TaskPriority.MEDIUM]: 'border-yellow-200 bg-yellow-50',
  [TaskPriority.HIGH]: 'border-orange-200 bg-orange-50',
  [TaskPriority.URGENT]: 'border-red-200 bg-red-50',
};

const statusColors = {
  [TaskStatus.TODO]: 'bg-gray-100 text-gray-800',
  [TaskStatus.IN_PROGRESS]: 'bg-blue-100 text-blue-800',
  [TaskStatus.REVIEW]: 'bg-yellow-100 text-yellow-800',
  [TaskStatus.DONE]: 'bg-green-100 text-green-800',
};

export const TaskCard: React.FC<TaskCardProps> = ({ task, userId: _ }) => {
  const updateTask = useUpdateTask();
  const deleteTask = useDeleteTask();
  const setSelectedTask = useTaskStore((state) => state.setSelectedTask);

  const handleStatusChange = (newStatus: TaskStatus) => {
    updateTask.mutate({
      id: task.id,
      task: { status: newStatus },
    });
  };

  const handleDelete = () => {
    if (window.confirm('Are you sure you want to delete this task?')) {
      deleteTask.mutate(task.id);
    }
  };

  const isOverdue = task.dueDate && new Date(task.dueDate) < new Date();

  return (
    <div
      className={`p-4 rounded-lg border-2 cursor-pointer transition-all hover:shadow-md ${
        priorityColors[task.priority]
      } ${isOverdue ? 'ring-2 ring-red-300' : ''}`}
      onClick={() => setSelectedTask(task)}
    >
      <div className="flex justify-between items-start mb-2">
        <h3 className="font-semibold text-lg text-gray-900 line-clamp-2">
          {task.title}
        </h3>
        <div className="flex gap-2">
          <span
            className={`px-2 py-1 rounded-full text-xs font-medium ${
              statusColors[task.status]
            }`}
          >
            {task.status.replace('_', ' ')}
          </span>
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
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-500">Priority:</span>
          <span className="text-xs font-medium capitalize">
            {task.priority.toLowerCase()}
          </span>
        </div>
        
        {task.dueDate && (
          <div className={`text-xs ${isOverdue ? 'text-red-600 font-medium' : 'text-gray-500'}`}>
            Due: {new Date(task.dueDate).toLocaleDateString()}
          </div>
        )}
      </div>

      <div className="mt-3 pt-3 border-t border-gray-200">
        <div className="flex gap-1">
          {Object.values(TaskStatus).map((status) => (
            <button
              key={status}
              onClick={(e) => {
                e.stopPropagation();
                handleStatusChange(status);
              }}
              disabled={updateTask.isPending}
              className={`px-2 py-1 rounded text-xs transition-colors ${
                task.status === status
                  ? statusColors[status]
                  : 'bg-gray-200 text-gray-600 hover:bg-gray-300'
              }`}
            >
              {status.replace('_', ' ')}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};