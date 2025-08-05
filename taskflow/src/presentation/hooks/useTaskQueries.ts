import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Task } from '@/domain/entities/Task';
import { TaskStatus } from '@/domain/valueObjects/TaskStatus';
import { TaskPriority } from '@/domain/valueObjects/TaskPriority';

// API response types
interface TaskListResponse {
  tasks: Array<{
    id: string;
    title: string;
    description?: string;
    status: string;
    priority: string;
    dueDate?: string;
    userId: string;
    projectId?: string;
    tagIds: string[];
    createdAt: string;
    updatedAt: string;
    isOverdue: boolean;
    isUrgent: boolean;
  }>;
  total: number;
  overdueTasks: string[];
  urgentTasks: string[];
}

interface TaskResponse {
  task: {
    id: string;
    title: string;
    description?: string;
    status: string;
    priority: string;
    dueDate?: string;
    userId: string;
    projectId?: string;
    tagIds: string[];
    createdAt: string;
    updatedAt: string;
    isOverdue: boolean;
    isUrgent: boolean;
  };
}

// Query keys factory
export const taskKeys = {
  all: ['tasks'] as const,
  lists: () => [...taskKeys.all, 'list'] as const,
  list: (filters: Record<string, any>) => [...taskKeys.lists(), filters] as const,
  details: () => [...taskKeys.all, 'detail'] as const,
  detail: (id: string) => [...taskKeys.details(), id] as const,
};

// Fetch tasks hook
export function useTasks(userId: string, filters?: {
  includeCompleted?: boolean;
  sortByPriority?: boolean;
}) {
  return useQuery({
    queryKey: taskKeys.list({ userId, ...filters }),
    queryFn: async () => {
      const params = new URLSearchParams({
        userId,
        includeCompleted: String(filters?.includeCompleted ?? false),
        sortByPriority: String(filters?.sortByPriority ?? true),
      });

      const response = await fetch(`/api/tasks?${params}`);
      if (!response.ok) {
        throw new Error('Failed to fetch tasks');
      }

      const data: TaskListResponse = await response.json();
      return data;
    },
  });
}

// Fetch single task hook
export function useTask(taskId: string | null) {
  return useQuery({
    queryKey: taskKeys.detail(taskId!),
    queryFn: async () => {
      const response = await fetch(`/api/tasks/${taskId}`);
      if (!response.ok) {
        throw new Error('Failed to fetch task');
      }

      const data: TaskResponse = await response.json();
      return data.task;
    },
    enabled: !!taskId,
  });
}

// Create task mutation
export function useCreateTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (taskData: {
      title: string;
      description?: string;
      priority?: string;
      dueDate?: string;
      userId: string;
      projectId?: string;
      tagIds?: string[];
    }) => {
      const response = await fetch('/api/tasks', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(taskData),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || 'Failed to create task');
      }

      const data: TaskResponse = await response.json();
      return data.task;
    },
    onSuccess: (newTask) => {
      // Invalidate all task lists
      queryClient.invalidateQueries({ queryKey: taskKeys.lists() });
    },
  });
}

// Update task status mutation
export function useUpdateTaskStatus() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({
      taskId,
      status,
      userId,
    }: {
      taskId: string;
      status: string;
      userId: string;
    }) => {
      const response = await fetch(`/api/tasks/${taskId}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ status, userId }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || 'Failed to update task');
      }

      const data: TaskResponse = await response.json();
      return data.task;
    },
    onSuccess: (updatedTask) => {
      // Update the task in all queries
      queryClient.invalidateQueries({ queryKey: taskKeys.lists() });
      queryClient.invalidateQueries({ queryKey: taskKeys.detail(updatedTask.id) });
    },
  });
}

// Delete task mutation
export function useDeleteTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (taskId: string) => {
      const response = await fetch(`/api/tasks/${taskId}`, {
        method: 'DELETE',
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || 'Failed to delete task');
      }
    },
    onSuccess: (_, deletedTaskId) => {
      // Remove from all queries
      queryClient.invalidateQueries({ queryKey: taskKeys.lists() });
      queryClient.removeQueries({ queryKey: taskKeys.detail(deletedTaskId) });
    },
  });
}