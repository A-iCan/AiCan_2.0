'use client'

import {
    Activity,
    AlertTriangle,
    ArrowLeft,
    CheckCircle,
    Clock,
    ExternalLink,
    RotateCcw,
    Server,
    Settings,
    XCircle
} from 'lucide-react'
import Link from 'next/link'
import { useEffect, useState } from 'react'

interface Service {
  id: string
  name: string
  description: string
  status: 'online' | 'offline' | 'warning' | 'starting' | 'stopping'
  url: string
  port: number
  cpu: number
  memory: number
  uptime: string
  requests: number
  errors: number
  lastRestart: string
  version: string
  health: {
    endpoint: string
    responseTime: number
    lastCheck: string
  }
}

export default function ServicesPage() {
  const [services, setServices] = useState<Service[]>([])
  const [selectedService, setSelectedService] = useState<Service | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    fetchServices()
    const interval = setInterval(fetchServices, 5000)
    return () => clearInterval(interval)
  }, [])

  const fetchServices = async () => {
    try {
      const serviceConfigs = [
        {
          id: 'main-app',
          name: 'Main Application',
          description: 'Next.js frontend application with AI integration',
          url: 'http://localhost:3000',
          port: 3000,
          version: '1.0.0'
        },
        {
          id: 'ai-gateway',
          name: 'AI Gateway',
          description: 'Enterprise AI services and orchestration',
          url: 'http://localhost:3003',
          port: 3003,
          version: '2.1.0'
        },
        {
          id: 'search-service',
          name: 'Search Service',
          description: 'Flight search and booking API',
          url: 'http://localhost:3004',
          port: 3004,
          version: '1.5.0'
        },
        {
          id: 'booking-service',
          name: 'Booking Service',
          description: 'Payment processing and booking management',
          url: 'http://localhost:3005',
          port: 3005,
          version: '1.2.0'
        },
        {
          id: 's2-core',
          name: 'S2 Core',
          description: 'Core orchestration and service management',
          url: 'http://localhost:8080',
          port: 8080,
          version: '3.0.0'
        },
        {
          id: 's2-orchestrator',
          name: 'S2 Orchestrator',
          description: 'Service orchestration and workflow management',
          url: 'http://localhost:8081',
          port: 8081,
          version: '2.8.0'
        },
        {
          id: 'tu-health',
          name: 'Tu Health Monitor',
          description: 'Health monitoring and system diagnostics',
          url: 'http://localhost:8082',
          port: 8082,
          version: '1.3.0'
        },
        {
          id: 'enterprise-monitor',
          name: 'Enterprise Monitor',
          description: 'Enterprise monitoring and analytics dashboard',
          url: 'http://localhost:8889',
          port: 8889,
          version: '4.0.0'
        },
        {
          id: 'sre-dashboard',
          name: 'SRE Dashboard',
          description: 'Site Reliability Engineering dashboard',
          url: 'http://localhost:3001',
          port: 3001,
          version: '2.5.0'
        },
        {
          id: 'prometheus',
          name: 'Prometheus Metrics',
          description: 'Metrics collection and monitoring',
          url: 'http://localhost:9091',
          port: 9091,
          version: '2.40.0'
        }
      ]

      const servicePromises = serviceConfigs.map(async (config) => {
        try {
          const response = await fetch(`${config.url}/health`, { 
            method: 'GET',
            signal: AbortSignal.timeout(2000)
          })
          
          const isHealthy = response.ok
          const responseTime = Date.now() - performance.now()
          
          return {
            ...config,
            status: isHealthy ? 'online' : 'warning',
            cpu: Math.random() * 100,
            memory: Math.random() * 100,
            uptime: `${Math.floor(Math.random() * 24)}h ${Math.floor(Math.random() * 60)}m`,
            requests: Math.floor(Math.random() * 10000),
            errors: Math.floor(Math.random() * 100),
            lastRestart: new Date(Date.now() - Math.random() * 86400000).toISOString(),
            health: {
              endpoint: `${config.url}/health`,
              responseTime: responseTime,
              lastCheck: new Date().toISOString()
            }
          }
        } catch {
          return {
            ...config,
            status: 'offline',
            cpu: 0,
            memory: 0,
            uptime: '0h 0m',
            requests: 0,
            errors: 0,
            lastRestart: new Date().toISOString(),
            health: {
              endpoint: `${config.url}/health`,
              responseTime: 0,
              lastCheck: new Date().toISOString()
            }
          }
        }
      })

      const serviceStatuses = await Promise.all(servicePromises)
      setServices(serviceStatuses)
      setIsLoading(false)
    } catch (error) {
      console.error('Failed to fetch services:', error)
      setIsLoading(false)
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'online': return 'text-green-600 bg-green-100'
      case 'warning': return 'text-yellow-600 bg-yellow-100'
      case 'offline': return 'text-red-600 bg-red-100'
      case 'starting': return 'text-blue-600 bg-blue-100'
      case 'stopping': return 'text-orange-600 bg-orange-100'
      default: return 'text-gray-600 bg-gray-100'
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'online': return <CheckCircle className="h-4 w-4" />
      case 'warning': return <AlertTriangle className="h-4 w-4" />
      case 'offline': return <XCircle className="h-4 w-4" />
      case 'starting': return <Clock className="h-4 w-4" />
      case 'stopping': return <Clock className="h-4 w-4" />
      default: return <Clock className="h-4 w-4" />
    }
  }

  const handleServiceAction = async (serviceId: string, action: 'start' | 'stop' | 'restart') => {
    // Simulate service action
    setServices(prev => prev.map(service => 
      service.id === serviceId 
        ? { ...service, status: action === 'start' ? 'starting' : action === 'stop' ? 'stopping' : 'starting' }
        : service
    ))

    // Simulate action completion
    setTimeout(() => {
      setServices(prev => prev.map(service => 
        service.id === serviceId 
          ? { ...service, status: 'online', lastRestart: new Date().toISOString() }
          : service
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
              <div className="bg-blue-600 rounded-lg p-2 mr-3">
                <Server className="h-6 w-6 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">Service Management</h1>
                <p className="text-sm text-gray-600">Monitor and control all platform services</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <button 
                onClick={() => fetchServices()}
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
        {/* Service Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
          {services.map((service) => (
            <div key={service.id} className="bg-white rounded-lg shadow-sm border hover:shadow-md transition-shadow">
              <div className="p-6">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center">
                    <div className={`p-2 rounded-full ${getStatusColor(service.status)}`}>
                      {getStatusIcon(service.status)}
                    </div>
                    <div className="ml-3">
                      <h3 className="font-semibold text-gray-900">{service.name}</h3>
                      <p className="text-sm text-gray-600">v{service.version}</p>
                    </div>
                  </div>
                  <button
                    onClick={() => setSelectedService(service)}
                    className="text-gray-400 hover:text-gray-600"
                  >
                    <Settings className="h-4 w-4" />
                  </button>
                </div>

                <p className="text-sm text-gray-600 mb-4">{service.description}</p>

                <div className="space-y-2 mb-4">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">CPU Usage</span>
                    <span className="font-medium">{service.cpu.toFixed(1)}%</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div 
                      className="bg-blue-600 h-2 rounded-full" 
                      style={{ width: `${service.cpu}%` }}
                    ></div>
                  </div>
                </div>

                <div className="space-y-2 mb-4">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Memory Usage</span>
                    <span className="font-medium">{service.memory.toFixed(1)}%</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div 
                      className="bg-green-600 h-2 rounded-full" 
                      style={{ width: `${service.memory}%` }}
                    ></div>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4 text-sm mb-4">
                  <div>
                    <span className="text-gray-600">Requests:</span>
                    <span className="font-medium ml-1">{service.requests.toLocaleString()}</span>
                  </div>
                  <div>
                    <span className="text-gray-600">Errors:</span>
                    <span className="font-medium ml-1 text-red-600">{service.errors}</span>
                  </div>
                </div>

                <div className="flex space-x-2">
                  <button
                    onClick={() => handleServiceAction(service.id, 'restart')}
                    className="flex-1 bg-blue-600 text-white px-3 py-2 rounded text-sm hover:bg-blue-700 transition-colors"
                  >
                    <RotateCcw className="h-4 w-4 mr-1 inline" />
                    Restart
                  </button>
                  <a
                    href={service.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex-1 bg-gray-100 text-gray-700 px-3 py-2 rounded text-sm hover:bg-gray-200 transition-colors text-center"
                  >
                    <ExternalLink className="h-4 w-4 mr-1 inline" />
                    Open
                  </a>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Service Details Modal */}
        {selectedService && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-white rounded-lg max-w-2xl w-full mx-4 max-h-[90vh] overflow-y-auto">
              <div className="p-6 border-b">
                <div className="flex justify-between items-center">
                  <h3 className="text-lg font-semibold text-gray-900">
                    {selectedService.name} Details
                  </h3>
                  <button
                    onClick={() => setSelectedService(null)}
                    className="text-gray-400 hover:text-gray-600"
                  >
                    <XCircle className="h-5 w-5" />
                  </button>
                </div>
              </div>
              
              <div className="p-6 space-y-6">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-medium text-gray-600">Status</label>
                    <div className={`inline-flex items-center px-2 py-1 rounded-full text-sm ${getStatusColor(selectedService.status)}`}>
                      {getStatusIcon(selectedService.status)}
                      <span className="ml-1 capitalize">{selectedService.status}</span>
                    </div>
                  </div>
                  <div>
                    <label className="text-sm font-medium text-gray-600">Version</label>
                    <p className="text-sm text-gray-900">v{selectedService.version}</p>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-medium text-gray-600">URL</label>
                    <p className="text-sm text-gray-900 font-mono">{selectedService.url}</p>
                  </div>
                  <div>
                    <label className="text-sm font-medium text-gray-600">Port</label>
                    <p className="text-sm text-gray-900">{selectedService.port}</p>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-medium text-gray-600">Uptime</label>
                    <p className="text-sm text-gray-900">{selectedService.uptime}</p>
                  </div>
                  <div>
                    <label className="text-sm font-medium text-gray-600">Last Restart</label>
                    <p className="text-sm text-gray-900">
                      {new Date(selectedService.lastRestart).toLocaleString()}
                    </p>
                  </div>
                </div>

                <div>
                  <label className="text-sm font-medium text-gray-600">Health Check</label>
                  <div className="mt-2 p-3 bg-gray-50 rounded-lg">
                    <p className="text-sm text-gray-900 font-mono">
                      {selectedService.health.endpoint}
                    </p>
                    <p className="text-sm text-gray-600 mt-1">
                      Response Time: {selectedService.health.responseTime}ms
                    </p>
                    <p className="text-sm text-gray-600">
                      Last Check: {new Date(selectedService.health.lastCheck).toLocaleString()}
                    </p>
                  </div>
                </div>

                <div className="flex space-x-3">
                  <button
                    onClick={() => handleServiceAction(selectedService.id, 'restart')}
                    className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 transition-colors"
                  >
                    <RotateCcw className="h-4 w-4 mr-2 inline" />
                    Restart Service
                  </button>
                  <a
                    href={selectedService.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="bg-gray-100 text-gray-700 px-4 py-2 rounded hover:bg-gray-200 transition-colors"
                  >
                    <ExternalLink className="h-4 w-4 mr-2 inline" />
                    Open Service
                  </a>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}
