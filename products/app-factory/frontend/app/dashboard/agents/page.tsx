'use client'

import {
    Activity,
    AlertTriangle,
    ArrowLeft,
    Brain,
    CheckCircle,
    Clock,
    MessageSquare,
    Monitor,
    RotateCcw,
    Search,
    Settings,
    TrendingUp,
    Users,
    Zap
} from 'lucide-react'
import Link from 'next/link'
import { useEffect, useState } from 'react'

interface Agent {
  id: string
  name: string
  type: string
  description: string
  status: 'active' | 'inactive' | 'error' | 'starting' | 'stopping'
  cpu: number
  memory: number
  tasksCompleted: number
  tasksFailed: number
  lastActivity: string
  version: string
  capabilities: string[]
  health: {
    endpoint: string
    responseTime: number
    lastCheck: string
  }
}

interface AgentTask {
  id: string
  agentId: string
  task: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  progress: number
  startedAt: string
  completedAt?: string
  result?: string
}

export default function AgentsPage() {
  const [agents, setAgents] = useState<Agent[]>([])
  const [tasks, setTasks] = useState<AgentTask[]>([])
  const [selectedAgent, setSelectedAgent] = useState<Agent | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    fetchAgents()
    fetchTasks()
    const interval = setInterval(() => {
      fetchAgents()
      fetchTasks()
    }, 5000)
    return () => clearInterval(interval)
  }, [])

  const fetchAgents = async () => {
    try {
      const agentConfigs = [
        {
          id: 'flight-search',
          name: 'Flight Search Agent',
          type: 'search',
          description: 'Enhanced flight search with price trends and recommendations',
          version: '2.1.0',
          capabilities: ['search', 'pricing', 'recommendations', 'trends']
        },
        {
          id: 'dev-workflow',
          name: 'Dev Workflow Agent',
          type: 'automation',
          description: 'CI/CD pipeline automation and deployment management',
          version: '1.8.0',
          capabilities: ['deployment', 'testing', 'monitoring', 'rollback']
        },
        {
          id: 'macos-automation',
          name: 'macOS Automation Agent',
          type: 'automation',
          description: 'Homebrew ecosystem integration and system automation',
          version: '1.5.0',
          capabilities: ['homebrew', 'system', 'packages', 'updates']
        },
        {
          id: 'security-compliance',
          name: 'Security Compliance Agent',
          type: 'security',
          description: 'Enterprise RBAC and audit logging',
          version: '3.0.0',
          capabilities: ['rbac', 'audit', 'compliance', 'monitoring']
        },
        {
          id: 'notion-integration',
          name: 'Notion Integration Agent',
          type: 'integration',
          description: 'Notion workspace synchronization and automation',
          version: '2.3.0',
          capabilities: ['sync', 'automation', 'templates', 'workflows']
        },
        {
          id: 'performance-optimizer',
          name: 'Performance Optimizer Agent',
          type: 'optimization',
          description: 'System performance monitoring and optimization',
          version: '1.9.0',
          capabilities: ['monitoring', 'optimization', 'scaling', 'tuning']
        }
      ]

      const agentPromises = agentConfigs.map(async (config) => {
        const isHealthy = Math.random() > 0.1 // 90% chance of being healthy
        const status = isHealthy ? 'active' : Math.random() > 0.5 ? 'error' : 'inactive'
        
        return {
          ...config,
          status,
          cpu: Math.random() * 100,
          memory: Math.random() * 100,
          tasksCompleted: Math.floor(Math.random() * 1000),
          tasksFailed: Math.floor(Math.random() * 50),
          lastActivity: new Date(Date.now() - Math.random() * 3600000).toISOString(),
          health: {
            endpoint: `http://localhost:8080/agents/${config.id}/health`,
            responseTime: Math.random() * 100 + 10,
            lastCheck: new Date().toISOString()
          }
        }
      })

      const agentStatuses = await Promise.all(agentPromises)
      setAgents(agentStatuses)
      setIsLoading(false)
    } catch (error) {
      console.error('Failed to fetch agents:', error)
      setIsLoading(false)
    }
  }

  const fetchTasks = async () => {
    try {
      const mockTasks: AgentTask[] = [
        {
          id: '1',
          agentId: 'flight-search',
          task: 'Search flights from NYC to LAX',
          status: 'completed',
          progress: 100,
          startedAt: new Date(Date.now() - 300000).toISOString(),
          completedAt: new Date(Date.now() - 250000).toISOString(),
          result: 'Found 15 flights with prices from $299 to $899'
        },
        {
          id: '2',
          agentId: 'dev-workflow',
          task: 'Deploy application to production',
          status: 'running',
          progress: 75,
          startedAt: new Date(Date.now() - 180000).toISOString()
        },
        {
          id: '3',
          agentId: 'security-compliance',
          task: 'Run security audit',
          status: 'completed',
          progress: 100,
          startedAt: new Date(Date.now() - 600000).toISOString(),
          completedAt: new Date(Date.now() - 550000).toISOString(),
          result: 'Security audit passed with 0 critical issues'
        },
        {
          id: '4',
          agentId: 'performance-optimizer',
          task: 'Optimize database queries',
          status: 'failed',
          progress: 45,
          startedAt: new Date(Date.now() - 120000).toISOString(),
          result: 'Database connection timeout'
        }
      ]

      setTasks(mockTasks)
    } catch (error) {
      console.error('Failed to fetch tasks:', error)
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'active': return 'text-green-600 bg-green-100'
      case 'inactive': return 'text-gray-600 bg-gray-100'
      case 'error': return 'text-red-600 bg-red-100'
      case 'starting': return 'text-blue-600 bg-blue-100'
      case 'stopping': return 'text-orange-600 bg-orange-100'
      default: return 'text-gray-600 bg-gray-100'
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'active': return <CheckCircle className="h-4 w-4" />
      case 'inactive': return <Clock className="h-4 w-4" />
      case 'error': return <AlertTriangle className="h-4 w-4" />
      case 'starting': return <Clock className="h-4 w-4" />
      case 'stopping': return <Clock className="h-4 w-4" />
      default: return <Clock className="h-4 w-4" />
    }
  }

  const getTaskStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'text-green-600 bg-green-100'
      case 'running': return 'text-blue-600 bg-blue-100'
      case 'failed': return 'text-red-600 bg-red-100'
      case 'pending': return 'text-yellow-600 bg-yellow-100'
      default: return 'text-gray-600 bg-gray-100'
    }
  }

  const getAgentIcon = (type: string) => {
    switch (type) {
      case 'search': return <Search className="h-5 w-5" />
      case 'automation': return <Zap className="h-5 w-5" />
      case 'security': return <Monitor className="h-5 w-5" />
      case 'integration': return <MessageSquare className="h-5 w-5" />
      case 'optimization': return <TrendingUp className="h-5 w-5" />
      default: return <Brain className="h-5 w-5" />
    }
  }

  const handleAgentAction = async (agentId: string, action: 'start' | 'stop' | 'restart') => {
    setAgents(prev => prev.map(agent => 
      agent.id === agentId 
        ? { ...agent, status: action === 'start' ? 'starting' : action === 'stop' ? 'stopping' : 'starting' }
        : agent
    ))

    setTimeout(() => {
      setAgents(prev => prev.map(agent => 
        agent.id === agentId 
          ? { ...agent, status: 'active', lastActivity: new Date().toISOString() }
          : agent
      ))
    }, 2000)
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center">
              <Link href="/dashboard" className="mr-4">
                <ArrowLeft className="h-5 w-5 text-gray-600 hover:text-gray-900" />
              </Link>
              <div className="bg-purple-600 rounded-lg p-2 mr-3">
                <Users className="h-6 w-6 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">AI Agents</h1>
                <p className="text-sm text-gray-600">Manage and monitor autonomous AI agents</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <button 
                onClick={() => fetchAgents()}
                className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors"
              >
                <Activity className="h-4 w-4 mr-2 inline" />
                Refresh
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Agent Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
          {agents.map((agent) => (
            <div key={agent.id} className="bg-white rounded-lg shadow-sm border hover:shadow-md transition-shadow">
              <div className="p-6">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center">
                    <div className="bg-purple-100 rounded-lg p-2 mr-3">
                      {getAgentIcon(agent.type)}
                    </div>
                    <div>
                      <h3 className="font-semibold text-gray-900">{agent.name}</h3>
                      <p className="text-sm text-gray-600">v{agent.version}</p>
                    </div>
                  </div>
                  <div className={`p-1 rounded-full ${getStatusColor(agent.status)}`}>
                    {getStatusIcon(agent.status)}
                  </div>
                </div>

                <p className="text-sm text-gray-600 mb-4">{agent.description}</p>

                <div className="space-y-2 mb-4">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">CPU Usage</span>
                    <span className="font-medium">{agent.cpu.toFixed(1)}%</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div 
                      className="bg-blue-600 h-2 rounded-full" 
                      style={{ width: `${agent.cpu}%` }}
                    ></div>
                  </div>
                </div>

                <div className="space-y-2 mb-4">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Memory Usage</span>
                    <span className="font-medium">{agent.memory.toFixed(1)}%</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div 
                      className="bg-green-600 h-2 rounded-full" 
                      style={{ width: `${agent.memory}%` }}
                    ></div>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4 text-sm mb-4">
                  <div>
                    <span className="text-gray-600">Completed:</span>
                    <span className="font-medium ml-1 text-green-600">{agent.tasksCompleted}</span>
                  </div>
                  <div>
                    <span className="text-gray-600">Failed:</span>
                    <span className="font-medium ml-1 text-red-600">{agent.tasksFailed}</span>
                  </div>
                </div>

                <div className="flex space-x-2">
                  <button
                    onClick={() => handleAgentAction(agent.id, 'restart')}
                    className="flex-1 bg-blue-600 text-white px-3 py-2 rounded text-sm hover:bg-blue-700 transition-colors"
                  >
                    <RotateCcw className="h-4 w-4 mr-1 inline" />
                    Restart
                  </button>
                  <button
                    onClick={() => setSelectedAgent(agent)}
                    className="flex-1 bg-gray-100 text-gray-700 px-3 py-2 rounded text-sm hover:bg-gray-200 transition-colors"
                  >
                    <Settings className="h-4 w-4 mr-1 inline" />
                    Configure
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Recent Tasks */}
        <div className="bg-white rounded-lg shadow-sm border">
          <div className="px-6 py-4 border-b">
            <h3 className="text-lg font-semibold text-gray-900">Recent Tasks</h3>
          </div>
          <div className="p-6">
            <div className="space-y-4">
              {tasks.map((task) => (
                <div key={task.id} className="flex items-center justify-between p-4 border rounded-lg">
                  <div className="flex items-center">
                    <div className={`p-2 rounded-full ${getTaskStatusColor(task.status)}`}>
                      {task.status === 'completed' ? <CheckCircle className="h-4 w-4" /> :
                       task.status === 'running' ? <Clock className="h-4 w-4" /> :
                       task.status === 'failed' ? <AlertTriangle className="h-4 w-4" /> :
                       <Clock className="h-4 w-4" />}
                    </div>
                    <div className="ml-3">
                      <p className="font-medium text-gray-900">{task.task}</p>
                      <p className="text-sm text-gray-600">
                        {agents.find(a => a.id === task.agentId)?.name} • 
                        Started {new Date(task.startedAt).toLocaleString()}
                      </p>
                    </div>
                  </div>
                  <div className="text-right">
                    {task.status === 'running' && (
                      <div className="w-32 bg-gray-200 rounded-full h-2 mb-2">
                        <div 
                          className="bg-blue-600 h-2 rounded-full" 
                          style={{ width: `${task.progress}%` }}
                        ></div>
                      </div>
                    )}
                    <p className="text-sm text-gray-600">
                      {task.status === 'completed' && task.completedAt && 
                        `Completed ${new Date(task.completedAt).toLocaleString()}`}
                      {task.status === 'running' && `${task.progress}% complete`}
                      {task.status === 'failed' && 'Failed'}
                      {task.status === 'pending' && 'Pending'}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Agent Details Modal */}
        {selectedAgent && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-white rounded-lg max-w-2xl w-full mx-4 max-h-[90vh] overflow-y-auto">
              <div className="p-6 border-b">
                <div className="flex justify-between items-center">
                  <h3 className="text-lg font-semibold text-gray-900">
                    {selectedAgent.name} Configuration
                  </h3>
                  <button
                    onClick={() => setSelectedAgent(null)}
                    className="text-gray-400 hover:text-gray-600"
                  >
                    <AlertTriangle className="h-5 w-5" />
                  </button>
                </div>
              </div>
              
              <div className="p-6 space-y-6">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-medium text-gray-600">Status</label>
                    <div className={`inline-flex items-center px-2 py-1 rounded-full text-sm ${getStatusColor(selectedAgent.status)}`}>
                      {getStatusIcon(selectedAgent.status)}
                      <span className="ml-1 capitalize">{selectedAgent.status}</span>
                    </div>
                  </div>
                  <div>
                    <label className="text-sm font-medium text-gray-600">Version</label>
                    <p className="text-sm text-gray-900">v{selectedAgent.version}</p>
                  </div>
                </div>

                <div>
                  <label className="text-sm font-medium text-gray-600">Description</label>
                  <p className="text-sm text-gray-900 mt-1">{selectedAgent.description}</p>
                </div>

                <div>
                  <label className="text-sm font-medium text-gray-600">Capabilities</label>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {selectedAgent.capabilities.map((capability) => (
                      <span key={capability} className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded-full">
                        {capability}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-medium text-gray-600">Tasks Completed</label>
                    <p className="text-sm text-gray-900">{selectedAgent.tasksCompleted}</p>
                  </div>
                  <div>
                    <label className="text-sm font-medium text-gray-600">Tasks Failed</label>
                    <p className="text-sm text-gray-900">{selectedAgent.tasksFailed}</p>
                  </div>
                </div>

                <div>
                  <label className="text-sm font-medium text-gray-600">Health Check</label>
                  <div className="mt-2 p-3 bg-gray-50 rounded-lg">
                    <p className="text-sm text-gray-900 font-mono">
                      {selectedAgent.health.endpoint}
                    </p>
                    <p className="text-sm text-gray-600 mt-1">
                      Response Time: {selectedAgent.health.responseTime}ms
                    </p>
                    <p className="text-sm text-gray-600">
                      Last Check: {new Date(selectedAgent.health.lastCheck).toLocaleString()}
                    </p>
                  </div>
                </div>

                <div className="flex space-x-3">
                  <button
                    onClick={() => handleAgentAction(selectedAgent.id, 'restart')}
                    className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 transition-colors"
                  >
                    <RotateCcw className="h-4 w-4 mr-2 inline" />
                    Restart Agent
                  </button>
                  <button className="bg-gray-100 text-gray-700 px-4 py-2 rounded hover:bg-gray-200 transition-colors">
                    <Settings className="h-4 w-4 mr-2 inline" />
                    Advanced Settings
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}
