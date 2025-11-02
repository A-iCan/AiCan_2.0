'use client'

import { useState, useEffect } from 'react'
import { Clock, Play, Pause, CheckCircle, AlertCircle } from 'lucide-react'

interface SprintDashboardProps {
  projectId: string | null
  isRunning?: boolean
  onStart?: () => void
  onStop?: () => void
}

export function SprintDashboard({ projectId, isRunning: externalIsRunning, onStart, onStop }: SprintDashboardProps) {
  const [timeRemaining, setTimeRemaining] = useState(24 * 60 * 60) // 24 hours in seconds
  const [isRunning, setIsRunning] = useState(false)
  const [currentPhase, setCurrentPhase] = useState('capture')
  const [sprintData, setSprintData] = useState<any>(null)

  useEffect(() => {
    // Countdown timer
    let interval: NodeJS.Timeout
    if (isRunning && timeRemaining > 0) {
      interval = setInterval(() => {
        setTimeRemaining(prev => Math.max(0, prev - 1))
      }, 1000)
    }
    return () => clearInterval(interval)
  }, [isRunning, timeRemaining])

  useEffect(() => {
    // Fetch sprint data
    if (projectId) {
      fetchSprintData()
    }
  }, [projectId])

  const fetchSprintData = async () => {
    try {
      const response = await fetch(`/api/sprints/${projectId}`)
      const data = await response.json()
      setSprintData(data)
      setCurrentPhase(data.currentPhase || 'capture')
      setTimeRemaining(data.timeRemaining || 24 * 60 * 60)
      setIsRunning(data.isActive || false)
    } catch (error) {
      console.error('Failed to fetch sprint data:', error)
    }
  }

  const formatTime = (seconds: number) => {
    const hours = Math.floor(seconds / 3600)
    const minutes = Math.floor((seconds % 3600) / 60)
    const secs = seconds % 60
    return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
  }

  const toggleSprint = async () => {
    try {
      const endpoint = isRunning ? 'pause' : 'start'
      await fetch(`/api/sprints/${projectId}/${endpoint}`, { method: 'POST' })
      setIsRunning(!isRunning)
      if (isRunning && onStop) {
        onStop()
      } else if (!isRunning && onStart) {
        onStart()
      }
    } catch (error) {
      console.error('Failed to toggle sprint:', error)
    }
  }

  const triggerTuOrchestration = async () => {
    try {
      const response = await fetch('/api/tu/orchestrate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          projectId,
          goal: sprintData?.name || 'Build AI App',
          phase: currentPhase
        })
      })
      const data = await response.json()
      console.log('Tu orchestration started:', data)
    } catch (error) {
      console.error('Failed to trigger Tu:', error)
    }
  }

  const phases = [
    { id: 'capture', name: 'Capture', icon: '🎯', duration: '2h' },
    { id: 'enrich', name: 'Enrich', icon: '🎨', duration: '4h' },
    { id: 'research', name: 'Research', icon: '🔍', duration: '4h' },
    { id: 'build', name: 'Build', icon: '🔨', duration: '10h' },
    { id: 'deploy', name: 'Deploy', icon: '🚀', duration: '4h' },
  ]

  const getPhaseStatus = (phaseId: string) => {
    const phaseIndex = phases.findIndex(p => p.id === phaseId)
    const currentIndex = phases.findIndex(p => p.id === currentPhase)
    
    if (phaseIndex < currentIndex) return 'completed'
    if (phaseIndex === currentIndex) return 'active'
    return 'pending'
  }

  return (
    <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-6">
      {/* Sprint Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold text-white">Sprint Dashboard</h2>
          <p className="text-gray-400">{sprintData?.name || 'Loading...'}</p>
        </div>
        
        {/* Timer */}
        <div className="text-center">
          <div className="flex items-center gap-2 text-3xl font-mono text-white">
            <Clock className="w-8 h-8 text-purple-400" />
            <span className={timeRemaining < 3600 ? 'text-red-400' : ''}>
              {formatTime(timeRemaining)}
            </span>
          </div>
          <p className="text-sm text-gray-400 mt-1">Time Remaining</p>
        </div>
      </div>

      {/* Phase Progress */}
      <div className="mb-6">
        <div className="flex items-center justify-between mb-2">
          {phases.map((phase, index) => (
            <div key={phase.id} className="flex-1 relative">
              <div className={`
                flex flex-col items-center p-3 rounded-lg transition-all duration-300
                ${getPhaseStatus(phase.id) === 'completed' ? 'bg-green-900/30' : ''}
                ${getPhaseStatus(phase.id) === 'active' ? 'bg-purple-900/50 ring-2 ring-purple-500' : ''}
                ${getPhaseStatus(phase.id) === 'pending' ? 'bg-slate-700/30' : ''}
              `}>
                <div className="text-2xl mb-1">{phase.icon}</div>
                <div className="text-xs font-semibold text-white">{phase.name}</div>
                <div className="text-xs text-gray-400">{phase.duration}</div>
                
                {getPhaseStatus(phase.id) === 'completed' && (
                  <CheckCircle className="absolute -top-2 -right-2 w-5 h-5 text-green-400" />
                )}
                {getPhaseStatus(phase.id) === 'active' && (
                  <div className="absolute -top-2 -right-2 w-5 h-5 bg-purple-500 rounded-full animate-pulse" />
                )}
              </div>
              
              {/* Connector Line */}
              {index < phases.length - 1 && (
                <div className={`
                  absolute top-1/2 -right-1/2 w-full h-0.5 -translate-y-1/2 z-0
                  ${getPhaseStatus(phases[index + 1].id) !== 'pending' ? 'bg-purple-500' : 'bg-slate-600'}
                `} />
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Control Buttons */}
      <div className="flex gap-3">
        <button
          onClick={toggleSprint}
          className={`
            flex-1 flex items-center justify-center gap-2 py-3 rounded-lg font-semibold transition-all
            ${isRunning 
              ? 'bg-red-600 hover:bg-red-700 text-white' 
              : 'bg-green-600 hover:bg-green-700 text-white'
            }
          `}
        >
          {isRunning ? (
            <>
              <Pause className="w-5 h-5" />
              Pause Sprint
            </>
          ) : (
            <>
              <Play className="w-5 h-5" />
              Start Sprint
            </>
          )}
        </button>

        <button
          onClick={triggerTuOrchestration}
          className="flex-1 flex items-center justify-center gap-2 py-3 bg-purple-600 hover:bg-purple-700 text-white rounded-lg font-semibold transition-all"
        >
          <AlertCircle className="w-5 h-5" />
          Trigger Tu Orchestration
        </button>
      </div>

      {/* Current Activity */}
      <div className="mt-6 p-4 bg-slate-900/50 rounded-lg">
        <div className="flex items-center justify-between text-sm">
          <span className="text-gray-400">Current Activity:</span>
          <span className="text-purple-400 font-mono">
            {currentPhase === 'capture' && 'Gathering requirements...'}
            {currentPhase === 'enrich' && 'Generating content assets...'}
            {currentPhase === 'research' && 'Validating technical approach...'}
            {currentPhase === 'build' && 'Implementing features...'}
            {currentPhase === 'deploy' && 'Deploying to production...'}
          </span>
        </div>
      </div>
    </div>
  )
}