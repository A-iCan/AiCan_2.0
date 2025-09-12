'use client'

import {
    AlertTriangle,
    ArrowLeft,
    BarChart3,
    CheckCircle,
    Clock,
    Cpu,
    HardDrive,
    LineChart,
    MemoryStick,
    Monitor,
    Network,
    RefreshCw,
    TrendingDown,
    TrendingUp
} from 'lucide-react'
import Link from 'next/link'
import { useEffect, useState } from 'react'

interface MetricData {
  timestamp: string
  value: number
  label: string
}

interface SystemMetrics {
  cpu: MetricData[]
  memory: MetricData[]
  network: MetricData[]
  disk: MetricData[]
  requests: MetricData[]
  errors: MetricData[]
}

interface Alert {
  id: string
  severity: 'low' | 'medium' | 'high' | 'critical'
  message: string
  timestamp: string
  service: string
  resolved: boolean
}

export default function MonitoringPage() {
  const [metrics, setMetrics] = useState<SystemMetrics>({
    cpu: [],
    memory: [],
    network: [],
    disk: [],
    requests: [],
    errors: []
  })
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [timeRange, setTimeRange] = useState('1h')

  useEffect(() => {
    fetchMetrics()
    fetchAlerts()
    const interval = setInterval(() => {
      fetchMetrics()
      fetchAlerts()
    }, 5000)
    return () => clearInterval(interval)
  }, [timeRange])

  const fetchMetrics = async () => {
    try {
      // Generate mock metrics data
      const now = new Date()
      const dataPoints = timeRange === '1h' ? 12 : timeRange === '6h' ? 36 : 144
      const interval = timeRange === '1h' ? 5 : timeRange === '6h' ? 10 : 60

      const generateMetricData = (baseValue: number, variance: number = 0.2) => {
        return Array.from({ length: dataPoints }, (_, i) => ({
          timestamp: new Date(now.getTime() - (dataPoints - i - 1) * interval * 60000).toISOString(),
          value: baseValue + (Math.random() - 0.5) * variance * baseValue,
          label: `${i * interval}min ago`
        }))
      }

      setMetrics({
        cpu: generateMetricData(45, 0.3),
        memory: generateMetricData(60, 0.2),
        network: generateMetricData(25, 0.4),
        disk: generateMetricData(30, 0.1),
        requests: generateMetricData(1000, 0.5),
        errors: generateMetricData(5, 0.8)
      })

      setIsLoading(false)
    } catch (error) {
      console.error('Failed to fetch metrics:', error)
      setIsLoading(false)
    }
  }

  const fetchAlerts = async () => {
    try {
      const mockAlerts: Alert[] = [
        {
          id: '1',
          severity: 'high',
          message: 'High CPU usage detected on AI Gateway',
          timestamp: new Date(Date.now() - 5 * 60000).toISOString(),
          service: 'AI Gateway',
          resolved: false
        },
        {
          id: '2',
          severity: 'medium',
          message: 'Memory usage above 80% on Search Service',
          timestamp: new Date(Date.now() - 15 * 60000).toISOString(),
          service: 'Search Service',
          resolved: false
        },
        {
          id: '3',
          severity: 'low',
          message: 'Response time increased by 20%',
          timestamp: new Date(Date.now() - 30 * 60000).toISOString(),
          service: 'Main App',
          resolved: true
        },
        {
          id: '4',
          severity: 'critical',
          message: 'Service unavailable: Booking Service',
          timestamp: new Date(Date.now() - 45 * 60000).toISOString(),
          service: 'Booking Service',
          resolved: true
        }
      ]

      setAlerts(mockAlerts)
    } catch (error) {
      console.error('Failed to fetch alerts:', error)
    }
  }

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical': return 'text-red-600 bg-red-100'
      case 'high': return 'text-orange-600 bg-orange-100'
      case 'medium': return 'text-yellow-600 bg-yellow-100'
      case 'low': return 'text-blue-600 bg-blue-100'
      default: return 'text-gray-600 bg-gray-100'
    }
  }

  const getSeverityIcon = (severity: string) => {
    switch (severity) {
      case 'critical': return <AlertTriangle className="h-4 w-4" />
      case 'high': return <AlertTriangle className="h-4 w-4" />
      case 'medium': return <AlertTriangle className="h-4 w-4" />
      case 'low': return <Clock className="h-4 w-4" />
      default: return <Clock className="h-4 w-4" />
    }
  }

  const formatValue = (value: number, type: string) => {
    switch (type) {
      case 'cpu':
      case 'memory':
      case 'disk':
        return `${value.toFixed(1)}%`
      case 'network':
        return `${(value * 1000).toFixed(0)} KB/s`
      case 'requests':
        return `${value.toFixed(0)}/min`
      case 'errors':
        return `${value.toFixed(1)}/min`
      default:
        return value.toFixed(2)
    }
  }

  const getTrendIcon = (data: MetricData[]) => {
    if (data.length < 2) return <TrendingUp className="h-4 w-4 text-gray-400" />
    const latest = data[data.length - 1].value
    const previous = data[data.length - 2].value
    return latest > previous ? 
      <TrendingUp className="h-4 w-4 text-red-500" /> : 
      <TrendingDown className="h-4 w-4 text-green-500" />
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
              <div className="bg-green-600 rounded-lg p-2 mr-3">
                <Monitor className="h-6 w-6 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">System Monitoring</h1>
                <p className="text-sm text-gray-600">Real-time metrics and performance monitoring</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <select
                value={timeRange}
                onChange={(e) => setTimeRange(e.target.value)}
                className="border border-gray-300 rounded-lg px-3 py-2 text-sm"
              >
                <option value="1h">Last Hour</option>
                <option value="6h">Last 6 Hours</option>
                <option value="24h">Last 24 Hours</option>
              </select>
              <button 
                onClick={() => fetchMetrics()}
                className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors"
              >
                <RefreshCw className="h-4 w-4 mr-2 inline" />
                Refresh
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Metrics Overview */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <div className="bg-white rounded-lg p-6 shadow-sm border">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">CPU Usage</p>
                <p className="text-2xl font-bold text-gray-900">
                  {formatValue(metrics.cpu[metrics.cpu.length - 1]?.value || 0, 'cpu')}
                </p>
              </div>
              <div className="bg-red-100 rounded-lg p-3">
                <Cpu className="h-6 w-6 text-red-600" />
              </div>
            </div>
            <div className="mt-4 flex items-center">
              {getTrendIcon(metrics.cpu)}
              <span className="ml-2 text-sm text-gray-600">System-wide average</span>
            </div>
          </div>

          <div className="bg-white rounded-lg p-6 shadow-sm border">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Memory Usage</p>
                <p className="text-2xl font-bold text-gray-900">
                  {formatValue(metrics.memory[metrics.memory.length - 1]?.value || 0, 'memory')}
                </p>
              </div>
              <div className="bg-blue-100 rounded-lg p-3">
                <MemoryStick className="h-6 w-6 text-blue-600" />
              </div>
            </div>
            <div className="mt-4 flex items-center">
              {getTrendIcon(metrics.memory)}
              <span className="ml-2 text-sm text-gray-600">Total system memory</span>
            </div>
          </div>

          <div className="bg-white rounded-lg p-6 shadow-sm border">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Network I/O</p>
                <p className="text-2xl font-bold text-gray-900">
                  {formatValue(metrics.network[metrics.network.length - 1]?.value || 0, 'network')}
                </p>
              </div>
              <div className="bg-green-100 rounded-lg p-3">
                <Network className="h-6 w-6 text-green-600" />
              </div>
            </div>
            <div className="mt-4 flex items-center">
              {getTrendIcon(metrics.network)}
              <span className="ml-2 text-sm text-gray-600">Data transfer rate</span>
            </div>
          </div>

          <div className="bg-white rounded-lg p-6 shadow-sm border">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Disk Usage</p>
                <p className="text-2xl font-bold text-gray-900">
                  {formatValue(metrics.disk[metrics.disk.length - 1]?.value || 0, 'disk')}
                </p>
              </div>
              <div className="bg-yellow-100 rounded-lg p-3">
                <HardDrive className="h-6 w-6 text-yellow-600" />
              </div>
            </div>
            <div className="mt-4 flex items-center">
              {getTrendIcon(metrics.disk)}
              <span className="ml-2 text-sm text-gray-600">Storage utilization</span>
            </div>
          </div>
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          <div className="bg-white rounded-lg p-6 shadow-sm border">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">CPU & Memory Usage</h3>
            <div className="h-64 flex items-center justify-center bg-gray-50 rounded-lg">
              <div className="text-center">
                <BarChart3 className="h-12 w-12 text-gray-400 mx-auto mb-2" />
                <p className="text-gray-600">Chart visualization would go here</p>
                <p className="text-sm text-gray-500">Integration with Chart.js or Recharts</p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-lg p-6 shadow-sm border">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Request Rate & Errors</h3>
            <div className="h-64 flex items-center justify-center bg-gray-50 rounded-lg">
              <div className="text-center">
                <LineChart className="h-12 w-12 text-gray-400 mx-auto mb-2" />
                <p className="text-gray-600">Chart visualization would go here</p>
                <p className="text-sm text-gray-500">Integration with Chart.js or Recharts</p>
              </div>
            </div>
          </div>
        </div>

        {/* Alerts */}
        <div className="bg-white rounded-lg shadow-sm border">
          <div className="px-6 py-4 border-b">
            <h3 className="text-lg font-semibold text-gray-900">System Alerts</h3>
          </div>
          <div className="p-6">
            <div className="space-y-4">
              {alerts.map((alert) => (
                <div key={alert.id} className={`p-4 rounded-lg border-l-4 ${
                  alert.resolved ? 'bg-gray-50 border-gray-300' : 
                  alert.severity === 'critical' ? 'bg-red-50 border-red-500' :
                  alert.severity === 'high' ? 'bg-orange-50 border-orange-500' :
                  alert.severity === 'medium' ? 'bg-yellow-50 border-yellow-500' :
                  'bg-blue-50 border-blue-500'
                }`}>
                  <div className="flex items-center justify-between">
                    <div className="flex items-center">
                      <div className={`p-1 rounded-full ${getSeverityColor(alert.severity)}`}>
                        {getSeverityIcon(alert.severity)}
                      </div>
                      <div className="ml-3">
                        <p className="font-medium text-gray-900">{alert.message}</p>
                        <p className="text-sm text-gray-600">
                          {alert.service} • {new Date(alert.timestamp).toLocaleString()}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center space-x-2">
                      {alert.resolved ? (
                        <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                          <CheckCircle className="h-3 w-3 mr-1" />
                          Resolved
                        </span>
                      ) : (
                        <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-red-100 text-red-800">
                          <AlertTriangle className="h-3 w-3 mr-1" />
                          Active
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}
