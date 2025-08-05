import React, { useState } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { TaskList } from '@/components/task/TaskList';
import { TaskForm } from '@/components/task/TaskForm';
import { TaskFilters } from '@/components/filters/TaskFilters';

// Create a client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000, // 5 minutes
      retry: 3,
    },
  },
});

export default function Home() {
  const [showForm, setShowForm] = useState(false);
  const [userId] = useState('user-1'); // In a real app, this would come from authentication

  return (
    <QueryClientProvider client={queryClient}>
      <div className="min-h-screen bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {/* Header */}
          <div className="mb-8">
            <div className="flex justify-between items-center">
              <div>
                <h1 className="text-3xl font-bold text-gray-900">TaskFlow</h1>
                <p className="text-gray-600 mt-1">Manage your tasks efficiently</p>
              </div>
              
              <button
                onClick={() => setShowForm(!showForm)}
                className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 transition-colors"
              >
                {showForm ? 'Cancel' : 'New Task'}
              </button>
            </div>
          </div>

          {/* New Task Form */}
          {showForm && (
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-8">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">Create New Task</h2>
              <TaskForm 
                userId={userId} 
                onClose={() => setShowForm(false)} 
              />
            </div>
          )}

          {/* Filters */}
          <div className="mb-6">
            <TaskFilters />
          </div>

          {/* Task List */}
          <TaskList userId={userId} />
        </div>
      </div>
    </QueryClientProvider>
  );
}