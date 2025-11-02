'use client';

import React, { useState, useEffect } from 'react';
import { Layers, Zap, Brain, Globe, ArrowRight, Activity, CheckCircle } from 'lucide-react';

interface S2Lane {
  id: number;
  name: string;
  description: string;
  specialty: string;
  status: 'active' | 'idle' | 'overloaded';
  agents: number;
  workload: number;
  accuracy: number;
  icon: React.ReactNode;
}

interface LaneMetrics {
  totalAgents: number;
  activeRequests: number;
  averageAccuracy: number;
  systemLoad: number;
}

export const S2LaneRouter: React.FC = () => {
  const [lanes] = useState<S2Lane[]>([
    {
      id: 1,
      name: 'Communication',
      description: 'Natural language processing and conversational AI',
      specialty: 'Chat interfaces, voice recognition, language understanding',
      status: 'active',
      agents: 8,
      workload: 75,
      accuracy: 94.2,
      icon: <Globe className="text-blue-500" size={24} />
    },
    {
      id: 2, 
      name: 'Collaboration',
      description: 'Multi-agent coordination and workflow management',
      specialty: 'Task orchestration, agent coordination, resource allocation',
      status: 'active',
      agents: 6,
      workload: 82,
      accuracy: 91.8,
      icon: <Layers className="text-green-500" size={24} />
    },
    {
      id: 3,
      name: 'Coordination',
      description: 'System-wide optimization and decision making',
      specialty: 'Strategic planning, system optimization, conflict resolution',
      status: 'active', 
      agents: 4,
      workload: 68,
      accuracy: 96.5,
      icon: <Brain className="text-purple-500" size={24} />
    },
    {
      id: 4,
      name: 'Synergy',
      description: 'Emergent intelligence and system-wide insights',
      specialty: 'Pattern recognition, emergent behaviors, holistic analysis',
      status: 'active',
      agents: 6,
      workload: 58,
      accuracy: 98.1,
      icon: <Zap className="text-yellow-500" size={24} />
    }
  ]);

  const [metrics, setMetrics] = useState<LaneMetrics>({
    totalAgents: 24,
    activeRequests: 142,
    averageAccuracy: 95.2,
    systemLoad: 71.3
  });

  const [selectedLane, setSelectedLane] = useState<number | null>(null);
  const [routingHistory, setRoutingHistory] = useState<Array<{
    timestamp: Date;
    request: string;
    lane: string;
    result: string;
  }>>([
    {
      timestamp: new Date(Date.now() - 120000),
      request: 'Book flight JFK to LAX',
      lane: 'Communication',
      result: 'Successfully parsed and routed to booking system'
    },
    {
      timestamp: new Date(Date.now() - 85000),
      request: 'Optimize flight search results',
      lane: 'Coordination',
      result: 'Applied ML ranking and user preference optimization'
    },
    {
      timestamp: new Date(Date.now() - 45000),
      request: 'Process payment and confirmation',
      lane: 'Collaboration',
      result: 'Coordinated Stripe integration with booking confirmation'
    }
  ]);

  // Simulate real-time system updates
  useEffect(() => {
    const interval = setInterval(() => {
      setMetrics(prev => ({
        ...prev,
        activeRequests: prev.activeRequests + Math.floor(Math.random() * 10 - 5),
        systemLoad: Math.max(0, Math.min(100, prev.systemLoad + (Math.random() * 10 - 5))),
        averageAccuracy: Math.max(90, Math.min(100, prev.averageAccuracy + (Math.random() * 2 - 1)))
      }));
    }, 5000);

    return () => clearInterval(interval);
  }, []);

  const routeRequest = async (request: string) => {
    // Simulate intelligent routing logic
    const routingLogic = {
      'chat': 1, // Communication
      'conversation': 1,
      'help': 1,
      'search': 2, // Collaboration  
      'book': 2,
      'payment': 2,
      'optimize': 3, // Coordination
      'recommend': 3,
      'analyze': 4, // Synergy
      'predict': 4,
      'insight': 4
    };

    const words = request.toLowerCase().split(' ');
    let targetLane = 1; // Default to Communication

    for (const word of words) {
      for (const [keyword, lane] of Object.entries(routingLogic)) {
        if (word.includes(keyword)) {
          targetLane = lane;
          break;
        }
      }
    }

    const lane = lanes.find(l => l.id === targetLane);
    const newEntry = {
      timestamp: new Date(),
      request: request,
      lane: lane?.name || 'Communication',
      result: `Routed to ${lane?.name} lane for specialized processing`
    };

    setRoutingHistory(prev => [newEntry, ...prev.slice(0, 9)]);
    setSelectedLane(targetLane);

    setTimeout(() => setSelectedLane(null), 3000);
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'active': return 'bg-green-100 text-green-800';
      case 'idle': return 'bg-gray-100 text-gray-800';
      case 'overloaded': return 'bg-red-100 text-red-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  const getWorkloadColor = (workload: number) => {
    if (workload >= 80) return 'bg-red-500';
    if (workload >= 60) return 'bg-yellow-500';
    return 'bg-green-500';
  };

  return (
    <div className="w-full bg-gradient-to-br from-slate-50 to-blue-50 p-6 rounded-2xl">
      {/* Header */}
      <div className="text-center mb-8">
        <div className="flex items-center justify-center gap-3 mb-4">
          <Layers className="text-blue-600" size={32} />
          <h2 className="text-3xl font-bold text-gray-900">S² Lane Routing System</h2>
        </div>
        <p className="text-lg text-gray-600 max-w-4xl mx-auto">
          Intelligent request routing across specialized AI lanes for optimal performance and accuracy
        </p>
      </div>

      {/* System Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <div className="bg-white p-4 rounded-lg shadow-sm">
          <div className="flex items-center gap-2 mb-2">
            <Activity size={20} className="text-blue-500" />
            <span className="text-sm font-medium text-gray-600">Total Agents</span>
          </div>
          <div className="text-2xl font-bold text-gray-900">{metrics.totalAgents}</div>
        </div>
        
        <div className="bg-white p-4 rounded-lg shadow-sm">
          <div className="flex items-center gap-2 mb-2">
            <Zap size={20} className="text-yellow-500" />
            <span className="text-sm font-medium text-gray-600">Active Requests</span>
          </div>
          <div className="text-2xl font-bold text-gray-900">{metrics.activeRequests}</div>
        </div>
        
        <div className="bg-white p-4 rounded-lg shadow-sm">
          <div className="flex items-center gap-2 mb-2">
            <CheckCircle size={20} className="text-green-500" />
            <span className="text-sm font-medium text-gray-600">Accuracy</span>
          </div>
          <div className="text-2xl font-bold text-gray-900">{metrics.averageAccuracy.toFixed(1)}%</div>
        </div>
        
        <div className="bg-white p-4 rounded-lg shadow-sm">
          <div className="flex items-center gap-2 mb-2">
            <Brain size={20} className="text-purple-500" />
            <span className="text-sm font-medium text-gray-600">System Load</span>
          </div>
          <div className="text-2xl font-bold text-gray-900">{metrics.systemLoad.toFixed(1)}%</div>
        </div>
      </div>

      {/* Lane Overview */}
      <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {lanes.map((lane) => (
          <div
            key={lane.id}
            className={`bg-white rounded-xl shadow-lg p-6 transition-all duration-300 ${
              selectedLane === lane.id ? 'ring-4 ring-blue-500 scale-105' : 'hover:shadow-xl'
            }`}
          >
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-3">
                {lane.icon}
                <div>
                  <h3 className="font-bold text-lg text-gray-900">Lane {lane.id}</h3>
                  <p className="text-sm text-gray-600">{lane.name}</p>
                </div>
              </div>
              <span className={`px-2 py-1 rounded-full text-xs font-medium ${getStatusColor(lane.status)}`}>
                {lane.status}
              </span>
            </div>
            
            <p className="text-sm text-gray-700 mb-4">{lane.description}</p>
            
            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-sm text-gray-600">Agents:</span>
                <span className="font-medium">{lane.agents}</span>
              </div>
              
              <div className="flex justify-between items-center">
                <span className="text-sm text-gray-600">Workload:</span>
                <div className="flex items-center gap-2">
                  <div className="w-16 bg-gray-200 rounded-full h-2">
                    <div
                      className={`h-2 rounded-full transition-all ${getWorkloadColor(lane.workload)}`}
                      style={{ width: `${lane.workload}%` }}
                    />
                  </div>
                  <span className="text-sm font-medium">{lane.workload}%</span>
                </div>
              </div>
              
              <div className="flex justify-between items-center">
                <span className="text-sm text-gray-600">Accuracy:</span>
                <span className="font-medium text-green-600">{lane.accuracy}%</span>
              </div>
            </div>

            <div className="mt-4 pt-3 border-t border-gray-100">
              <p className="text-xs text-gray-500">{lane.specialty}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Test Routing Interface */}
      <div className="bg-white rounded-xl shadow-lg p-6 mb-8">
        <h3 className="text-xl font-bold text-gray-900 mb-4">Test Request Routing</h3>
        <div className="flex gap-4">
          <input
            type="text"
            placeholder="Enter a request to see lane routing in action..."
            className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            onKeyPress={(e) => {
              if (e.key === 'Enter') {
                const input = e.target as HTMLInputElement;
                routeRequest(input.value);
                input.value = '';
              }
            }}
          />
          <button
            onClick={() => {
              const testRequests = [
                'Help me find a flight to Paris',
                'Optimize my search results',
                'Process payment for booking',
                'Analyze travel patterns'
              ];
              const randomRequest = testRequests[Math.floor(Math.random() * testRequests.length)];
              routeRequest(randomRequest);
            }}
            className="px-6 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors"
          >
            Test Route
          </button>
        </div>
      </div>

      {/* Routing History */}
      <div className="bg-white rounded-xl shadow-lg p-6">
        <h3 className="text-xl font-bold text-gray-900 mb-4">Recent Routing Activity</h3>
        <div className="space-y-4">
          {routingHistory.map((entry, index) => (
            <div key={index} className="flex items-center gap-4 p-3 bg-gray-50 rounded-lg">
              <div className="text-xs text-gray-500 min-w-[60px]">
                {entry.timestamp.toLocaleTimeString()}
              </div>
              <ArrowRight size={16} className="text-gray-400" />
              <div className="flex-1">
                <div className="font-medium text-sm text-gray-900">{entry.request}</div>
                <div className="text-xs text-gray-600">→ {entry.lane} Lane</div>
              </div>
              <div className="text-xs text-green-600 bg-green-50 px-2 py-1 rounded">
                {entry.result}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default S2LaneRouter;