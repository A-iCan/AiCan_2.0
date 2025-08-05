import { create } from 'zustand';
import { devtools } from 'zustand/middleware';
import { Task, TaskStatus, TaskPriority } from '@/types/task';

interface TaskState {
  // State
  selectedTask: Task | null;
  filters: {
    status?: TaskStatus;
    priority?: TaskPriority;
    projectId?: string;
    searchQuery: string;
  };
  sortBy: 'createdAt' | 'dueDate' | 'priority' | 'title';
  sortOrder: 'asc' | 'desc';

  // Actions
  setSelectedTask: (task: Task | null) => void;
  setStatusFilter: (status?: TaskStatus) => void;
  setPriorityFilter: (priority?: TaskPriority) => void;
  setProjectFilter: (projectId?: string) => void;
  setSearchQuery: (query: string) => void;
  setSorting: (sortBy: TaskState['sortBy'], sortOrder: TaskState['sortOrder']) => void;
  clearFilters: () => void;
}

export const useTaskStore = create<TaskState>()(
  devtools(
    (set) => ({
      // Initial state
      selectedTask: null,
      filters: {
        searchQuery: '',
      },
      sortBy: 'createdAt',
      sortOrder: 'desc',

      // Actions
      setSelectedTask: (task) => set({ selectedTask: task }),
      
      setStatusFilter: (status) =>
        set((state) => ({
          filters: { ...state.filters, status },
        })),
      
      setPriorityFilter: (priority) =>
        set((state) => ({
          filters: { ...state.filters, priority },
        })),
      
      setProjectFilter: (projectId) =>
        set((state) => ({
          filters: { ...state.filters, projectId },
        })),
      
      setSearchQuery: (searchQuery) =>
        set((state) => ({
          filters: { ...state.filters, searchQuery },
        })),
      
      setSorting: (sortBy, sortOrder) =>
        set({ sortBy, sortOrder }),
      
      clearFilters: () =>
        set({
          filters: { searchQuery: '' },
        }),
    }),
    {
      name: 'task-store',
    }
  )
);