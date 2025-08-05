'use client';

import { Task, TaskStatus } from '../../domain/models/Task';
import { TaskCard } from './TaskCard';

interface TaskBoardProps {
  tasks: Task[];
}

const columns = [
  { id: TaskStatus.TODO, title: 'To Do', color: 'gray' },
  { id: TaskStatus.IN_PROGRESS, title: 'In Progress', color: 'blue' },
  { id: TaskStatus.REVIEW, title: 'Review', color: 'yellow' },
  { id: TaskStatus.DONE, title: 'Done', color: 'green' }
];

export function TaskBoard({ tasks }: TaskBoardProps) {
  const getTasksByStatus = (status: TaskStatus) => {
    return tasks.filter(task => task.status === status);
  };

  const getColumnColor = (color: string) => {
    switch (color) {
      case 'gray':
        return 'border-gray-200 bg-gray-50';
      case 'blue':
        return 'border-blue-200 bg-blue-50';
      case 'yellow':
        return 'border-yellow-200 bg-yellow-50';
      case 'green':
        return 'border-green-200 bg-green-50';
      default:
        return 'border-gray-200 bg-gray-50';
    }
  };

  const getHeaderColor = (color: string) => {
    switch (color) {
      case 'gray':
        return 'text-gray-700 bg-gray-100';
      case 'blue':
        return 'text-blue-700 bg-blue-100';
      case 'yellow':
        return 'text-yellow-700 bg-yellow-100';
      case 'green':
        return 'text-green-700 bg-green-100';
      default:
        return 'text-gray-700 bg-gray-100';
    }
  };

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow overflow-hidden">
      <div className="p-6">
        <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-6">
          Task Board
        </h3>
        
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {columns.map((column) => {
            const columnTasks = getTasksByStatus(column.id);
            
            return (
              <div key={column.id} className={`border-2 border-dashed rounded-lg p-4 min-h-[400px] ${getColumnColor(column.color)}`}>
                <div className={`flex items-center justify-between mb-4 px-3 py-2 rounded-lg ${getHeaderColor(column.color)}`}>
                  <h4 className="font-semibold">{column.title}</h4>
                  <span className="text-sm font-medium">
                    {columnTasks.length}
                  </span>
                </div>
                
                <div className="space-y-3">
                  {columnTasks.map((task) => (
                    <TaskCard key={task.id} task={task} />
                  ))}
                  
                  {columnTasks.length === 0 && (
                    <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                      <p className="text-sm">No tasks</p>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}