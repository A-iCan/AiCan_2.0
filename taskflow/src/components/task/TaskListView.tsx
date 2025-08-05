import React, { useState } from 'react';
import { TaskCard } from './TaskCard';
import { TaskFormModal } from './TaskFormModal';
import { useTaskFiltersStore } from '@/presentation/stores/taskFiltersStore';
import { useTaskSortingStore } from '@/presentation/stores/taskSortingStore';
import { useTaskSelectionStore } from '@/presentation/stores/taskSelectionStore';
import { useTasks, useUpdateTaskStatus, useDeleteTask } from '@/presentation/hooks/useTaskQueries';

interface TaskListViewProps {
  userId: string;
}

export const TaskListView: React.FC<TaskListViewProps> = ({ userId }) => {
  const [isTaskModalOpen, setIsTaskModalOpen] = useState(false);
  const [editingTask, setEditingTask] = useState<any>(null);

  // Store hooks
  const { filters } = useTaskFiltersStore();
  const { sortBy, sortOrder } = useTaskSortingStore();
  const { selectTask, isTaskSelected } = useTaskSelectionStore();

  // Query hooks
  const { data, isLoading, error } = useTasks(userId, {
    includeCompleted: false,
    sortByPriority: true,
  });

  const updateTaskStatus = useUpdateTaskStatus();
  const deleteTask = useDeleteTask();

  const handleStatusChange = async (taskId: string, newStatus: string) => {
    try {
      await updateTaskStatus.mutateAsync({
        taskId,
        status: newStatus,
        userId,
      });
    } catch (error) {
      console.error('Failed to update task status:', error);
    }
  };

  const handleTaskEdit = (taskId: string) => {
    const task = data?.tasks.find(t => t.id === taskId);
    if (task) {
      setEditingTask(task);
      setIsTaskModalOpen(true);
    }
  };

  const handleTaskDelete = async (taskId: string) => {
    try {
      await deleteTask.mutateAsync(taskId);
    } catch (error) {
      console.error('Failed to delete task:', error);
    }
  };

  const handleCreateTask = () => {
    setEditingTask(null);
    setIsTaskModalOpen(true);
  };

  const handleCloseModal = () => {
    setIsTaskModalOpen(false);
    setEditingTask(null);
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-8">
        <p className="text-red-600">Failed to load tasks. Please try again.</p>
      </div>
    );
  }

  const tasks = data?.tasks || [];

  return (
    <div className="space-y-6">
      {/* Header with Create Button */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Tasks</h1>
          <p className="text-sm text-gray-600">
            {tasks.length} tasks • {data?.overdueTasks.length || 0} overdue • {data?.urgentTasks.length || 0} urgent
          </p>
        </div>
        <button
          onClick={handleCreateTask}
          className="px-4 py-2 bg-indigo-600 text-white rounded-md hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
        >
          Create Task
        </button>
      </div>

      {/* Task List */}
      {tasks.length === 0 ? (
        <div className="text-center py-12">
          <div className="mx-auto h-12 w-12 text-gray-400">
            <svg fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v10a2 2 0 002 2h8a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
          </div>
          <h3 className="mt-2 text-sm font-medium text-gray-900">No tasks</h3>
          <p className="mt-1 text-sm text-gray-500">Get started by creating a new task.</p>
          <div className="mt-6">
            <button
              onClick={handleCreateTask}
              className="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
            >
              Create Task
            </button>
          </div>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {tasks.map((task) => (
            <TaskCard
              key={task.id}
              task={{
                id: task.id,
                title: task.title,
                description: task.description,
                status: { value: task.status, isCompleted: () => task.status === 'DONE' },
                priority: { value: task.priority },
                dueDate: task.dueDate ? new Date(task.dueDate) : undefined,
                userId: task.userId,
                projectId: task.projectId,
                tagIds: task.tagIds,
                createdAt: new Date(task.createdAt),
                updatedAt: new Date(task.updatedAt),
                isOverdue: () => task.isOverdue,
                isUrgent: () => task.isUrgent,
              } as any}
              onStatusChange={handleStatusChange}
              onEdit={handleTaskEdit}
              onDelete={handleTaskDelete}
            />
          ))}
        </div>
      )}

      {/* Task Form Modal */}
      <TaskFormModal
        isOpen={isTaskModalOpen}
        onClose={handleCloseModal}
        task={editingTask}
        userId={userId}
      />
    </div>
  );
};