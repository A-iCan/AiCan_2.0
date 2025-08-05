import React from 'react';
import { useSession } from 'next-auth/react';
import { TaskListView } from '@/components/task/TaskListView';
import { AuthGuard } from '@/components/auth/AuthGuard';
import { UserMenu } from '@/components/auth/UserMenu';

export default function Home() {
  const { data: session } = useSession();

  return (
    <AuthGuard>
      <div className="min-h-screen bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {/* Header */}
          <div className="mb-8">
            <div className="flex justify-between items-center">
              <div>
                <h1 className="text-4xl font-bold text-gray-900">TaskFlow</h1>
                <p className="text-lg text-gray-600 mt-2">
                  Manage your tasks efficiently with SOLID architecture
                </p>
              </div>
              <UserMenu />
            </div>
          </div>

          {/* Task List View */}
          {session?.user?.id && (
            <TaskListView userId={session.user.id} />
          )}
        </div>
      </div>
    </AuthGuard>
  );
}