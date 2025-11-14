// producer-console/pages/dashboard.tsx
// Real-time revenue dashboard with Recharts visualization
// Polls API every 5 minutes for live data

'use client';

import React, { useState, useEffect } from 'react';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';

interface DailyRevenue {
  date: string;
  revenue: number;
  transaction_count: number;
  avg_transaction: number;
}

interface DashboardMetrics {
  total_revenue: number;
  total_transactions: number;
  average_transaction: number;
  daily_data: DailyRevenue[];
  period: string;
  last_updated: string;
}

export default function Dashboard() {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastPolled, setLastPolled] = useState<Date | null>(null);

  // Fetch revenue data from API
  const fetchMetrics = async () => {
    try {
      setError(null);
      const response = await fetch('/api/revenue/daily-summary?days=30');

      if (!response.ok) {
        throw new Error(`API error: ${response.statusCode}`);
      }

      const data: DashboardMetrics = await response.json();
      setMetrics(data);
      setLastPolled(new Date());
    } catch (err) {
      console.error('Error fetching metrics:', err);
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  };

  // Initial load
  useEffect(() => {
    fetchMetrics();
  }, []);

  // Poll API every 5 minutes (300000ms)
  useEffect(() => {
    const pollInterval = setInterval(() => {
      fetchMetrics();
    }, 300000);

    return () => clearInterval(pollInterval);
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-gray-600">
          Loading dashboard...
        </div>
      </div>
    );
  }

  if (error || !metrics) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-red-600">
          Error loading dashboard: {error || 'No data'}
        </div>
      </div>
    );
  }

  // Format currency
  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
    }).format(value);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-gray-900 mb-2">
            Revenue Dashboard
          </h1>
          <p className="text-gray-600">
            Real-time monetization metrics ({metrics.period})
          </p>
          <p className="text-sm text-gray-500 mt-2">
            Last updated: {new Date(metrics.last_updated).toLocaleTimeString()}
            {lastPolled && ` | Polled at: ${lastPolled.toLocaleTimeString()}`}
          </p>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          {/* Total Revenue */}
          <div className="bg-white rounded-lg shadow p-6 border-l-4 border-blue-500">
            <div className="text-sm text-gray-600 mb-1">Total Revenue</div>
            <div className="text-3xl font-bold text-gray-900">
              {formatCurrency(metrics.total_revenue)}
            </div>
            <div className="text-xs text-gray-500 mt-2">
              {metrics.period}
            </div>
          </div>

          {/* Transaction Count */}
          <div className="bg-white rounded-lg shadow p-6 border-l-4 border-green-500">
            <div className="text-sm text-gray-600 mb-1">Transactions</div>
            <div className="text-3xl font-bold text-gray-900">
              {metrics.total_transactions.toLocaleString()}
            </div>
            <div className="text-xs text-gray-500 mt-2">
              {(metrics.total_transactions / Math.max(1, metrics.daily_data.length)).toFixed(0)} per day avg
            </div>
          </div>

          {/* Average Transaction */}
          <div className="bg-white rounded-lg shadow p-6 border-l-4 border-purple-500">
            <div className="text-sm text-gray-600 mb-1">Avg Transaction</div>
            <div className="text-3xl font-bold text-gray-900">
              {formatCurrency(metrics.average_transaction)}
            </div>
            <div className="text-xs text-gray-500 mt-2">
              Per customer
            </div>
          </div>
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Revenue Trend Line Chart */}
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">
              Revenue Trend
            </h2>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart
                data={metrics.daily_data}
                margin={{ top: 5, right: 30, left: 0, bottom: 5 }}
              >
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip
                  formatter={(value) => formatCurrency(value as number)}
                  labelFormatter={(label) => `Date: ${label}`}
                />
                <Line
                  type="monotone"
                  dataKey="revenue"
                  stroke="#3b82f6"
                  strokeWidth={2}
                  dot={{ fill: '#3b82f6', r: 4 }}
                  activeDot={{ r: 6 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* Transaction Count Bar Chart */}
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">
              Transactions per Day
            </h2>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart
                data={metrics.daily_data}
                margin={{ top: 5, right: 30, left: 0, bottom: 5 }}
              >
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip
                  formatter={(value) => value}
                  labelFormatter={(label) => `Date: ${label}`}
                />
                <Bar
                  dataKey="transaction_count"
                  fill="#10b981"
                  name="Transactions"
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Manual Refresh Button */}
        <div className="mt-8 flex justify-center">
          <button
            onClick={fetchMetrics}
            className="px-6 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors"
          >
            Refresh Data
          </button>
        </div>
      </div>
    </div>
  );
}
