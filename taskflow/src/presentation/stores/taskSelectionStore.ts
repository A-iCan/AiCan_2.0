import { create } from 'zustand';
import { devtools } from 'zustand/middleware';
import { Task } from '@/domain/entities/Task';

interface TaskSelectionStore {
  selectedTaskId: string | null;
  selectedTaskIds: Set<string>;
  isMultiSelectMode: boolean;
  
  selectTask: (taskId: string) => void;
  deselectTask: () => void;
  toggleTaskSelection: (taskId: string) => void;
  selectMultipleTasks: (taskIds: string[]) => void;
  clearSelection: () => void;
  toggleMultiSelectMode: () => void;
  isTaskSelected: (taskId: string) => boolean;
}

export const useTaskSelectionStore = create<TaskSelectionStore>()(
  devtools(
    (set, get) => ({
      selectedTaskId: null,
      selectedTaskIds: new Set<string>(),
      isMultiSelectMode: false,

      selectTask: (taskId) => {
        const isMultiSelectMode = get().isMultiSelectMode;
        
        if (isMultiSelectMode) {
          set((state) => ({
            selectedTaskIds: new Set(state.selectedTaskIds).add(taskId),
          }));
        } else {
          set({ selectedTaskId: taskId });
        }
      },

      deselectTask: () => set({ selectedTaskId: null }),

      toggleTaskSelection: (taskId) => {
        set((state) => {
          const newSelectedIds = new Set(state.selectedTaskIds);
          if (newSelectedIds.has(taskId)) {
            newSelectedIds.delete(taskId);
          } else {
            newSelectedIds.add(taskId);
          }
          return { selectedTaskIds: newSelectedIds };
        });
      },

      selectMultipleTasks: (taskIds) => {
        set({ selectedTaskIds: new Set(taskIds) });
      },

      clearSelection: () => {
        set({
          selectedTaskId: null,
          selectedTaskIds: new Set<string>(),
        });
      },

      toggleMultiSelectMode: () => {
        set((state) => ({
          isMultiSelectMode: !state.isMultiSelectMode,
          selectedTaskId: null,
          selectedTaskIds: new Set<string>(),
        }));
      },

      isTaskSelected: (taskId) => {
        const state = get();
        return state.isMultiSelectMode
          ? state.selectedTaskIds.has(taskId)
          : state.selectedTaskId === taskId;
      },
    }),
    {
      name: 'task-selection-store',
    }
  )
);