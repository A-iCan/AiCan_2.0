import React, { useState } from 'react';
import { TaskListView } from '@/components/task/TaskListView';

export default function Home() {
  const [userId] = useState('user-1'); // In a real app, this would come from authentication

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="mb-8">
          <div className="text-center">
            <h1 className="text-4xl font-bold text-gray-900">TaskFlow</h1>
            <p className="text-lg text-gray-600 mt-2">
              Manage your tasks efficiently with SOLID architecture
            </p>
          </div>
        </div>

        {/* Task List View */}
        <TaskListView userId={userId} />
      </div>
    </div>
  );
}