'use client'

import { useState, useEffect } from 'react'
import { Plus, Folder, Clock, CheckCircle, XCircle } from 'lucide-react'

interface Project {
  id: string
  name: string
  status: 'active' | 'completed' | 'failed' | 'paused'
  createdAt: string
  timeRemaining?: number
  currentPhase?: string
}

interface ProjectListProps {
  onSelectProject: (id: string) => void
  activeProject: string | null
}

export function ProjectList({ onSelectProject, activeProject }: ProjectListProps) {
  const [projects, setProjects] = useState<Project[]>([])
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    fetchProjects()
  }, [])

  const fetchProjects = async () => {
    try {
      const response = await fetch('/api/projects')
      const data = await response.json()
      setProjects(data.projects || [])
    } catch (error) {
      console.error('Failed to fetch projects:', error)
    } finally {
      setIsLoading(false)
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'active':
        return <Clock className="w-4 h-4 text-purple-400" />
      case 'completed':
        return <CheckCircle className="w-4 h-4 text-green-400" />
      case 'failed':
        return <XCircle className="w-4 h-4 text-red-400" />
      default:
        return <Folder className="w-4 h-4 text-gray-400" />
    }
  }

  const handleNewProject = async () => {
    const name = prompt('Enter project name:')
    if (name) {
      try {
        const response = await fetch('/api/projects', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name, description: `AI-powered ${name}` })
        })
        if (response.ok) {
          await fetchProjects()
        }
      } catch (error) {
        console.error('Failed to create project:', error)
      }
    }
  }

  return (
    <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-xl font-bold text-white">Projects</h3>
        <button
          onClick={handleNewProject}
          className="p-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg transition-colors"
        >
          <Plus className="w-5 h-5" />
        </button>
      </div>

      {isLoading ? (
        <div className="text-center py-8">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-purple-400 mx-auto"></div>
        </div>
      ) : projects.length === 0 ? (
        <div className="text-center py-8">
          <Folder className="w-12 h-12 text-gray-600 mx-auto mb-3" />
          <p className="text-gray-400">No projects yet</p>
          <button
            onClick={handleNewProject}
            className="mt-3 text-purple-400 hover:text-purple-300 text-sm"
          >
            Create your first project
          </button>
        </div>
      ) : (
        <div className="space-y-2">
          {projects.map((project) => (
            <button
              key={project.id}
              onClick={() => onSelectProject(project.id)}
              className={`
                w-full text-left p-3 rounded-lg transition-all duration-200
                ${activeProject === project.id 
                  ? 'bg-purple-900/50 border border-purple-600' 
                  : 'bg-slate-700/30 hover:bg-slate-700/50 border border-transparent'
                }
              `}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  {getStatusIcon(project.status)}
                  <span className="font-medium text-white">{project.name}</span>
                </div>
                <span className="text-xs text-gray-400">{project.currentPhase}</span>
              </div>
              {project.status === 'active' && (
                <div className="mt-2 text-xs text-purple-400">
                  {Math.floor((project.timeRemaining || 0) / 3600)}h remaining
                </div>
              )}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}