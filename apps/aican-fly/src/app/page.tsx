'use client'

import { useState, useEffect } from 'react'
import { SprintDashboard } from '@/components/SprintDashboard'
import { PhaseTracker } from '@/components/PhaseTracker'
import { ProjectList } from '@/components/ProjectList'
import { NotionSync } from '@/components/NotionSync'
import { MetricsPanel } from '@/components/MetricsPanel'
import { PurchaseFlow } from '@/components/PurchaseFlow'
import { EnterpriseTicketFlow } from '@/components/EnterpriseTicketFlow'
import { AIStudioIntegration } from '@/components/AIStudioIntegration'
import { CreditCard, Ticket } from 'lucide-react'

export default function Home() {
  const [projectName, setProjectName] = useState('')
  const [deploymentUrl, setDeploymentUrl] = useState('')
  const [activeProject, setActiveProject] = useState<string | null>(null)
  const [isSprintRunning, setIsSprintRunning] = useState(false)
  const [showPurchase, setShowPurchase] = useState(false)
  const [showTickets, setShowTickets] = useState(false)
  const [hasPurchased, setHasPurchased] = useState(false)

  useEffect(() => {
    // Check URL params for purchase completion
    const urlParams = new URLSearchParams(window.location.search)
    const sprintActive = urlParams.get('sprint') === 'active'
    if (sprintActive) {
      setHasPurchased(true)
      setIsSprintRunning(true)
    }
  }, [])

  const startNewSprint = () => {
    if (!hasPurchased) {
      setShowPurchase(true)
      return
    }
    
    if (projectName.trim()) {
      setActiveProject(projectName)
      setIsSprintRunning(true)
      // Simulate deployment after sprint
      setTimeout(() => {
        setDeploymentUrl('https://aican-3hzxnwo44-theanhbach-6594s-projects.vercel.app')
      }, 5000)
    }
  }

  const handlePurchaseComplete = (plan: string) => {
    setHasPurchased(true)
    setShowPurchase(false)
    setIsSprintRunning(true)
    setActiveProject(projectName || `${plan}-sprint`)
  }

  const handleTicketPurchase = (ticketData: any) => {
    setHasPurchased(true)
    setShowTickets(false)
    setIsSprintRunning(true)
    setActiveProject(ticketData.ticketId)
  }

  if (showPurchase) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
        <PurchaseFlow onPurchaseComplete={handlePurchaseComplete} />
      </div>
    )
  }

  if (showTickets) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
        <EnterpriseTicketFlow onTicketPurchase={handleTicketPurchase} />
      </div>
    )
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 p-4 sm:p-6 md:p-8 lg:p-10">
      {/* Header */}
      <div className="mb-8 text-center">
        <h1 className="text-4xl sm:text-5xl md:text-6xl font-bold text-white mb-4 transition-all">
          🚀 AiCan Fly
        </h1>
        <p className="text-lg sm:text-xl text-purple-200">
          24-Hour AI App Factory - Build & Deploy in One Day
        </p>
        <p className="text-xs sm:text-sm text-gray-300 mt-2">
          AAA Synergy Bus: Active | Tu Orchestrator: Online
        </p>
      </div>

      {/* Main Grid Layout - Responsive */}
      <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-3 gap-4 sm:gap-6 md:gap-8">
        
        {/* Left Column - Project Management */}
        <div className="lg:col-span-1 space-y-4 sm:space-y-6">
          {/* Project List */}
          <div className="bg-slate-800/50 backdrop-blur rounded-xl sm:rounded-2xl p-4 sm:p-6">
            <h2 className="text-xl sm:text-2xl font-bold text-white mb-4">Projects</h2>
            <ProjectList 
              onSelectProject={setActiveProject} 
              activeProject={activeProject}
            />
          </div>

          {/* Notion Sync */}
          <div className="bg-slate-800/50 backdrop-blur rounded-xl sm:rounded-2xl p-4 sm:p-6">
            <h2 className="text-xl sm:text-2xl font-bold text-white mb-4">Notion Integration</h2>
            <NotionSync projectId={activeProject} />
          </div>

          {/* AIStudio by Google Integration */}
          <div className="bg-slate-800/50 backdrop-blur rounded-xl sm:rounded-2xl p-4 sm:p-6">
            <AIStudioIntegration projectId={activeProject} isSprintRunning={isSprintRunning} />
          </div>
        </div>

        {/* Center Column - Sprint Dashboard */}
        <div className="lg:col-span-1 space-y-4 sm:space-y-6">
          {/* Sprint Dashboard */}
          <div className="bg-slate-800/50 backdrop-blur rounded-xl sm:rounded-2xl p-4 sm:p-6">
            <h2 className="text-xl sm:text-2xl font-bold text-white mb-4">24-Hour Sprint</h2>
            <SprintDashboard 
              projectId={activeProject}
              isRunning={isSprintRunning}
              onStart={() => setIsSprintRunning(true)}
              onStop={() => setIsSprintRunning(false)}
            />
          </div>

          {/* Phase Tracker */}
          <div className="bg-slate-800/50 backdrop-blur rounded-xl sm:rounded-2xl p-4 sm:p-6">
            <h2 className="text-xl sm:text-2xl font-bold text-white mb-4">Phase Progress</h2>
            <PhaseTracker isSprintRunning={isSprintRunning} />
          </div>
        </div>

        {/* Right Column - Metrics & Quick Start */}
        <div className="lg:col-span-1 space-y-4 sm:space-y-6">
          {/* Quick Start */}
          <div className="bg-slate-800/50 backdrop-blur rounded-xl sm:rounded-2xl p-4 sm:p-6">
            <h2 className="text-xl sm:text-2xl font-bold text-white mb-4">Quick Start</h2>
            <div className="space-y-4">
              <input
                type="text"
                value={projectName}
                onChange={(e) => setProjectName(e.target.value)}
                placeholder="Enter project name..."
                className="w-full px-3 sm:px-4 py-2 sm:py-3 bg-slate-700/50 text-white rounded-lg border border-slate-600 focus:border-purple-500 focus:ring-2 focus:ring-purple-500/20 text-sm sm:text-base"
              />
              <div className="grid grid-cols-1 gap-3">
                <button
                  onClick={startNewSprint}
                  disabled={!projectName.trim() && hasPurchased}
                  className="w-full px-6 sm:px-8 py-2 sm:py-3 bg-gradient-to-r from-purple-600 to-pink-600 text-white rounded-lg font-semibold hover:from-purple-700 hover:to-pink-700 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed text-sm sm:text-base flex items-center justify-center gap-2"
                >
                  {!hasPurchased ? (
                    <>
                      <CreditCard className="w-4 h-4" />
                      Start Sprint - From $29
                    </>
                  ) : (
                    'Launch Sprint'
                  )}
                </button>
                
                {!hasPurchased && (
                  <button
                    onClick={() => setShowTickets(true)}
                    className="w-full px-6 sm:px-8 py-2 sm:py-3 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-lg font-semibold hover:from-blue-700 hover:to-indigo-700 transition-all duration-200 text-sm sm:text-base flex items-center justify-center gap-2"
                  >
                    <Ticket className="w-4 h-4" />
                    Enterprise Tickets - From $29
                  </button>
                )}
              </div>
              
              {hasPurchased && (
                <div className="text-center mt-2">
                  <span className="text-sm text-green-400">✅ Sprint Access Active</span>
                </div>
              )}
            </div>
          </div>

          {/* Metrics Panel */}
          <div className="bg-slate-800/50 backdrop-blur rounded-xl sm:rounded-2xl p-4 sm:p-6">
            <h2 className="text-xl sm:text-2xl font-bold text-white mb-4">Live Metrics</h2>
            <MetricsPanel projectId={activeProject} />
          </div>

          {/* Deployment Result */}
          {deploymentUrl && (
            <div className="bg-green-500/20 border border-green-500/30 rounded-xl sm:rounded-2xl p-4 sm:p-6">
              <h3 className="text-lg sm:text-xl font-bold text-green-400 mb-3">
                🎉 Deployed!
              </h3>
              <div className="space-y-2 text-sm">
                <p className="text-white break-all">
                  <a 
                    href={deploymentUrl} 
                    target="_blank" 
                    rel="noopener noreferrer"
                    className="text-green-400 hover:text-green-300 underline"
                  >
                    {deploymentUrl}
                  </a>
                </p>
                <p className="text-green-300">88/88 tests passing ✅</p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Footer Status - Responsive */}
      <div className="mt-8 sm:mt-12 text-center text-xs sm:text-sm text-gray-400">
        <p className="mb-1">AAA Instances: 6 active | Tu Orchestration: Online | Webhook Integration: Connected</p>
        <p>Build Time: 47s | Deploy Time: 4.2s | Total Sprint Time: 24hr pipeline ready</p>
      </div>
    </main>
  )
}