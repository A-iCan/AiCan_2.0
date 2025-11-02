'use client'

import { useState, useEffect } from 'react'
import { Bot, Sparkles, Code, Globe, Settings, ExternalLink, ChevronRight, Play, Pause } from 'lucide-react'

interface AIStudioIntegrationProps {
  projectId?: string | null
  isSprintRunning?: boolean
}

interface StudioConfig {
  enabled: boolean
  model: string
  temperature: number
  features: string[]
  studioUrl?: string
}

interface OptimizationResponse {
  ok: boolean
  workflow_optimization: any
  aistudio_integration: {
    enabled: boolean
    model: string
    enhanced_features: string[]
    studio_url?: string
  }
  confidence_score: number
}

export function AIStudioIntegration({ projectId, isSprintRunning }: AIStudioIntegrationProps) {
  const [studioConfig, setStudioConfig] = useState<StudioConfig>({
    enabled: false,
    model: 'gemini-1.5-flash',
    temperature: 0.7,
    features: []
  })
  const [isOptimizing, setIsOptimizing] = useState(false)
  const [lastOptimization, setLastOptimization] = useState<OptimizationResponse | null>(null)
  const [showConfig, setShowConfig] = useState(false)

  useEffect(() => {
    // Auto-enable AIStudio when sprint is running with a project
    if (isSprintRunning && projectId) {
      setStudioConfig(prev => ({ ...prev, enabled: true }))
    }
  }, [isSprintRunning, projectId])

  const runWorkflowOptimization = async () => {
    if (!projectId) return
    
    setIsOptimizing(true)
    try {
      const response = await fetch('/api/ai/gemini-orchestrator', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          workflow_type: 'aican_fly_sprint',
          current_phase: isSprintRunning ? 'active_development' : 'planning',
          project_context: `Project: ${projectId}`,
          optimization_goal: 'deployment_speed',
          urgency_level: 'high',
          studio_mode: studioConfig.enabled,
          deployment_target: 'vercel'
        })
      })
      
      const result = await response.json()
      setLastOptimization(result)
    } catch (error) {
      console.error('Optimization error:', error)
    } finally {
      setIsOptimizing(false)
    }
  }

  const openAIStudio = () => {
    if (lastOptimization?.aistudio_integration?.studio_url) {
      window.open(lastOptimization.aistudio_integration.studio_url, '_blank')
    } else {
      window.open('https://aistudio.google.com/prompts/new', '_blank')
    }
  }

  const toggleStudioMode = () => {
    setStudioConfig(prev => ({ ...prev, enabled: !prev.enabled }))
  }

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-blue-400" />
          <h3 className="text-lg font-semibold text-white">AIStudio by Google</h3>
        </div>
        <button
          onClick={() => setShowConfig(!showConfig)}
          className="p-2 rounded-lg bg-slate-700/50 hover:bg-slate-600/50 transition-colors"
        >
          <Settings className="w-4 h-4 text-gray-400" />
        </button>
      </div>

      {/* Configuration Panel */}
      {showConfig && (
        <div className="bg-slate-700/30 rounded-lg p-4 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-sm text-gray-300">Enhanced Mode</span>
            <button
              onClick={toggleStudioMode}
              className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                studioConfig.enabled ? 'bg-blue-600' : 'bg-gray-600'
              }`}
            >
              <span
                className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                  studioConfig.enabled ? 'translate-x-6' : 'translate-x-1'
                }`}
              />
            </button>
          </div>
          <div className="text-xs text-gray-400">
            Model: {studioConfig.model} | Temperature: {studioConfig.temperature}
          </div>
        </div>
      )}

      {/* Status Display */}
      <div className="bg-slate-700/50 rounded-lg p-4 space-y-3">
        <div className="flex items-center gap-2">
          <Bot className="w-4 h-4 text-blue-400" />
          <span className="text-sm font-medium text-white">
            Status: {studioConfig.enabled ? 'Enhanced Mode Active' : 'Standard Mode'}
          </span>
        </div>
        
        {studioConfig.enabled && (
          <div className="text-xs text-gray-300">
            Enhanced features: Advanced prompting, Multi-turn conversations, 
            Code generation review, Integrated deployment
          </div>
        )}

        <div className="flex items-center gap-2 text-xs">
          <div className={`w-2 h-2 rounded-full ${
            studioConfig.enabled ? 'bg-blue-400' : 'bg-gray-500'
          }`} />
          <span className="text-gray-400">
            Integration: {studioConfig.enabled ? 'Active' : 'Standard'}
          </span>
        </div>
      </div>

      {/* Action Buttons */}
      <div className="space-y-2">
        <button
          onClick={runWorkflowOptimization}
          disabled={!projectId || isOptimizing}
          className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-lg font-medium hover:from-blue-700 hover:to-purple-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isOptimizing ? (
            <>
              <div className="w-4 h-4 border-2 border-white/20 border-t-white rounded-full animate-spin" />
              Optimizing...
            </>
          ) : (
            <>
              <Play className="w-4 h-4" />
              Optimize Workflow
            </>
          )}
        </button>

        <button
          onClick={openAIStudio}
          className="w-full flex items-center justify-center gap-2 px-4 py-2 border border-blue-500/30 text-blue-400 rounded-lg hover:bg-blue-500/10 transition-colors"
        >
          <ExternalLink className="w-4 h-4" />
          Open AIStudio
        </button>
      </div>

      {/* Optimization Results */}
      {lastOptimization && (
        <div className="bg-green-500/10 border border-green-500/20 rounded-lg p-4 space-y-2">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-green-400" />
            <span className="text-sm font-medium text-green-400">Optimization Complete</span>
          </div>
          <div className="text-xs text-gray-300">
            Confidence: {Math.round((lastOptimization.confidence_score || 0.85) * 100)}% | 
            Enhanced: {lastOptimization.aistudio_integration.enabled ? 'Yes' : 'No'}
          </div>
          {lastOptimization.workflow_optimization?.next_actions && (
            <div className="mt-2">
              <div className="text-xs font-medium text-white mb-1">Next Actions:</div>
              <ul className="text-xs text-gray-300 space-y-1">
                {lastOptimization.workflow_optimization.next_actions.slice(0, 3).map((action: string, idx: number) => (
                  <li key={idx} className="flex items-start gap-1">
                    <ChevronRight className="w-3 h-3 text-gray-500 mt-0.5 flex-shrink-0" />
                    <span>{action}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Features List when enabled */}
      {studioConfig.enabled && (
        <div className="bg-slate-700/30 rounded-lg p-3">
          <div className="text-xs font-medium text-white mb-2">Enhanced Features:</div>
          <div className="grid grid-cols-2 gap-2">
            {[
              { icon: Code, label: 'Code Review' },
              { icon: Globe, label: 'Deployment' },
              { icon: Bot, label: 'Multi-turn' },
              { icon: Sparkles, label: 'Advanced AI' }
            ].map((feature, idx) => (
              <div key={idx} className="flex items-center gap-2 text-xs text-gray-300">
                <feature.icon className="w-3 h-3 text-blue-400" />
                <span>{feature.label}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}