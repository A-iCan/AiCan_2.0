'use client';

import { useProjectStore } from '../stores/projectStore';

export function ProjectSelector() {
  const { projects, selectedProject, selectProject } = useProjectStore();

  return (
    <div className="relative">
      <select
        value={selectedProject?.id || ''}
        onChange={(e) => {
          const project = projects.find(p => p.id === e.target.value);
          selectProject(project || null);
        }}
        className="block w-48 px-3 py-2 border border-gray-300 rounded-lg bg-white text-gray-900 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
      >
        <option value="">All Projects</option>
        {projects.map((project) => (
          <option key={project.id} value={project.id}>
            {project.name}
          </option>
        ))}
      </select>
    </div>
  );
}