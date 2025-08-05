import { create } from 'zustand';
import { devtools, persist } from 'zustand/middleware';
import { ITaskFiltersStore, TaskFilters } from './interfaces/ITaskFiltersStore';

const initialFilters: TaskFilters = {
  searchQuery: '',
};

export const useTaskFiltersStore = create<ITaskFiltersStore>()(
  devtools(
    persist(
      (set, get) => ({
        filters: initialFilters,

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

        setDateRangeFilter: (dueBefore, dueAfter) =>
          set((state) => ({
            filters: { ...state.filters, dueBefore, dueAfter },
          })),

        setTagsFilter: (tagIds) =>
          set((state) => ({
            filters: { ...state.filters, tagIds },
          })),

        clearFilters: () =>
          set({ filters: initialFilters }),

        getActiveFilterCount: () => {
          const filters = get().filters;
          let count = 0;
          
          if (filters.status) count++;
          if (filters.priority) count++;
          if (filters.projectId) count++;
          if (filters.searchQuery) count++;
          if (filters.dueBefore || filters.dueAfter) count++;
          if (filters.tagIds && filters.tagIds.length > 0) count++;
          
          return count;
        },
      }),
      {
        name: 'task-filters-storage',
      }
    )
  )
);