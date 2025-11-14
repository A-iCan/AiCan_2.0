'use client';

import React, { useState, useEffect } from 'react';
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

interface Subscription {
  customer_id: string;
  email: string;
  tier: string;
  status: string;
  created_at: string;
  usage: {
    api_calls: number;
    concurrent_tasks: number;
  };
  quota: {
    monthly_api_calls: number;
    concurrent_tasks: number;
    support_level: string;
    features: string[];
    price_monthly: number;
  };
}

interface UsageMetric {
  timestamp: string;
  api_calls: number;
  concurrent_tasks: number;
}

const TIERS = [
  {
    name: 'Free',
    price: '$0',
    api_calls: 100,
    concurrent: 1,
    features: ['Basic webhook processing', 'Community support'],
    recommended: false,
  },
  {
    name: 'Basic',
    price: '$29',
    api_calls: 1000,
    concurrent: 5,
    features: ['Webhook processing', 'Email notifications', 'API access'],
    recommended: false,
  },
  {
    name: 'Professional',
    price: '$99',
    api_calls: 10000,
    concurrent: 20,
    features: [
      'Webhook processing',
      'Priority support',
      'Custom integrations',
      'Advanced analytics',
    ],
    recommended: true,
  },
  {
    name: 'Enterprise',
    price: '$999',
    api_calls: 100000,
    concurrent: 100,
    features: [
      'Unlimited webhooks',
      'Dedicated support',
      'SLA guarantee',
      'Custom features',
    ],
    recommended: false,
  },
];

// Mock usage data - would come from API
const MOCK_USAGE_DATA: UsageMetric[] = [
  { timestamp: '2025-11-01', api_calls: 120, concurrent_tasks: 3 },
  { timestamp: '2025-11-02', api_calls: 250, concurrent_tasks: 5 },
  { timestamp: '2025-11-03', api_calls: 180, concurrent_tasks: 2 },
  { timestamp: '2025-11-04', api_calls: 420, concurrent_tasks: 8 },
  { timestamp: '2025-11-05', api_calls: 350, concurrent_tasks: 6 },
];

// Mock billing history
const MOCK_BILLING_HISTORY = [
  {
    id: 'inv-001',
    date: '2025-10-01',
    amount: '$29.00',
    status: 'Paid',
    tier: 'Basic',
  },
  {
    id: 'inv-002',
    date: '2025-11-01',
    amount: '$29.00',
    status: 'Paid',
    tier: 'Basic',
  },
];

