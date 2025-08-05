import { create } from 'zustand';
import { Task, TaskStatus } from '../../domain/models/Task';
import { container } from '../../infrastructure/di/Container';

interface TaskState {
  tasks: Task[];
  selectedTask: Task | null;
  isLoading: boolean;
  error: string | null;
  
  // Actions
  loadTasks: () => Promise<void>;
  loadTasksByProject: (projectId: string) => Promise<void>;
  selectTask: (task: Task | null) => void;
  updateTaskStatus: (taskId: string, status: TaskStatus) => Promise<void>;
  deleteTask: (taskId: string) => Promise<void>;
  clearError: () => void;
}

export const useTaskStore = create<TaskState>((set, get) => ({
  tasks: [],
  selectedTask: null,
  isLoading: false,
  error: null,

  loadTasks: async () => {
    set({ isLoading: true, error: null });
    try {
      const taskService = container.getTaskService();
      const tasks = await taskService.getAllTasks();
      set({ tasks, isLoading: false });
    } catch (error) {
      set({ 
        error: error instanceof Error ? error.message : 'Failed to load tasks',
        isLoading: false 
      });
    }
  },

  loadTasksByProject: async (projectId: string) => {
    set({ isLoading: true, error: null });
    try {
      const taskService = container.getTaskService();
      const tasks = await taskService.getTasksByProject(projectId);
      set({ tasks, isLoading: false });
    } catch (error) {
      set({ 
        error: error instanceof Error ? error.message : 'Failed to load tasks',
        isLoading: false 
      });
    }
  },

  selectTask: (task: Task | null) => {
    set({ selectedTask: task });
  },

  updateTaskStatus: async (taskId: string, status: TaskStatus) => {
    try {
      const taskService = container.getTaskService();
      const updatedTask = await taskService.updateTask({ id: taskId, status });
      
      const { tasks } = get();
      const updatedTasks = tasks.map(task => 
        task.id === taskId ? updatedTask : task
      );
      
      set({ tasks: updatedTasks });
    } catch (error) {
      set({ 
        error: error instanceof Error ? error.message : 'Failed to update task'
      });
    }
  },

  deleteTask: async (taskId: string) => {
    try {
      const taskService = container.getTaskService();
      await taskService.deleteTask(taskId);
      
      const { tasks } = get();
      const updatedTasks = tasks.filter(task => task.id !== taskId);
      
      set({ tasks: updatedTasks, selectedTask: null });
    } catch (error) {
      set({ 
        error: error instanceof Error ? error.message : 'Failed to delete task'
      });
    }
  },

  clearError: () => {
    set({ error: null });
  }
}));