'use client';

import { useEffect } from 'react';
import { useTaskStore } from '../stores/taskStore';
import { useProjectStore } from '../stores/projectStore';
import { TaskBoard } from './TaskBoard';
import { ProjectSelector } from './ProjectSelector';

export function TaskDashboard() {
  const { 
    tasks, 
    isLoading: tasksLoading, 
    error: tasksError, 
    loadTasks,
    clearError: clearTasksError 
  } = useTaskStore();
  
  const { 
    projects, 
    selectedProject, 
    isLoading: projectsLoading, 
    error: projectsError, 
    loadProjects,
    clearError: clearProjectsError 
  } = useProjectStore();

  useEffect(() => {
    loadProjects();
    loadTasks();
  }, [loadProjects, loadTasks]);

  const isLoading = tasksLoading || projectsLoading;
  const error = tasksError || projectsError;

  const clearError = () => {
    clearTasksError();
    clearProjectsError();
  };

  if (isLoading && projects.length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-bold text-gray-900 dark:text-white">
            Task Dashboard
          </h2>
          <p className="mt-2 text-gray-600 dark:text-gray-400">
            Manage your tasks and projects efficiently
          </p>
        </div>
        
        <div className="flex items-center space-x-4">
          <ProjectSelector />
          <button className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
            New Task
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg flex items-center justify-between">
          <span>{error}</span>
          <button 
            onClick={clearError}
            className="text-red-500 hover:text-red-700"
          >
            ×
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div className="lg:col-span-1">
          <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Quick Stats
            </h3>
            <div className="space-y-4">
              <div className="flex justify-between">
                <span className="text-gray-600 dark:text-gray-400">Total Tasks</span>
                <span className="font-semibold text-gray-900 dark:text-white">
                  {tasks.length}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600 dark:text-gray-400">In Progress</span>
                <span className="font-semibold text-blue-600">
                  {tasks.filter(t => t.status === 'in_progress').length}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600 dark:text-gray-400">Completed</span>
                <span className="font-semibold text-green-600">
                  {tasks.filter(t => t.status === 'done').length}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600 dark:text-gray-400">Projects</span>
                <span className="font-semibold text-gray-900 dark:text-white">
                  {projects.length}
                </span>
              </div>
            </div>
          </div>
        </div>

        <div className="lg:col-span-3">
          <TaskBoard tasks={selectedProject ? tasks.filter(t => t.projectId === selectedProject.id) : tasks} />
        </div>
      </div>
    </div>
  );
}