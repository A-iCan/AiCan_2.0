import React, { useState, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Task, TaskStatus } from '@/types/task';
import { ProductivityReport, TeamInsights } from '@/types/analytics';
import { AIPrioritizationEngine } from '@/lib/services/AIPrioritizationEngine';
import { AnalyticsService } from '@/lib/services/AnalyticsService';

interface WorkflowDashboardProps {
  userId: string;
  teamId?: string;
}

export const WorkflowDashboard: React.FC<WorkflowDashboardProps> = ({ userId, teamId }) => {
  const [selectedPeriod, setSelectedPeriod] = useState<'week' | 'month' | 'quarter'>('week');
  const [showAIInsights, setShowAIInsights] = useState(true);

  // Fetch productivity report
  const { data: productivityReport, isLoading: loadingReport } = useQuery({
    queryKey: ['productivity-report', userId, selectedPeriod],
    queryFn: async () => {
      const response = await fetch(`/api/analytics/productivity?userId=${userId}&period=${selectedPeriod}`);
      return response.json();
    }
  });

  // Fetch team insights if teamId provided
  const { data: teamInsights, isLoading: loadingTeam } = useQuery({
    queryKey: ['team-insights', teamId],
    queryFn: async () => {
      if (!teamId) return null;
      const response = await fetch(`/api/analytics/team/${teamId}`);
      return response.json();
    },
    enabled: !!teamId
  });

  // Fetch AI task suggestions
  const { data: aiSuggestions } = useQuery({
    queryKey: ['ai-suggestions', userId],
    queryFn: async () => {
      const response = await fetch(`/api/ai/suggestions?userId=${userId}`);
      return response.json();
    },
    enabled: showAIInsights
  });

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-7xl mx-auto">
        <header className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Workflow Dashboard</h1>
          <p className="text-gray-600 mt-2">Track your productivity and optimize your workflow</p>
        </header>

        {/* Period Selector */}
        <div className="flex justify-between items-center mb-6">
          <div className="flex gap-2">
            {(['week', 'month', 'quarter'] as const).map(period => (
              <button
                key={period}
                onClick={() => setSelectedPeriod(period)}
                className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                  selectedPeriod === period
                    ? 'bg-primary-600 text-white'
                    : 'bg-white text-gray-700 hover:bg-gray-100'
                }`}
              >
                {period.charAt(0).toUpperCase() + period.slice(1)}
              </button>
            ))}
          </div>
          
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={showAIInsights}
              onChange={(e) => setShowAIInsights(e.target.checked)}
              className="rounded text-primary-600"
            />
            <span className="text-sm text-gray-700">Show AI Insights</span>
          </label>
        </div>

        {/* Main Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Productivity Score Card */}
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Productivity Score</h2>
            {loadingReport ? (
              <div className="animate-pulse h-32 bg-gray-200 rounded"></div>
            ) : (
              <div className="text-center">
                <div className="text-5xl font-bold text-primary-600">
                  {productivityReport?.productivityScore || 0}
                </div>
                <p className="text-gray-600 mt-2">Out of 100</p>
                <div className="mt-4">
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div 
                      className="bg-primary-600 h-2 rounded-full transition-all duration-500"
                      style={{ width: `${productivityReport?.productivityScore || 0}%` }}
                    />
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Key Metrics */}
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Key Metrics</h2>
            {loadingReport ? (
              <div className="animate-pulse space-y-3">
                {[1, 2, 3].map(i => (
                  <div key={i} className="h-8 bg-gray-200 rounded"></div>
                ))}
              </div>
            ) : (
              <div className="space-y-3">
                <MetricRow 
                  label="Tasks Completed" 
                  value={productivityReport?.tasksCompleted || 0}
                  trend="+12%"
                  positive
                />
                <MetricRow 
                  label="Avg Completion Time" 
                  value={`${Math.round(productivityReport?.averageCompletionTime || 0)}h`}
                  trend="-8%"
                  positive
                />
                <MetricRow 
                  label="On-Time Delivery" 
                  value={`${Math.round((productivityReport?.onTimeDeliveryRate || 0) * 100)}%`}
                  trend="+5%"
                  positive
                />
              </div>
            )}
          </div>

          {/* AI Insights */}
          {showAIInsights && (
            <div className="bg-white rounded-xl shadow-sm p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">AI Insights</h2>
              {aiSuggestions ? (
                <div className="space-y-3">
                  <div className="p-3 bg-blue-50 rounded-lg">
                    <p className="text-sm font-medium text-blue-900">Next Priority Task</p>
                    <p className="text-sm text-blue-700 mt-1">
                      {aiSuggestions.nextTask?.title || 'No urgent tasks'}
                    </p>
                  </div>
                  <div className="p-3 bg-yellow-50 rounded-lg">
                    <p className="text-sm font-medium text-yellow-900">Optimization Tip</p>
                    <p className="text-sm text-yellow-700 mt-1">
                      {aiSuggestions.optimizationTip || 'Keep up the good work!'}
                    </p>
                  </div>
                </div>
              ) : (
                <p className="text-gray-500 text-sm">Loading AI insights...</p>
              )}
            </div>
          )}
        </div>

        {/* Charts Section */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-6">
          {/* Burndown Chart */}
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Burndown Chart</h2>
            {productivityReport?.burndownChart ? (
              <BurndownChart data={productivityReport.burndownChart} />
            ) : (
              <div className="h-64 flex items-center justify-center text-gray-500">
                Loading chart...
              </div>
            )}
          </div>

          {/* Velocity Trend */}
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Velocity Trend</h2>
            {productivityReport?.velocityChart ? (
              <VelocityChart data={productivityReport.velocityChart} />
            ) : (
              <div className="h-64 flex items-center justify-center text-gray-500">
                Loading chart...
              </div>
            )}
          </div>
        </div>

        {/* Team Insights (if available) */}
        {teamId && teamInsights && (
          <div className="mt-6">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Team Insights</h2>
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Workload Distribution */}
              <div className="bg-white rounded-xl shadow-sm p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Workload Distribution</h3>
                <div className="space-y-3">
                  {teamInsights.workloadDistribution?.map((member: any) => (
                    <div key={member.userId} className="flex justify-between items-center">
                      <span className="text-sm text-gray-700">{member.userName}</span>
                      <div className="flex items-center gap-2">
                        <div className="w-24 bg-gray-200 rounded-full h-2">
                          <div 
                            className={`h-2 rounded-full ${
                              member.workloadScore > 80 ? 'bg-red-500' : 
                              member.workloadScore > 60 ? 'bg-yellow-500' : 'bg-green-500'
                            }`}
                            style={{ width: `${member.workloadScore}%` }}
                          />
                        </div>
                        <span className="text-sm text-gray-600">{member.workloadScore}%</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Team Health */}
              <div className="bg-white rounded-xl shadow-sm p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Team Health</h3>
                <div className="text-center">
                  <div className="text-4xl font-bold text-primary-600">
                    {teamInsights.teamHealth?.overall || 0}
                  </div>
                  <p className="text-gray-600 mt-2">Overall Score</p>
                  <div className="mt-4 space-y-2 text-left">
                    {Object.entries(teamInsights.teamHealth?.dimensions || {}).map(([key, value]) => (
                      <div key={key} className="flex justify-between text-sm">
                        <span className="text-gray-600 capitalize">{key}</span>
                        <span className="font-medium">{String(value)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* Delivery Prediction */}
              <div className="bg-white rounded-xl shadow-sm p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Delivery Prediction</h3>
                <div className="space-y-3">
                  <div>
                    <p className="text-sm text-gray-600">Predicted Completion</p>
                    <p className="text-lg font-semibold">
                      {new Date(teamInsights.predictedDelivery?.predictedCompletionDate).toLocaleDateString()}
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600">Confidence</p>
                    <div className="flex items-center gap-2">
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div 
                          className="bg-green-500 h-2 rounded-full"
                          style={{ width: `${(teamInsights.predictedDelivery?.confidence || 0) * 100}%` }}
                        />
                      </div>
                      <span className="text-sm font-medium">
                        {Math.round((teamInsights.predictedDelivery?.confidence || 0) * 100)}%
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Recommendations */}
        {productivityReport?.recommendations && productivityReport.recommendations.length > 0 && (
          <div className="mt-6">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Recommendations</h2>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {productivityReport.recommendations.map((rec: any) => (
                <RecommendationCard key={rec.id} recommendation={rec} />
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

// Sub-components
const MetricRow: React.FC<{
  label: string;
  value: string | number;
  trend?: string;
  positive?: boolean;
}> = ({ label, value, trend, positive }) => (
  <div className="flex justify-between items-center">
    <span className="text-gray-600 text-sm">{label}</span>
    <div className="flex items-center gap-2">
      <span className="font-semibold">{value}</span>
      {trend && (
        <span className={`text-xs ${positive ? 'text-green-600' : 'text-red-600'}`}>
          {trend}
        </span>
      )}
    </div>
  </div>
);

const BurndownChart: React.FC<{ data: any }> = ({ data }) => {
  // Simplified chart visualization
  return (
    <div className="h-64 relative">
      <svg className="w-full h-full">
        {/* Render chart lines here */}
        <text x="50%" y="50%" textAnchor="middle" className="fill-gray-400">
          Chart visualization would go here
        </text>
      </svg>
    </div>
  );
};

const VelocityChart: React.FC<{ data: any }> = ({ data }) => {
  // Simplified chart visualization
  return (
    <div className="h-64 relative">
      <svg className="w-full h-full">
        {/* Render chart bars here */}
        <text x="50%" y="50%" textAnchor="middle" className="fill-gray-400">
          Chart visualization would go here
        </text>
      </svg>
    </div>
  );
};

const RecommendationCard: React.FC<{ recommendation: any }> = ({ recommendation }) => {
  const getImpactColor = (impact: string) => {
    switch (impact) {
      case 'high': return 'border-red-200 bg-red-50';
      case 'medium': return 'border-yellow-200 bg-yellow-50';
      case 'low': return 'border-green-200 bg-green-50';
      default: return 'border-gray-200 bg-gray-50';
    }
  };

  const getTypeIcon = (type: string) => {
    switch (type) {
      case 'warning': return '⚠️';
      case 'optimization': return '⚡';
      case 'insight': return '💡';
      default: return '📌';
    }
  };

  return (
    <div className={`rounded-lg border-2 p-4 ${getImpactColor(recommendation.impact)}`}>
      <div className="flex items-start gap-3">
        <span className="text-2xl">{getTypeIcon(recommendation.type)}</span>
        <div className="flex-1">
          <h4 className="font-semibold text-gray-900">{recommendation.title}</h4>
          <p className="text-sm text-gray-600 mt-1">{recommendation.description}</p>
          {recommendation.actionItems && recommendation.actionItems.length > 0 && (
            <ul className="mt-3 space-y-1">
              {recommendation.actionItems.map((item: string, index: number) => (
                <li key={index} className="text-sm text-gray-700 flex items-start gap-2">
                  <span className="text-primary-600 mt-0.5">•</span>
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
};