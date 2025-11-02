'use client'

import { useState, useEffect } from 'react'
import { TrendingUp, Clock, Cpu, GitBranch, CheckCircle, AlertCircle, Activity } from 'lucide-react'

interface Metric {
  label: string
  value: string | number
  change?: number
  unit?: string
  status?: 'success' | 'warning' | 'error' | 'neutral'
}

interface MetricsPanelProps {
  projectId: string | null
}

export function MetricsPanel({ projectId }: MetricsPanelProps) {
  const [metrics, setMetrics] = useState<{
    productivity: Metric
    codeVelocity: Metric
    testCoverage: Metric
    deploymentFreq: Metric
    systemHealth: Metric
    activeAgents: Metric
  }>({
    productivity: { label: 'Productivity', value: 0, unit: 'x', status: 'neutral' },
    codeVelocity: { label: 'Code Velocity', value: 0, unit: 'lines/hr', status: 'neutral' },
    testCoverage: { label: 'Test Coverage', value: 0, unit: '%', status: 'neutral' },
    deploymentFreq: { label: 'Deploy Frequency', value: 0, unit: '/day', status: 'neutral' },
    systemHealth: { label: 'System Health', value: 0, unit: '%', status: 'neutral' },
    activeAgents: { label: 'Active Agents', value: 0, unit: 'agents', status: 'neutral' }
  })

  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    fetchMetrics()
    const interval = setInterval(fetchMetrics, 10000) // Update every 10 seconds
    return () => clearInterval(interval)
  }, [projectId])

  const fetchMetrics = async () => {
    try {
      const response = await fetch(`/api/projects/${projectId}/metrics`)
      const data = await response.json()
      
      // Process and update metrics
      setMetrics({
        productivity: {
          label: 'Productivity',
          value: data.productivity || '10.5',
          unit: 'x',
          change: 2.5,
          status: 'success'
        },
        codeVelocity: {
          label: 'Code Velocity',
          value: data.codeVelocity || 450,
          unit: 'lines/hr',
          change: 15,
          status: 'success'
        },
        testCoverage: {
          label: 'Test Coverage',
          value: data.testCoverage || 88,
          unit: '%',
          change: 5,
          status: data.testCoverage >= 80 ? 'success' : 'warning'
        },
        deploymentFreq: {
          label: 'Deploy Frequency',
          value: data.deployFreq || 3,
          unit: '/day',
          change: 1,
          status: 'success'
        },
        systemHealth: {
          label: 'System Health',
          value: data.health || 95,
          unit: '%',
          change: -2,
          status: data.health >= 90 ? 'success' : data.health >= 70 ? 'warning' : 'error'
        },
        activeAgents: {
          label: 'Active Agents',
          value: data.activeAgents || 5,
          unit: 'agents',
          status: data.activeAgents > 0 ? 'success' : 'error'
        }
      })
    } catch (error) {
      console.error('Failed to fetch metrics:', error)
    } finally {
      setIsLoading(false)
    }
  }

  const getStatusIcon = (status?: string) => {
    switch (status) {
      case 'success':
        return <CheckCircle className="w-4 h-4 text-green-400" />
      case 'warning':
        return <AlertCircle className="w-4 h-4 text-yellow-400" />
      case 'error':
        return <AlertCircle className="w-4 h-4 text-red-400" />
      default:
        return <Activity className="w-4 h-4 text-gray-400" />
    }
  }

  const getStatusColor = (status?: string) => {
    switch (status) {
      case 'success':
        return 'text-green-400'
      case 'warning':
        return 'text-yellow-400'
      case 'error':
        return 'text-red-400'
      default:
        return 'text-gray-400'
    }
  }

  const getChangeIndicator = (change?: number) => {
    if (!change) return null
    const isPositive = change > 0
    return (
      <span className={`text-xs ${isPositive ? 'text-green-400' : 'text-red-400'}`}>
        {isPositive ? '↑' : '↓'} {Math.abs(change)}%
      </span>
    )
  }

  const metricCards = [
    { key: 'productivity', icon: TrendingUp, color: 'from-purple-600 to-pink-600' },
    { key: 'codeVelocity', icon: Cpu, color: 'from-blue-600 to-cyan-600' },
    { key: 'testCoverage', icon: CheckCircle, color: 'from-green-600 to-emerald-600' },
    { key: 'deploymentFreq', icon: GitBranch, color: 'from-orange-600 to-red-600' },
    { key: 'systemHealth', icon: Activity, color: 'from-indigo-600 to-purple-600' },
    { key: 'activeAgents', icon: Clock, color: 'from-teal-600 to-blue-600' }
  ]

  if (isLoading) {
    return (
      <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-6">
        <div className="animate-pulse">
          <div className="h-8 bg-slate-700 rounded w-1/4 mb-4"></div>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            {[1, 2, 3, 4, 5, 6].map(i => (
              <div key={i} className="h-24 bg-slate-700 rounded-lg"></div>
            ))}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-6">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-xl font-bold text-white">Performance Metrics</h3>
        <div className="flex items-center gap-2 text-sm text-gray-400">
          <Activity className="w-4 h-4" />
          <span>Live</span>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
        {metricCards.map(({ key, icon: Icon, color }) => {
          const metric = metrics[key as keyof typeof metrics]
          return (
            <div
              key={key}
              className="relative bg-slate-900/50 rounded-lg p-4 border border-slate-700 hover:border-purple-600 transition-all duration-200"
            >
              {/* Background Gradient */}
              <div className={`absolute inset-0 bg-gradient-to-br ${color} opacity-10 rounded-lg`} />
              
              {/* Content */}
              <div className="relative">
                <div className="flex items-start justify-between mb-2">
                  <Icon className="w-5 h-5 text-gray-400" />
                  {getStatusIcon(metric.status)}
                </div>
                
                <div className="space-y-1">
                  <p className="text-xs text-gray-400">{metric.label}</p>
                  <div className="flex items-baseline gap-1">
                    <span className={`text-2xl font-bold ${getStatusColor(metric.status)}`}>
                      {metric.value}
                    </span>
                    <span className="text-xs text-gray-500">{metric.unit}</span>
                  </div>
                  {metric.change !== undefined && (
                    <div className="flex items-center gap-1">
                      {getChangeIndicator(metric.change)}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* Performance Summary */}
      <div className="mt-6 p-4 bg-slate-900/50 rounded-lg border border-slate-700">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-purple-400" />
            <span className="text-sm font-semibold text-white">Overall Performance</span>
          </div>
          <div className="flex items-center gap-4">
            <div className="text-right">
              <p className="text-xs text-gray-400">Efficiency Score</p>
              <p className="text-lg font-bold text-purple-400">92%</p>
            </div>
            <div className="text-right">
              <p className="text-xs text-gray-400">Time Saved</p>
              <p className="text-lg font-bold text-green-400">18.5h</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}