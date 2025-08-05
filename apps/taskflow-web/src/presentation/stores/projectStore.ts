import { create } from 'zustand';
import { Project, ProjectStatus } from '../../domain/models/Project';
import { container } from '../../infrastructure/di/Container';

interface ProjectState {
  projects: Project[];
  selectedProject: Project | null;
  isLoading: boolean;
  error: string | null;
  
  // Actions
  loadProjects: () => Promise<void>;
  selectProject: (project: Project | null) => void;
  updateProjectStatus: (projectId: string, status: ProjectStatus) => Promise<void>;
  deleteProject: (projectId: string) => Promise<void>;
  clearError: () => void;
}

export const useProjectStore = create<ProjectState>((set, get) => ({
  projects: [],
  selectedProject: null,
  isLoading: false,
  error: null,

  loadProjects: async () => {
    set({ isLoading: true, error: null });
    try {
      const projectService = container.getProjectService();
      const projects = await projectService.getAllProjects();
      set({ projects, isLoading: false });
    } catch (error) {
      set({ 
        error: error instanceof Error ? error.message : 'Failed to load projects',
        isLoading: false 
      });
    }
  },

  selectProject: (project: Project | null) => {
    set({ selectedProject: project });
  },

  updateProjectStatus: async (projectId: string, status: ProjectStatus) => {
    try {
      const projectService = container.getProjectService();
      const updatedProject = await projectService.updateProject({ id: projectId, status });
      
      const { projects } = get();
      const updatedProjects = projects.map(project => 
        project.id === projectId ? updatedProject : project
      );
      
      set({ projects: updatedProjects });
    } catch (error) {
      set({ 
        error: error instanceof Error ? error.message : 'Failed to update project'
      });
    }
  },

  deleteProject: async (projectId: string) => {
    try {
      const projectService = container.getProjectService();
      await projectService.deleteProject(projectId);
      
      const { projects } = get();
      const updatedProjects = projects.filter(project => project.id !== projectId);
      
      set({ projects: updatedProjects, selectedProject: null });
    } catch (error) {
      set({ 
        error: error instanceof Error ? error.message : 'Failed to delete project'
      });
    }
  },

  clearError: () => {
    set({ error: null });
  }
}));