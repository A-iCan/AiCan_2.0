/**
 * TaskFlow Web Application - Main Entry Point
 * 
 * This follows SOLID architecture principles:
 * - Single Responsibility: This page handles only the main route presentation
 * - Open/Closed: Extensible through component composition
 * - Liskov Substitution: Components are interchangeable via interfaces
 * - Interface Segregation: Clean component contracts
 * - Dependency Inversion: Depends on abstractions, not implementations
 */

import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'TaskFlow - SOLID Architecture Task Management',
  description: 'A Next.js application demonstrating clean architecture principles for task management',
}

/**
 * HomePage Component
 * 
 * Entry point for the TaskFlow application.
 * This is a placeholder that will be replaced with proper domain-driven components.
 */
export default function HomePage() {
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center justify-center p-8">
      <div className="max-w-4xl mx-auto text-center">
        <h1 className="text-4xl font-bold text-gray-900 mb-4">
          TaskFlow SOLID Architecture
        </h1>
        
        <p className="text-lg text-gray-600 mb-8">
          Clean Architecture Implementation with Next.js 14+
        </p>
        
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mt-12">
          {/* Domain Layer Preview */}
          <div className="bg-white p-6 rounded-lg shadow-md">
            <h3 className="text-xl font-semibold text-blue-700 mb-2">Domain Layer</h3>
            <p className="text-gray-600 text-sm">
              Core business logic and entities. Task, Project, and User domain models.
            </p>
            <div className="mt-3 text-xs text-gray-500">
              Location: <code>src/domain/</code>
            </div>
          </div>
          
          {/* Application Layer Preview */}
          <div className="bg-white p-6 rounded-lg shadow-md">
            <h3 className="text-xl font-semibold text-green-700 mb-2">Application Layer</h3>
            <p className="text-gray-600 text-sm">
              Use cases and application services. Task management workflows.
            </p>
            <div className="mt-3 text-xs text-gray-500">
              Location: <code>src/application/</code>
            </div>
          </div>
          
          {/* Infrastructure Layer Preview */}
          <div className="bg-white p-6 rounded-lg shadow-md">
            <h3 className="text-xl font-semibold text-purple-700 mb-2">Infrastructure</h3>
            <p className="text-gray-600 text-sm">
              External services, repositories, and data access implementations.
            </p>
            <div className="mt-3 text-xs text-gray-500">
              Location: <code>src/infrastructure/</code>
            </div>
          </div>
          
          {/* Presentation Layer Preview */}
          <div className="bg-white p-6 rounded-lg shadow-md">
            <h3 className="text-xl font-semibold text-red-700 mb-2">Presentation</h3>
            <p className="text-gray-600 text-sm">
              React components, stores, and UI logic following component patterns.
            </p>
            <div className="mt-3 text-xs text-gray-500">
              Location: <code>src/presentation/</code>
            </div>
          </div>
          
          {/* App Router Layer Preview */}
          <div className="bg-white p-6 rounded-lg shadow-md">
            <h3 className="text-xl font-semibold text-orange-700 mb-2">App Router</h3>
            <p className="text-gray-600 text-sm">
              Next.js 14+ App Router pages, layouts, and routing configuration.
            </p>
            <div className="mt-3 text-xs text-gray-500">
              Location: <code>src/app/</code>
            </div>
          </div>
          
          {/* Testing Preview */}
          <div className="bg-white p-6 rounded-lg shadow-md">
            <h3 className="text-xl font-semibold text-gray-700 mb-2">Testing</h3>
            <p className="text-gray-600 text-sm">
              Comprehensive test suite with Jest and React Testing Library.
            </p>
            <div className="mt-3 text-xs text-gray-500">
              Location: <code>__tests__/</code>
            </div>
          </div>
        </div>
        
        <div className="mt-12 p-4 bg-blue-50 rounded-lg">
          <p className="text-sm text-blue-800">
            🚧 This is a scaffolding setup. The actual features will be implemented 
            following clean architecture and SOLID principles.
          </p>
        </div>
      </div>
    </div>
  )
}
