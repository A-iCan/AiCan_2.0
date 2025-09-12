'use client'

import {
    Activity,
    AlertTriangle,
    BarChart3,
    CheckCircle,
    Clock,
    Monitor,
    Plane,
    Server,
    Settings,
    TrendingUp,
    Users
} from 'lucide-react'
import Link from 'next/link'
import { useEffect, useState } from 'react'

interface ServiceStatus {
  name: string
  status: 'online' | 'offline' | 'warning'
  url: string
  port: number
  cpu: number
  memory: number
  uptime: string
}

interface SystemMetrics {
  totalRequests: number
  activeUsers: number
  responseTime: number
  errorRate: number
  throughput: number
}

export default function UnifiedDashboard() {
  const [services, setServices] = useState<ServiceStatus[]>([])
  const [metrics, setMetrics] = useState<SystemMetrics>({
    totalRequests: 0,
    activeUsers: 0,
    responseTime: 0,
    errorRate: 0,
    throughput: 0
  })
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    fetchSystemData()
    const interval = setInterval(fetchSystemData, 5000)
    return () => clearInterval(interval)
  }, [])

  const fetchSystemData = async () => {
    try {
      // Check Fly.io routing status first
      let flyRoutingStatus = 'unknown'
      let compromiseDetected = false
      
      try {
        const routingResponse = await fetch('http://localhost:3000/compromise-status', {
          method: 'GET',
          signal: AbortSignal.timeout(2000)
        })
        if (routingResponse.ok) {
          const routingData = await routingResponse.json()
          flyRoutingStatus = routingData.compromised ? 'local-fallback' : 'fly-primary'
          compromiseDetected = routingData.compromised
        }
      } catch (error) {
        console.log('Fly.io routing not available, using direct service checks')
      }

      // Fetch service statuses
      const servicePromises = [
        { name: 'Fly.io Gateway', url: 'http://localhost:3000', port: 3000, isGateway: true },
        { name: 'Main App', url: 'http://localhost:3000', port: 3000 },
        { name: 'AI Gateway', url: 'http://localhost:3003', port: 3003 },
        { name: 'Search Service', url: 'http://localhost:3004', port: 3004 },
        { name: 'Booking Service', url: 'http://localhost:3005', port: 3005 },
        { name: 'S2 Core', url: 'http://localhost:8080', port: 8080 },
        { name: 'S2 Orchestrator', url: 'http://localhost:8081', port: 8081 },
        { name: 'Tu Health', url: 'http://localhost:8082', port: 8082 },
        { name: 'Enterprise Monitor', url: 'http://localhost:8889', port: 8889 },
        { name: 'SRE Dashboard', url: 'http://localhost:3001', port: 3001 },
        { name: 'Prometheus', url: 'http://localhost:9091', port: 9091 }
      ].map(async (service) => {
        try {
          const response = await fetch(`${service.url}/health`, { 
            method: 'GET',
            signal: AbortSignal.timeout(2000)
          })
          return {
            ...service,
            status: response.ok ? 'online' : 'warning',
            cpu: Math.random() * 100,
            memory: Math.random() * 100,
            uptime: `${Math.floor(Math.random() * 24)}h ${Math.floor(Math.random() * 60)}m`,
            flyRouting: service.isGateway ? flyRoutingStatus : 'n/a',
            compromised: service.isGateway ? compromiseDetected : false
          }
        } catch {
          return {
            ...service,
            status: 'offline',
            cpu: 0,
            memory: 0,
            uptime: '0h 0m',
            flyRouting: service.isGateway ? 'offline' : 'n/a',
            compromised: false
          }
        }
      })

      const serviceStatuses = await Promise.all(servicePromises)
      setServices(serviceStatuses)

      // Simulate metrics
      setMetrics({
        totalRequests: Math.floor(Math.random() * 10000) + 5000,
        activeUsers: Math.floor(Math.random() * 1000) + 100,
        responseTime: Math.random() * 200 + 50,
        errorRate: Math.random() * 2,
        throughput: Math.random() * 1000 + 500
      })

      setIsLoading(false)
    } catch (error) {
      console.error('Failed to fetch system data:', error)
      setIsLoading(false)
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'online': return 'text-green-600 bg-green-100'
      case 'warning': return 'text-yellow-600 bg-yellow-100'
      case 'offline': return 'text-red-600 bg-red-100'
      default: return 'text-gray-600 bg-gray-100'
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'online': return <CheckCircle className="h-4 w-4" />
      case 'warning': return <AlertTriangle className="h-4 w-4" />
      case 'offline': return <AlertTriangle className="h-4 w-4" />
      default: return <Clock className="h-4 w-4" />
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center">
              <div className="bg-blue-600 rounded-lg p-2 mr-3">
                <Plane className="h-6 w-6 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">AiCan Unified Dashboard</h1>
                <p className="text-sm text-gray-600">Enterprise AI Platform Management</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <div className="flex items-center text-sm text-gray-600">
                <Activity className="h-4 w-4 mr-1" />
                Last updated: {new Date().toLocaleTimeString()}
              </div>
              <button className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors">
                <Settings className="h-4 w-4 mr-2 inline" />
                Settings
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Navigation */}
      <nav className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex space-x-8 py-3">
            <Link href="/dashboard" className="text-blue-600 border-b-2 border-blue-600 pb-2 font-medium">
              Overview
            </Link>
            <Link href="/dashboard/services" className="text-gray-600 hover:text-gray-900 pb-2 font-medium">
              Services
            </Link>
            <Link href="/dashboard/monitoring" className="text-gray-600 hover:text-gray-900 pb-2 font-medium">
              Monitoring
            </Link>
            <Link href="/dashboard/agents" className="text-gray-600 hover:text-gray-900 pb-2 font-medium">
              AI Agents
            </Link>
            <Link href="/dashboard/analytics" className="text-gray-600 hover:text-gray-900 pb-2 font-medium">
              Analytics
            </Link>
            <Link href="/dashboard/settings" className="text-gray-600 hover:text-gray-900 pb-2 font-medium">
              Settings
            </Link>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Metrics Overview */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <div className="bg-white rounded-lg p-6 shadow-sm border">
            <div className="flex items-center">
              <div className="bg-blue-100 rounded-lg p-3">
                <BarChart3 className="h-6 w-6 text-blue-600" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Total Requests</p>
                <p className="text-2xl font-bold text-gray-900">{metrics.totalRequests.toLocaleString()}</p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-lg p-6 shadow-sm border">
            <div className="flex items-center">
              <div className="bg-green-100 rounded-lg p-3">
                <Users className="h-6 w-6 text-green-600" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Active Users</p>
                <p className="text-2xl font-bold text-gray-900">{metrics.activeUsers}</p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-lg p-6 shadow-sm border">
            <div className="flex items-center">
              <div className="bg-yellow-100 rounded-lg p-3">
                <Clock className="h-6 w-6 text-yellow-600" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Avg Response Time</p>
                <p className="text-2xl font-bold text-gray-900">{metrics.responseTime.toFixed(0)}ms</p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-lg p-6 shadow-sm border">
            <div className="flex items-center">
              <div className="bg-red-100 rounded-lg p-3">
                <AlertTriangle className="h-6 w-6 text-red-600" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Error Rate</p>
                <p className="text-2xl font-bold text-gray-900">{metrics.errorRate.toFixed(2)}%</p>
              </div>
            </div>
          </div>
        </div>

        {/* Services Status */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          <div className="bg-white rounded-lg shadow-sm border">
            <div className="px-6 py-4 border-b">
              <h3 className="text-lg font-semibold text-gray-900">Service Status</h3>
            </div>
            <div className="p-6">
              <div className="space-y-4">
                {services.map((service) => (
                  <div key={service.name} className="flex items-center justify-between p-4 border rounded-lg">
                    <div className="flex items-center">
                      <div className={`p-2 rounded-full ${getStatusColor(service.status)}`}>
                        {getStatusIcon(service.status)}
                      </div>
                      <div className="ml-3">
                        <p className="font-medium text-gray-900">{service.name}</p>
                        <p className="text-sm text-gray-600">Port {service.port}</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-sm text-gray-600">CPU: {service.cpu.toFixed(1)}%</p>
                      <p className="text-sm text-gray-600">Memory: {service.memory.toFixed(1)}%</p>
                      <p className="text-sm text-gray-600">Uptime: {service.uptime}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="bg-white rounded-lg shadow-sm border">
            <div className="px-6 py-4 border-b">
              <h3 className="text-lg font-semibold text-gray-900">Quick Actions</h3>
            </div>
            <div className="p-6">
              <div className="grid grid-cols-2 gap-4">
                <Link href="/dashboard/services" className="p-4 border rounded-lg hover:bg-gray-50 transition-colors">
                  <Server className="h-6 w-6 text-blue-600 mb-2" />
                  <p className="font-medium text-gray-900">Manage Services</p>
                  <p className="text-sm text-gray-600">View and control all services</p>
                </Link>
                
                <Link href="/dashboard/monitoring" className="p-4 border rounded-lg hover:bg-gray-50 transition-colors">
                  <Monitor className="h-6 w-6 text-green-600 mb-2" />
                  <p className="font-medium text-gray-900">System Monitoring</p>
                  <p className="text-sm text-gray-600">Real-time metrics and logs</p>
                </Link>
                
                <Link href="/dashboard/agents" className="p-4 border rounded-lg hover:bg-gray-50 transition-colors">
                  <Users className="h-6 w-6 text-purple-600 mb-2" />
                  <p className="font-medium text-gray-900">AI Agents</p>
                  <p className="text-sm text-gray-600">Manage AI workflows</p>
                </Link>
                
                <Link href="/dashboard/analytics" className="p-4 border rounded-lg hover:bg-gray-50 transition-colors">
                  <TrendingUp className="h-6 w-6 text-yellow-600 mb-2" />
                  <p className="font-medium text-gray-900">Analytics</p>
                  <p className="text-sm text-gray-600">Performance insights</p>
                </Link>
              </div>
            </div>
          </div>
        </div>

        {/* Recent Activity */}
        <div className="bg-white rounded-lg shadow-sm border">
          <div className="px-6 py-4 border-b">
            <h3 className="text-lg font-semibold text-gray-900">Recent Activity</h3>
          </div>
          <div className="p-6">
            <div className="space-y-4">
              <div className="flex items-center p-3 bg-green-50 rounded-lg">
                <CheckCircle className="h-5 w-5 text-green-600 mr-3" />
                <div>
                  <p className="font-medium text-gray-900">System deployment completed</p>
                  <p className="text-sm text-gray-600">All services are now online and operational</p>
                </div>
                <div className="ml-auto text-sm text-gray-500">2 minutes ago</div>
              </div>
              
              <div className="flex items-center p-3 bg-blue-50 rounded-lg">
                <Activity className="h-5 w-5 text-blue-600 mr-3" />
                <div>
                  <p className="font-medium text-gray-900">Performance metrics updated</p>
                  <p className="text-sm text-gray-600">Response time improved by 15%</p>
                </div>
                <div className="ml-auto text-sm text-gray-500">5 minutes ago</div>
              </div>
              
              <div className="flex items-center p-3 bg-yellow-50 rounded-lg">
                <AlertTriangle className="h-5 w-5 text-yellow-600 mr-3" />
                <div>
                  <p className="font-medium text-gray-900">High CPU usage detected</p>
                  <p className="text-sm text-gray-600">AI Gateway service using 85% CPU</p>
                </div>
                <div className="ml-auto text-sm text-gray-500">10 minutes ago</div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}
