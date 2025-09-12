'use client'

// Enterprise Dashboard - Microsoft Power BI / Salesforce Lightning inspired design
// Comprehensive enterprise system monitoring and management interface

import React, { useState, useEffect } from 'react'
import { 
  Shield, 
  Activity, 
  BarChart3, 
  Users, 
  Server, 
  AlertTriangle, 
  CheckCircle, 
  XCircle, 
  Clock, 
  TrendingUp,
  Database,
  Bot,
  Lock,
  Settings,
  RefreshCcw,
  ArrowRight
} from 'lucide-react'

interface EnterpriseStatus {
  services: {
    registry: any;
    agents: any;
    analytics: any;
    security: any;
  };
  health: {
    overall: 'healthy' | 'degraded' | 'unhealthy';
    uptime: number;
    lastCheck: string;
  };
  metrics: {
    totalRequests: number;
    averageResponseTime: number;
    errorRate: number;
  };
}

interface SystemInsight {
  category: string;
  insight: string;
  impact: 'low' | 'medium' | 'high';
  trend?: 'improving' | 'stable' | 'declining';
}

export default function EnterpriseDashboard() {
  const [status, setStatus] = useState<EnterpriseStatus | null>(null);
  const [insights, setInsights] = useState<SystemInsight[]>([]);
  const [loading, setLoading] = useState(true);
  const [lastRefresh, setLastRefresh] = useState<Date>(new Date());
  const [autoRefresh, setAutoRefresh] = useState(true);

  useEffect(() => {
    fetchEnterpriseStatus();
    
    if (autoRefresh) {
      const interval = setInterval(fetchEnterpriseStatus, 30000); // 30 seconds
      return () => clearInterval(interval);
    }
  }, [autoRefresh]);

  const fetchEnterpriseStatus = async () => {
    try {
      setLoading(true);
      
      // Fetch overall status
      const statusResponse = await fetch('/api/enterprise');
      const statusData = await statusResponse.json();
      
      if (statusData.success) {
        setStatus(statusData.data);
      }

      // Fetch system insights
      const insightsResponse = await fetch('/api/enterprise', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          operation: 'analyze',
          type: 'system-health'
        })
      });
      const insightsData = await insightsResponse.json();
      
      if (insightsData.success) {
        setInsights(insightsData.data.insights || []);
      }

      setLastRefresh(new Date());
    } catch (error) {
      console.error('Failed to fetch enterprise status:', error);
    } finally {
      setLoading(false);
    }
  };

  const getHealthColor = (health: string) => {
    switch (health) {
      case 'healthy': return 'text-green-600 bg-green-100';
      case 'degraded': return 'text-yellow-600 bg-yellow-100';
      case 'unhealthy': return 'text-red-600 bg-red-100';
      default: return 'text-gray-600 bg-gray-100';
    }
  };

  const getHealthIcon = (health: string) => {
    switch (health) {
      case 'healthy': return <CheckCircle className="h-5 w-5" />;
      case 'degraded': return <AlertTriangle className="h-5 w-5" />;
      case 'unhealthy': return <XCircle className="h-5 w-5" />;
      default: return <Clock className="h-5 w-5" />;
    }
  };

  const getImpactColor = (impact: string) => {
    switch (impact) {
      case 'high': return 'border-red-200 bg-red-50';
      case 'medium': return 'border-yellow-200 bg-yellow-50';
      case 'low': return 'border-green-200 bg-green-50';
      default: return 'border-gray-200 bg-gray-50';
    }
  };

  const formatUptime = (seconds: number) => {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    return `${hours}h ${minutes}m`;
  };

  if (loading && !status) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <RefreshCcw className="h-8 w-8 text-blue-600 animate-spin mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-900 mb-2">Loading Enterprise Dashboard</h2>
          <p className="text-gray-600">Gathering system status and insights...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center">
              <Shield className="h-8 w-8 text-blue-600 mr-3" />
              <div>
                <h1 className="text-2xl font-bold text-gray-900">Enterprise Command Center</h1>
                <p className="text-sm text-gray-600">
                  Comprehensive monitoring and management for DevApp enterprise systems
                </p>
              </div>
            </div>
            
            <div className="flex items-center space-x-4">
              <div className="flex items-center text-sm text-gray-500">
                <Clock className="h-4 w-4 mr-1" />
                Last refresh: {lastRefresh.toLocaleTimeString()}
              </div>
              
              <button
                onClick={fetchEnterpriseStatus}
                disabled={loading}
                className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 disabled:opacity-50"
              >
                <RefreshCcw className={`h-4 w-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
                Refresh
              </button>
              
              <button
                onClick={() => setAutoRefresh(!autoRefresh)}
                className={`inline-flex items-center px-4 py-2 border rounded-md shadow-sm text-sm font-medium ${
                  autoRefresh 
                    ? 'border-green-300 text-green-700 bg-green-50 hover:bg-green-100'
                    : 'border-gray-300 text-gray-700 bg-white hover:bg-gray-50'
                }`}
              >
                <Activity className="h-4 w-4 mr-2" />
                Auto-refresh {autoRefresh ? 'ON' : 'OFF'}
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* System Health Overview */}
        {status && (
          <>
            <div className="mb-8">
              <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-lg font-semibold text-gray-900">System Health Overview</h2>
                  <div className={`flex items-center px-3 py-1 rounded-full text-sm font-medium ${getHealthColor(status.health.overall)}`}>
                    {getHealthIcon(status.health.overall)}
                    <span className="ml-2 capitalize">{status.health.overall}</span>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  <div className="text-center p-4 bg-blue-50 rounded-lg">
                    <div className="text-2xl font-bold text-blue-600 mb-1">{formatUptime(status.health.uptime)}</div>
                    <div className="text-sm text-blue-700">System Uptime</div>
                  </div>
                  
                  <div className="text-center p-4 bg-green-50 rounded-lg">
                    <div className="text-2xl font-bold text-green-600 mb-1">
                      {status.metrics.totalRequests.toLocaleString()}
                    </div>
                    <div className="text-sm text-green-700">Total Requests</div>
                  </div>
                  
                  <div className="text-center p-4 bg-purple-50 rounded-lg">
                    <div className="text-2xl font-bold text-purple-600 mb-1">
                      {status.metrics.averageResponseTime.toFixed(0)}ms
                    </div>
                    <div className="text-sm text-purple-700">Avg Response Time</div>
                  </div>
                </div>
              </div>
            </div>

            {/* Service Status Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
              {/* Service Registry */}
              <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center">
                    <Server className="h-8 w-8 text-blue-600" />
                    <h3 className="ml-3 text-lg font-semibold text-gray-900">Services</h3>
                  </div>
                  <div className="text-2xl font-bold text-blue-600">
                    {status.services.registry.healthyServices}/{status.services.registry.totalServices}
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Healthy</span>
                    <span className="text-green-600 font-medium">{status.services.registry.healthyServices}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Degraded</span>
                    <span className="text-yellow-600 font-medium">{status.services.registry.degradedServices}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Unhealthy</span>
                    <span className="text-red-600 font-medium">{status.services.registry.unhealthyServices}</span>
                  </div>
                  <div className="mt-3 pt-3 border-t border-gray-200">
                    <div className="text-xs text-gray-500">
                      Avg Latency: {status.services.registry.averageLatency.toFixed(0)}ms
                    </div>
                  </div>
                </div>
              </div>

              {/* AI Agents */}
              <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center">
                    <Bot className="h-8 w-8 text-purple-600" />
                    <h3 className="ml-3 text-lg font-semibold text-gray-900">AI Agents</h3>
                  </div>
                  <div className="text-2xl font-bold text-purple-600">
                    {status.services.agents.activeAgents}/{status.services.agents.totalAgents}
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Active</span>
                    <span className="text-green-600 font-medium">{status.services.agents.activeAgents}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Degraded</span>
                    <span className="text-yellow-600 font-medium">{status.services.agents.degradedAgents}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Failed</span>
                    <span className="text-red-600 font-medium">{status.services.agents.failedAgents}</span>
                  </div>
                  <div className="mt-3 pt-3 border-t border-gray-200">
                    <div className="text-xs text-gray-500">
                      Running Tasks: {status.services.agents.runningTasks}
                    </div>
                  </div>
                </div>
              </div>

              {/* Analytics */}
              <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center">
                    <BarChart3 className="h-8 w-8 text-green-600" />
                    <h3 className="ml-3 text-lg font-semibold text-gray-900">Analytics</h3>
                  </div>
                  <div className="text-2xl font-bold text-green-600">
                    {status.services.analytics.dataSources.active}/{status.services.analytics.dataSources.total}
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Data Sources</span>
                    <span className="text-green-600 font-medium">{status.services.analytics.dataSources.active}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Queries</span>
                    <span className="text-blue-600 font-medium">{status.services.analytics.queries.total}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Dashboards</span>
                    <span className="text-purple-600 font-medium">{status.services.analytics.dashboards.total}</span>
                  </div>
                  <div className="mt-3 pt-3 border-t border-gray-200">
                    <div className="text-xs text-gray-500">
                      Cache Hit: {(status.services.analytics.cacheHitRate * 100).toFixed(1)}%
                    </div>
                  </div>
                </div>
              </div>

              {/* Security */}
              <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center">
                    <Lock className="h-8 w-8 text-red-600" />
                    <h3 className="ml-3 text-lg font-semibold text-gray-900">Security</h3>
                  </div>
                  <div className="text-2xl font-bold text-red-600">
                    {status.services.security.threats.active}
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Active Threats</span>
                    <span className="text-red-600 font-medium">{status.services.security.threats.active}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Principals</span>
                    <span className="text-blue-600 font-medium">{status.services.security.principals.active}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Sessions</span>
                    <span className="text-green-600 font-medium">{status.services.security.activeSessions}</span>
                  </div>
                  <div className="mt-3 pt-3 border-t border-gray-200">
                    <div className="text-xs text-gray-500">
                      Compliance: {status.services.security.complianceStandards.compliant}/{status.services.security.complianceStandards.standards}
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* System Insights */}
            {insights.length > 0 && (
              <div className="mb-8">
                <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                  <div className="flex items-center mb-6">
                    <TrendingUp className="h-6 w-6 text-blue-600 mr-3" />
                    <h2 className="text-lg font-semibold text-gray-900">System Insights</h2>
                  </div>
                  
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {insights.map((insight, index) => (
                      <div 
                        key={index}
                        className={`p-4 rounded-lg border-l-4 ${getImpactColor(insight.impact)}`}
                      >
                        <div className="flex items-center justify-between mb-2">
                          <h3 className="font-medium text-gray-900">{insight.category}</h3>
                          <div className="flex items-center space-x-2">
                            <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                              insight.impact === 'high' ? 'bg-red-100 text-red-800' :
                              insight.impact === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                              'bg-green-100 text-green-800'
                            }`}>
                              {insight.impact} impact
                            </span>
                            {insight.trend && (
                              <span className={`text-xs ${
                                insight.trend === 'improving' ? 'text-green-600' :
                                insight.trend === 'declining' ? 'text-red-600' :
                                'text-gray-600'
                              }`}>
                                {insight.trend}
                              </span>
                            )}
                          </div>
                        </div>
                        <p className="text-sm text-gray-700">{insight.insight}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Quick Actions */}
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
              <div className="flex items-center mb-6">
                <Settings className="h-6 w-6 text-blue-600 mr-3" />
                <h2 className="text-lg font-semibold text-gray-900">Quick Actions</h2>
              </div>
              
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <button className="flex items-center justify-between p-4 bg-blue-50 hover:bg-blue-100 rounded-lg border border-blue-200 transition-colors">
                  <div>
                    <div className="font-medium text-blue-900">Deploy Workflow</div>
                    <div className="text-sm text-blue-700">Enterprise code deployment</div>
                  </div>
                  <ArrowRight className="h-5 w-5 text-blue-600" />
                </button>
                
                <button className="flex items-center justify-between p-4 bg-green-50 hover:bg-green-100 rounded-lg border border-green-200 transition-colors">
                  <div>
                    <div className="font-medium text-green-900">Analytics Dashboard</div>
                    <div className="text-sm text-green-700">View system metrics</div>
                  </div>
                  <ArrowRight className="h-5 w-5 text-green-600" />
                </button>
                
                <button className="flex items-center justify-between p-4 bg-purple-50 hover:bg-purple-100 rounded-lg border border-purple-200 transition-colors">
                  <div>
                    <div className="font-medium text-purple-900">Security Audit</div>
                    <div className="text-sm text-purple-700">Run compliance check</div>
                  </div>
                  <ArrowRight className="h-5 w-5 text-purple-600" />
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  )
}