import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface Project {
  id: string
  name: string
  status: 'active' | 'completed' | 'failed' | 'paused'
  createdAt: string
  timeRemaining: number
  currentPhase: string
  phases: Phase[]
  isActive?: boolean
}

interface Phase {
  id: string
  name: string
  status: 'pending' | 'active' | 'completed' | 'failed'
  startTime?: string
  endTime?: string
  logs: string[]
  artifacts: any[]
}

interface Metrics {
  productivity: string | number
  codeVelocity: number
  testCoverage: number
  deployFreq: number
  health: number
  activeAgents: number
}

interface AppState {
  // Projects
  projects: Project[]
  activeProject: string | null
  isLoadingProjects: boolean
  
  // Sprint
  isSprintRunning: boolean
  sprintTimeRemaining: number
  currentPhase: string
  
  // Metrics
  metrics: Metrics | null
  
  // Sync
  lastNotionSync: Date | null
  isSyncing: boolean
  
  // Actions
  setProjects: (projects: Project[]) => void
  setActiveProject: (id: string | null) => void
  addProject: (project: Project) => void
  updateProject: (id: string, updates: Partial<Project>) => void
  
  // Sprint Actions
  setSprintRunning: (running: boolean) => void
  setSprintTimeRemaining: (time: number) => void
  setCurrentPhase: (phase: string) => void
  
  // Metrics Actions
  setMetrics: (metrics: Metrics) => void
  
  // Sync Actions
  setLastNotionSync: (date: Date) => void
  setSyncing: (syncing: boolean) => void
  
  // Loading
  setLoadingProjects: (loading: boolean) => void
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      // Initial State
      projects: [],
      activeProject: null,
      isLoadingProjects: true,
      isSprintRunning: false,
      sprintTimeRemaining: 24 * 60 * 60,
      currentPhase: 'capture',
      metrics: null,
      lastNotionSync: null,
      isSyncing: false,
      
      // Project Actions
      setProjects: (projects) => set({ projects }),
      setActiveProject: (id) => set({ activeProject: id }),
      addProject: (project) => set((state) => ({ 
        projects: [...state.projects, project] 
      })),
      updateProject: (id, updates) => set((state) => ({
        projects: state.projects.map(p => 
          p.id === id ? { ...p, ...updates } : p
        )
      })),
      
      // Sprint Actions
      setSprintRunning: (running) => set({ isSprintRunning: running }),
      setSprintTimeRemaining: (time) => set({ sprintTimeRemaining: time }),
      setCurrentPhase: (phase) => set({ currentPhase: phase }),
      
      // Metrics Actions
      setMetrics: (metrics) => set({ metrics }),
      
      // Sync Actions
      setLastNotionSync: (date) => set({ lastNotionSync: date }),
      setSyncing: (syncing) => set({ isSyncing: syncing }),
      
      // Loading
      setLoadingProjects: (loading) => set({ isLoadingProjects: loading }),
    }),
    {
      name: 'aican-fly-storage',
      partialize: (state) => ({
        activeProject: state.activeProject,
        lastNotionSync: state.lastNotionSync,
      }),
    }
  )
)