export default function CustomerPortal() {
  const [subscription, setSubscription] = useState<Subscription | null>(null);
  const [usageData, setUsageData] = useState<UsageMetric[]>(MOCK_USAGE_DATA);
  const [activeTab, setActiveTab] = useState<'dashboard' | 'billing' | 'upgrade'>('dashboard');
  const [isLoading, setIsLoading] = useState(true);

  // Load subscription data
  useEffect(() => {
    const loadSubscription = async () => {
      // Mock API call - would fetch from real API
      const mockSubscription: Subscription = {
        customer_id: 'cust-12345',
        email: 'user@example.com',
        tier: 'basic',
        status: 'active',
        created_at: '2025-09-01T10:00:00Z',
        usage: {
          api_calls: 1320,
          concurrent_tasks: 24,
        },
        quota: {
          monthly_api_calls: 1000,
          concurrent_tasks: 5,
          support_level: 'basic',
          features: [
            'Webhook processing',
            'Basic support',
            'Email notifications',
            'API access',
          ],
          price_monthly: 29,
        },
      };

      setSubscription(mockSubscription);
      setIsLoading(false);
    };

    loadSubscription();
  }, []);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-gray-50">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  if (!subscription) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-gray-50">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-gray-900">Subscription Not Found</h1>
          <p className="text-gray-600 mt-2">Please log in to view your subscription</p>
        </div>
      </div>
    );
  }

  const usagePercentage = (subscription.usage.api_calls / subscription.quota.monthly_api_calls) * 100;
  const concurrentPercentage = (subscription.usage.concurrent_tasks / subscription.quota.concurrent_tasks) * 100;

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex justify-between items-center">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Customer Portal</h1>
              <p className="text-gray-600 mt-1">{subscription.email}</p>
            </div>
            <div className="text-right">
              <div className="inline-block bg-indigo-100 text-indigo-800 px-3 py-1 rounded-full text-sm font-semibold">
                {subscription.tier.charAt(0).toUpperCase() + subscription.tier.slice(1)} Plan
              </div>
              <div className="text-sm text-gray-600 mt-2">
                {subscription.status === 'active' ? (
                  <span className="text-green-600 font-semibold">✓ Active</span>
                ) : (
                  <span className="text-red-600 font-semibold">⚠ {subscription.status}</span>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mt-6">
        <div className="flex space-x-8 border-b border-gray-200">
          <button
            onClick={() => setActiveTab('dashboard')}
            className={`py-2 px-1 border-b-2 font-medium text-sm ${
              activeTab === 'dashboard'
                ? 'border-indigo-500 text-indigo-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
          >
            Dashboard
          </button>
          <button
            onClick={() => setActiveTab('billing')}
            className={`py-2 px-1 border-b-2 font-medium text-sm ${
              activeTab === 'billing'
                ? 'border-indigo-500 text-indigo-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
          >
            Billing & History
          </button>
          <button
            onClick={() => setActiveTab('upgrade')}
            className={`py-2 px-1 border-b-2 font-medium text-sm ${
              activeTab === 'upgrade'
                ? 'border-indigo-500 text-indigo-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
          >
            Plans
          </button>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {activeTab === 'dashboard' && (
          <div className="space-y-6">
            {/* Usage Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* API Calls Card */}
              <div className="bg-white rounded-lg shadow p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">API Call Usage</h3>
                <div className="space-y-4">
                  <div>
                    <div className="flex justify-between text-sm font-medium mb-2">
                      <span className="text-gray-700">
                        {subscription.usage.api_calls} / {subscription.quota.monthly_api_calls}
                      </span>
                      <span className="text-gray-600">{usagePercentage.toFixed(1)}%</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-3">
                      <div
                        className={`h-3 rounded-full transition-all ${
                          usagePercentage > 90
                            ? 'bg-red-500'
                            : usagePercentage > 70
                              ? 'bg-yellow-500'
                              : 'bg-green-500'
                        }`}
                        style={{ width: `${Math.min(usagePercentage, 100)}%` }}
                      />
                    </div>
                  </div>
                  <p className="text-sm text-gray-600">
                    {subscription.quota.monthly_api_calls - subscription.usage.api_calls} calls remaining this month
                  </p>
                </div>
              </div>

              {/* Concurrent Tasks Card */}
              <div className="bg-white rounded-lg shadow p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Concurrent Tasks</h3>
                <div className="space-y-4">
                  <div>
                    <div className="flex justify-between text-sm font-medium mb-2">
                      <span className="text-gray-700">
                        {subscription.usage.concurrent_tasks} / {subscription.quota.concurrent_tasks}
                      </span>
                      <span className="text-gray-600">{concurrentPercentage.toFixed(1)}%</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-3">
                      <div
                        className={`h-3 rounded-full transition-all ${
                          concurrentPercentage > 90
                            ? 'bg-red-500'
                            : concurrentPercentage > 70
                              ? 'bg-yellow-500'
                              : 'bg-green-500'
                        }`}
                        style={{ width: `${Math.min(concurrentPercentage, 100)}%` }}
                      />
                    </div>
                  </div>
                  <p className="text-sm text-gray-600">
                    {subscription.quota.concurrent_tasks - subscription.usage.concurrent_tasks} slots available
                  </p>
                </div>
              </div>
            </div>

            {/* Usage Chart */}
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Usage Over Time</h3>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={usageData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="timestamp" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="api_calls" stroke="#4f46e5" />
                  <Line type="monotone" dataKey="concurrent_tasks" stroke="#06b6d4" />
                </LineChart>
              </ResponsiveContainer>
            </div>

            {/* Plan Features */}
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Your Features</h3>
              <ul className="space-y-2">
                {subscription.quota.features.map((feature, idx) => (
                  <li key={idx} className="flex items-center text-gray-700">
                    <span className="h-2 w-2 bg-indigo-600 rounded-full mr-3"></span>
                    {feature}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}

        {activeTab === 'billing' && (
          <div className="space-y-6">
            {/* Current Billing */}
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Current Plan</h3>
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <p className="text-sm text-gray-600">Monthly Cost</p>
                  <p className="text-2xl font-bold text-gray-900">${subscription.quota.price_monthly}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-600">Billing Cycle</p>
                  <p className="text-lg font-semibold text-gray-900">Monthly</p>
                </div>
                <div>
                  <p className="text-sm text-gray-600">Next Billing</p>
                  <p className="text-lg font-semibold text-gray-900">Dec 1, 2025</p>
                </div>
              </div>
            </div>

            {/* Billing History */}
            <div className="bg-white rounded-lg shadow overflow-hidden">
              <div className="p-6 border-b border-gray-200">
                <h3 className="text-lg font-semibold text-gray-900">Billing History</h3>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead className="bg-gray-50 border-b border-gray-200">
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Invoice</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Date</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Amount</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Plan</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Status</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200">
                    {MOCK_BILLING_HISTORY.map((invoice) => (
                      <tr key={invoice.id}>
                        <td className="px-6 py-4 text-sm font-medium text-gray-900">{invoice.id}</td>
                        <td className="px-6 py-4 text-sm text-gray-600">{invoice.date}</td>
                        <td className="px-6 py-4 text-sm font-semibold text-gray-900">{invoice.amount}</td>
                        <td className="px-6 py-4 text-sm text-gray-600">{invoice.tier}</td>
                        <td className="px-6 py-4 text-sm">
                          <span className="inline-block bg-green-100 text-green-800 px-2 py-1 rounded text-xs font-semibold">
                            {invoice.status}
                          </span>
                        </td>
                        <td className="px-6 py-4 text-sm">
                          <a href="#" className="text-indigo-600 hover:text-indigo-700">
                            Download
                          </a>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'upgrade' && (
          <div>
            <h2 className="text-2xl font-bold text-gray-900 mb-8">Choose Your Plan</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              {TIERS.map((tier) => (
                <div
                  key={tier.name}
                  className={`rounded-lg shadow overflow-hidden transition-all ${
                    tier.recommended ? 'ring-2 ring-indigo-600 lg:scale-105' : ''
                  }`}
                >
                  <div className={`${tier.recommended ? 'bg-indigo-600' : 'bg-gray-50'} px-6 py-4`}>
                    <h3 className={`text-lg font-semibold ${tier.recommended ? 'text-white' : 'text-gray-900'}`}>
                      {tier.name}
                    </h3>
                    <p className={`text-3xl font-bold mt-2 ${tier.recommended ? 'text-white' : 'text-gray-900'}`}>
                      {tier.price}
                    </p>
                    <p className={`text-sm ${tier.recommended ? 'text-indigo-100' : 'text-gray-600'}`}>/month</p>
                  </div>

                  <div className="px-6 py-6 bg-white">
                    <div className="space-y-4 mb-6">
                      <div>
                        <p className="text-sm font-semibold text-gray-900">{tier.api_calls.toLocaleString()} API Calls</p>
                      </div>
                      <div>
                        <p className="text-sm font-semibold text-gray-900">{tier.concurrent} Concurrent Tasks</p>
                      </div>
                      <ul className="space-y-2">
                        {tier.features.map((feature, idx) => (
                          <li key={idx} className="text-sm text-gray-600 flex items-start">
                            <span className="text-indigo-600 mr-2">✓</span>
                            {feature}
                          </li>
                        ))}
                      </ul>
                    </div>

                    <button
                      className={`w-full py-2 px-4 rounded-lg font-semibold transition-colors ${
                        subscription.tier === tier.name.toLowerCase()
                          ? 'bg-gray-200 text-gray-700 cursor-default'
                          : tier.recommended
                            ? 'bg-indigo-600 text-white hover:bg-indigo-700'
                            : 'bg-gray-100 text-gray-900 hover:bg-gray-200'
                      }`}
                      disabled={subscription.tier === tier.name.toLowerCase()}
                    >
                      {subscription.tier === tier.name.toLowerCase() ? 'Current Plan' : 'Upgrade'}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
