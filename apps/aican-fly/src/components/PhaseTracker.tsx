'use client'

import { useState, useEffect } from 'react'
import { CheckCircle2, Circle, Clock, AlertTriangle } from 'lucide-react'

interface Phase {
  id: string
  name: string
  status: 'pending' | 'active' | 'completed' | 'failed'
  startTime?: string
  endTime?: string
  logs: string[]
  artifacts: any[]
}

interface PhaseTrackerProps {
  isSprintRunning?: boolean
}

export function PhaseTracker({ isSprintRunning }: PhaseTrackerProps) {
  const [phases, setPhases] = useState<Phase[]>([
    { id: 'capture', name: 'Capture Requirements', status: 'pending', logs: [], artifacts: [] },
    { id: 'enrich', name: 'Enrich Content', status: 'pending', logs: [], artifacts: [] },
    { id: 'research', name: 'Research & Validate', status: 'pending', logs: [], artifacts: [] },
    { id: 'build', name: 'Build Implementation', status: 'pending', logs: [], artifacts: [] },
    { id: 'deploy', name: 'Deploy to Production', status: 'pending', logs: [], artifacts: [] },
  ])
  
  const [selectedPhase, setSelectedPhase] = useState<string | null>(null)

  useEffect(() => {
    if (isSprintRunning) {
      fetchPhaseStatus()
      const interval = setInterval(fetchPhaseStatus, 5000) // Poll every 5 seconds
      return () => clearInterval(interval)
    }
  }, [isSprintRunning])

  const fetchPhaseStatus = async () => {
    try {
      const response = await fetch(`/api/phases/status`)
      const data = await response.json()
      if (data.phases) {
        setPhases(data.phases)
      }
    } catch (error) {
      console.error('Failed to fetch phase status:', error)
    }
  }

  const runPhase = async (phaseId: string) => {
    try {
      const response = await fetch(`/api/phases/${phaseId}/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ phaseId })
      })
      const data = await response.json()
      console.log(`Phase ${phaseId} started:`, data)
      await fetchPhaseStatus()
    } catch (error) {
      console.error(`Failed to run phase ${phaseId}:`, error)
    }
  }

  const getPhaseIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle2 className="w-5 h-5 text-green-400" />
      case 'active':
        return <Clock className="w-5 h-5 text-purple-400 animate-spin" />
      case 'failed':
        return <AlertTriangle className="w-5 h-5 text-red-400" />
      default:
        return <Circle className="w-5 h-5 text-gray-500" />
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'bg-green-900/20 border-green-600'
      case 'active':
        return 'bg-purple-900/20 border-purple-600 animate-pulse'
      case 'failed':
        return 'bg-red-900/20 border-red-600'
      default:
        return 'bg-slate-800/50 border-slate-600'
    }
  }

  return (
    <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-6">
      <h3 className="text-xl font-bold text-white mb-4">Phase Tracker</h3>
      
      <div className="space-y-3">
        {phases.map((phase) => (
          <div
            key={phase.id}
            className={`
              border rounded-lg p-4 cursor-pointer transition-all duration-200
              ${getStatusColor(phase.status)}
              hover:border-purple-400
            `}
            onClick={() => setSelectedPhase(phase.id === selectedPhase ? null : phase.id)}
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                {getPhaseIcon(phase.status)}
                <div>
                  <h4 className="font-semibold text-white">{phase.name}</h4>
                  <p className="text-xs text-gray-400">
                    {phase.status === 'active' && 'In Progress...'}
                    {phase.status === 'completed' && `Completed ${phase.endTime || ''}`}
                    {phase.status === 'pending' && 'Not Started'}
                    {phase.status === 'failed' && 'Failed - Needs Attention'}
                  </p>
                </div>
              </div>
              
              {phase.status === 'pending' && (
                <button
                  onClick={(e) => {
                    e.stopPropagation()
                    runPhase(phase.id)
                  }}
                  className="px-3 py-1 bg-purple-600 hover:bg-purple-700 text-white text-sm rounded-lg transition-colors"
                >
                  Run
                </button>
              )}
            </div>
            
            {/* Expanded Details */}
            {selectedPhase === phase.id && phase.logs.length > 0 && (
              <div className="mt-4 pt-4 border-t border-slate-700">
                <div className="bg-black/30 rounded-lg p-3 max-h-40 overflow-y-auto">
                  <div className="text-xs font-mono text-gray-300 space-y-1">
                    {phase.logs.map((log, index) => (
                      <div key={index}>{log}</div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
      
      {/* Phase Pipeline Status */}
      <div className="mt-6 p-3 bg-slate-900/50 rounded-lg">
        <div className="flex items-center justify-between text-xs">
          <span className="text-gray-400">Pipeline Progress:</span>
          <div className="flex-1 mx-3 h-2 bg-slate-700 rounded-full overflow-hidden">
            <div 
              className="h-full bg-gradient-to-r from-purple-600 to-pink-600 transition-all duration-500"
              style={{ width: `${(phases.filter(p => p.status === 'completed').length / phases.length) * 100}%` }}
            />
          </div>
          <span className="text-purple-400 font-semibold">
            {phases.filter(p => p.status === 'completed').length}/{phases.length}
          </span>
        </div>
      </div>
    </div>
  )
}