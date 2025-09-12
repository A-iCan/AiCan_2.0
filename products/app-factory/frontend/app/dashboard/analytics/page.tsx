'use client'

import {
    Activity,
    ArrowLeft,
    BarChart3,
    Clock,
    DollarSign,
    Download,
    Globe,
    RefreshCw,
    Shield,
    Target,
    TrendingDown,
    TrendingUp,
    Users,
    Zap
} from 'lucide-react'
import Link from 'next/link'
import React, { useEffect, useState } from 'react'

interface AnalyticsData {
  period: string
  totalUsers: number
  activeUsers: number
  newUsers: number
  totalRequests: number
  successfulRequests: number
  failedRequests: number
  averageResponseTime: number
  revenue: number
  conversionRate: number
  topFeatures: Array<{
    name: string
    usage: number
    growth: number
  }>
  geographicData: Array<{
    country: string
    users: number
    revenue: number
  }>
  hourlyData: Array<{
    hour: number
    requests: number
    users: number
  }>
}

interface KPI {
  name: string
  value: number
  change: number
  trend: 'up' | 'down' | 'stable'
  icon: React.ReactNode
  color: string
}

export default function AnalyticsPage() {
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(null)
  const [timeRange, setTimeRange] = useState('7d')
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    fetchAnalytics()
    const interval = setInterval(fetchAnalytics, 30000)
    return () => clearInterval(interval)
  }, [timeRange])

  const fetchAnalytics = async () => {
    try {
      setIsLoading(true)
      
      // Generate mock analytics data
      const baseUsers = timeRange === '7d' ? 1000 : timeRange === '30d' ? 5000 : 20000
      const baseRequests = timeRange === '7d' ? 50000 : timeRange === '30d' ? 250000 : 1000000
      
      const mockData: AnalyticsData = {
        period: timeRange,
        totalUsers: baseUsers + Math.floor(Math.random() * 1000),
        activeUsers: Math.floor(baseUsers * 0.3) + Math.floor(Math.random() * 200),
        newUsers: Math.floor(baseUsers * 0.1) + Math.floor(Math.random() * 50),
        totalRequests: baseRequests + Math.floor(Math.random() * 10000),
        successfulRequests: Math.floor(baseRequests * 0.95) + Math.floor(Math.random() * 5000),
        failedRequests: Math.floor(baseRequests * 0.05) + Math.floor(Math.random() * 500),
        averageResponseTime: 150 + Math.random() * 100,
        revenue: (baseUsers * 50) + Math.floor(Math.random() * 10000),
        conversionRate: 15 + Math.random() * 10,
        topFeatures: [
          { name: 'Flight Search', usage: 85, growth: 12 },
          { name: 'AI Chat', usage: 72, growth: 8 },
          { name: 'Booking System', usage: 68, growth: 15 },
          { name: 'Price Alerts', usage: 45, growth: 25 },
          { name: 'Travel Planning', usage: 38, growth: 18 }
        ],
        geographicData: [
          { country: 'United States', users: 450, revenue: 22500 },
          { country: 'United Kingdom', users: 320, revenue: 16000 },
          { country: 'Canada', users: 280, revenue: 14000 },
          { country: 'Australia', users: 250, revenue: 12500 },
          { country: 'Germany', users: 200, revenue: 10000 }
        ],
        hourlyData: Array.from({ length: 24 }, (_, i) => ({
          hour: i,
          requests: Math.floor(Math.random() * 1000) + 500,
          users: Math.floor(Math.random() * 100) + 50
        }))
      }

      setAnalytics(mockData)
      setIsLoading(false)
    } catch (error) {
      console.error('Failed to fetch analytics:', error)
      setIsLoading(false)
    }
  }

  const kpis: KPI[] = analytics ? [
    {
      name: 'Total Users',
      value: analytics.totalUsers,
      change: 12.5,
      trend: 'up',
      icon: <Users className="h-5 w-5" />,
      color: 'text-blue-600 bg-blue-100'
    },
    {
      name: 'Active Users',
      value: analytics.activeUsers,
      change: 8.3,
      trend: 'up',
      icon: <Activity className="h-5 w-5" />,
      color: 'text-green-600 bg-green-100'
    },
    {
      name: 'Total Revenue',
      value: analytics.revenue,
      change: 15.2,
      trend: 'up',
      icon: <DollarSign className="h-5 w-5" />,
      color: 'text-yellow-600 bg-yellow-100'
    },
    {
      name: 'Conversion Rate',
      value: analytics.conversionRate,
      change: -2.1,
      trend: 'down',
      icon: <Target className="h-5 w-5" />,
      color: 'text-purple-600 bg-purple-100'
    },
    {
      name: 'Avg Response Time',
      value: analytics.averageResponseTime,
      change: -5.7,
      trend: 'up',
      icon: <Clock className="h-5 w-5" />,
      color: 'text-red-600 bg-red-100'
    },
    {
      name: 'Success Rate',
      value: (analytics.successfulRequests / analytics.totalRequests) * 100,
      change: 1.2,
      trend: 'up',
      icon: <Shield className="h-5 w-5" />,
      color: 'text-indigo-600 bg-indigo-100'
    }
  ] : []

  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case 'up': return <TrendingUp className="h-4 w-4 text-green-500" />
      case 'down': return <TrendingDown className="h-4 w-4 text-red-500" />
      default: return <Activity className="h-4 w-4 text-gray-500" />
    }
  }

  const getTrendColor = (trend: string) => {
    switch (trend) {
      case 'up': return 'text-green-600'
      case 'down': return 'text-red-600'
      default: return 'text-gray-600'
    }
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
              <div className="bg-yellow-600 rounded-lg p-2 mr-3">
                <BarChart3 className="h-6 w-6 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">Analytics Dashboard</h1>
                <p className="text-sm text-gray-600">Performance insights and business metrics</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <select
                value={timeRange}
                onChange={(e) => setTimeRange(e.target.value)}
                className="border border-gray-300 rounded-lg px-3 py-2 text-sm"
              >
                <option value="7d">Last 7 Days</option>
                <option value="30d">Last 30 Days</option>
                <option value="90d">Last 90 Days</option>
              </select>
              <button 
                onClick={() => fetchAnalytics()}
                className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors"
              >
                <RefreshCw className="h-4 w-4 mr-2 inline" />
                Refresh
              </button>
              <button className="bg-gray-100 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-200 transition-colors">
                <Download className="h-4 w-4 mr-2 inline" />
                Export
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {isLoading ? (
          <div className="flex items-center justify-center h-64">
            <div className="text-center">
              <RefreshCw className="h-8 w-8 text-gray-400 animate-spin mx-auto mb-4" />
              <p className="text-gray-600">Loading analytics data...</p>
            </div>
          </div>
        ) : analytics ? (
          <>
            {/* KPI Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
              {kpis.map((kpi, index) => (
                <div key={index} className="bg-white rounded-lg p-6 shadow-sm border">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm font-medium text-gray-600">{kpi.name}</p>
                      <p className="text-2xl font-bold text-gray-900">
                        {kpi.name.includes('Rate') ? `${kpi.value.toFixed(1)}%` :
                         kpi.name.includes('Time') ? `${kpi.value.toFixed(0)}ms` :
                         kpi.name.includes('Revenue') ? `$${kpi.value.toLocaleString()}` :
                         kpi.value.toLocaleString()}
                      </p>
                    </div>
                    <div className={`rounded-lg p-3 ${kpi.color}`}>
                      {kpi.icon}
                    </div>
                  </div>
                  <div className="mt-4 flex items-center">
                    {getTrendIcon(kpi.trend)}
                    <span className={`ml-2 text-sm font-medium ${getTrendColor(kpi.trend)}`}>
                      {kpi.change > 0 ? '+' : ''}{kpi.change.toFixed(1)}%
                    </span>
                    <span className="ml-2 text-sm text-gray-600">vs last period</span>
                  </div>
                </div>
              ))}
            </div>

            {/* Charts Section */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
              {/* Usage Trends */}
              <div className="bg-white rounded-lg p-6 shadow-sm border">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Usage Trends</h3>
                <div className="h-64 flex items-center justify-center bg-gray-50 rounded-lg">
                  <div className="text-center">
                    <BarChart3 className="h-12 w-12 text-gray-400 mx-auto mb-2" />
                    <p className="text-gray-600">Usage trends chart</p>
                    <p className="text-sm text-gray-500">Integration with Chart.js or Recharts</p>
                  </div>
                </div>
              </div>

              {/* Geographic Distribution */}
              <div className="bg-white rounded-lg p-6 shadow-sm border">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Geographic Distribution</h3>
                <div className="space-y-4">
                  {analytics.geographicData.map((country, index) => (
                    <div key={index} className="flex items-center justify-between">
                      <div className="flex items-center">
                        <Globe className="h-4 w-4 text-gray-400 mr-2" />
                        <span className="text-sm font-medium text-gray-900">{country.country}</span>
                      </div>
                      <div className="text-right">
                        <p className="text-sm font-medium text-gray-900">{country.users} users</p>
                        <p className="text-xs text-gray-600">${country.revenue.toLocaleString()}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Feature Usage */}
            <div className="bg-white rounded-lg p-6 shadow-sm border mb-8">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Feature Usage</h3>
              <div className="space-y-4">
                {analytics.topFeatures.map((feature, index) => (
                  <div key={index} className="flex items-center justify-between">
                    <div className="flex items-center">
                      <div className="w-8 h-8 bg-blue-100 rounded-lg flex items-center justify-center mr-3">
                        <Zap className="h-4 w-4 text-blue-600" />
                      </div>
                      <div>
                        <p className="font-medium text-gray-900">{feature.name}</p>
                        <p className="text-sm text-gray-600">{feature.usage}% usage</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="flex items-center">
                        {feature.growth > 0 ? 
                          <TrendingUp className="h-4 w-4 text-green-500 mr-1" /> :
                          <TrendingDown className="h-4 w-4 text-red-500 mr-1" />
                        }
                        <span className={`text-sm font-medium ${
                          feature.growth > 0 ? 'text-green-600' : 'text-red-600'
                        }`}>
                          {feature.growth > 0 ? '+' : ''}{feature.growth}%
                        </span>
                      </div>
                      <div className="w-32 bg-gray-200 rounded-full h-2 mt-1">
                        <div 
                          className="bg-blue-600 h-2 rounded-full" 
                          style={{ width: `${feature.usage}%` }}
                        ></div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Performance Metrics */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              <div className="bg-white rounded-lg p-6 shadow-sm border">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Request Volume</h3>
                <div className="h-64 flex items-center justify-center bg-gray-50 rounded-lg">
                  <div className="text-center">
                    <Activity className="h-12 w-12 text-gray-400 mx-auto mb-2" />
                    <p className="text-gray-600">Request volume chart</p>
                    <p className="text-sm text-gray-500">Hourly request patterns</p>
                  </div>
                </div>
              </div>

              <div className="bg-white rounded-lg p-6 shadow-sm border">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Response Time</h3>
                <div className="h-64 flex items-center justify-center bg-gray-50 rounded-lg">
                  <div className="text-center">
                    <Clock className="h-12 w-12 text-gray-400 mx-auto mb-2" />
                    <p className="text-gray-600">Response time chart</p>
                    <p className="text-sm text-gray-500">Performance over time</p>
                  </div>
                </div>
              </div>
            </div>
          </>
        ) : (
          <div className="text-center py-12">
            <BarChart3 className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No Analytics Data</h3>
            <p className="text-gray-600">Unable to load analytics data. Please try again.</p>
          </div>
        )}
      </main>
    </div>
  )
}
