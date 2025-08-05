import { create } from 'zustand';
import { devtools, persist } from 'zustand/middleware';

export type SortField = 'createdAt' | 'updatedAt' | 'dueDate' | 'priority' | 'title' | 'status';
export type SortOrder = 'asc' | 'desc';

interface TaskSortingStore {
  sortBy: SortField;
  sortOrder: SortOrder;
  setSorting: (sortBy: SortField, sortOrder?: SortOrder) => void;
  toggleSortOrder: () => void;
}

export const useTaskSortingStore = create<TaskSortingStore>()(
  devtools(
    persist(
      (set, get) => ({
        sortBy: 'createdAt',
        sortOrder: 'desc',

        setSorting: (sortBy, sortOrder) => {
          if (sortOrder) {
            set({ sortBy, sortOrder });
          } else {
            // If changing to a different field, default to descending
            // If same field, toggle the order
            const currentSortBy = get().sortBy;
            const currentSortOrder = get().sortOrder;
            
            if (sortBy === currentSortBy) {
              set({ sortOrder: currentSortOrder === 'asc' ? 'desc' : 'asc' });
            } else {
              set({ sortBy, sortOrder: 'desc' });
            }
          }
        },

        toggleSortOrder: () =>
          set((state) => ({
            sortOrder: state.sortOrder === 'asc' ? 'desc' : 'asc',
          })),
      }),
      {
        name: 'task-sorting-storage',
      }
    )
  )
);