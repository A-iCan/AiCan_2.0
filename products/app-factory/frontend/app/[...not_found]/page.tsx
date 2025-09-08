'use client'

import React, { useMemo } from 'react'
import Link from 'next/link'
import { AlertTriangle, Home, Search, ArrowLeft, Route, Database, Zap } from 'lucide-react'

interface DynamicNotFoundProps {
  params: {
    not_found: string[]
  }
}

interface PathAnalysis {
  segments: string[]
  depth: number
  potentialRoute: string
  suggestedRedirects: { path: string; label: string }[]
  category: 'api' | 'page' | 'asset' | 'unknown'
}

export default function DynamicNotFound({ params }: DynamicNotFoundProps) {
  const pathAnalysis: PathAnalysis = useMemo(() => {
    const segments = params.not_found || []
    const depth = segments.length
    const potentialRoute = `/${segments.join('/')}`
    
    let category: PathAnalysis['category'] = 'unknown'
    let suggestedRedirects: PathAnalysis['suggestedRedirects'] = []

    // Analyze path pattern to categorize and suggest alternatives
    if (segments[0] === 'api') {
      category = 'api'
      suggestedRedirects = [
        { path: '/api/health', label: 'API Health Check' },
        { path: '/api/status', label: 'System Status' },
        { path: '/', label: 'Home' }
      ]
    } else if (segments.some(s => s.includes('.'))) {
      category = 'asset'
      suggestedRedirects = [
        { path: '/', label: 'Home' },
        { path: '/chat', label: 'Start Building' }
      ]
    } else {
      category = 'page'
      suggestedRedirects = [
        { path: '/', label: 'Home Dashboard' },
        { path: '/chat', label: 'AI Chat Interface' }
      ]
      
      // Add contextual suggestions based on path segments
      if (segments.some(s => ['admin', 'dashboard', 'panel'].includes(s.toLowerCase()))) {
        suggestedRedirects.unshift({ path: '/', label: 'Main Dashboard' })
      }
      if (segments.some(s => ['api', 'docs', 'swagger'].includes(s.toLowerCase()))) {
        suggestedRedirects.unshift({ path: '/api/health', label: 'API Documentation' })
      }
    }

    return {
      segments,
      depth,
      potentialRoute,
      suggestedRedirects,
      category
    }
  }, [params.not_found])

  const getCategoryIcon = () => {
    switch (pathAnalysis.category) {
      case 'api':
        return <Database className="h-8 w-8 text-blue-600" />
      case 'page':
        return <Route className="h-8 w-8 text-green-600" />
      case 'asset':
        return <Zap className="h-8 w-8 text-purple-600" />
      default:
        return <AlertTriangle className="h-8 w-8 text-yellow-600" />
    }
  }

  const getCategoryColor = () => {
    switch (pathAnalysis.category) {
      case 'api':
        return 'bg-blue-100'
      case 'page':
        return 'bg-green-100'
      case 'asset':
        return 'bg-purple-100'
      default:
        return 'bg-yellow-100'
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center px-4 sm:px-6 lg:px-8">
      <div className="max-w-2xl w-full space-y-8">
        {/* Header */}
        <div className="text-center">
          <div className={`mx-auto h-24 w-24 ${getCategoryColor()} rounded-full flex items-center justify-center mb-6`}>
            {getCategoryIcon()}
          </div>
          
          <h1 className="text-6xl font-bold text-gray-900 mb-4">404</h1>
          <h2 className="text-2xl font-semibold text-gray-700 mb-2">
            Dynamic Route Not Found
          </h2>
          <p className="text-gray-600 mb-4">
            The requested path doesn't exist in our AiCan Fly system.
          </p>
        </div>

        {/* Path Analysis */}
        <div className="bg-white rounded-xl p-6 shadow-lg">
          <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
            <Route className="mr-2 h-5 w-5" />
            Path Analysis
          </h3>
          
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="bg-gray-50 rounded-lg p-4">
                <div className="text-sm font-medium text-gray-500">Requested Path</div>
                <div className="font-mono text-sm text-gray-900 break-all">
                  {pathAnalysis.potentialRoute}
                </div>
              </div>
              
              <div className="bg-gray-50 rounded-lg p-4">
                <div className="text-sm font-medium text-gray-500">Category</div>
                <div className="capitalize text-sm font-semibold text-gray-900">
                  {pathAnalysis.category}
                </div>
              </div>
            </div>

            {pathAnalysis.segments.length > 0 && (
              <div className="bg-gray-50 rounded-lg p-4">
                <div className="text-sm font-medium text-gray-500 mb-2">
                  Path Segments ({pathAnalysis.depth})
                </div>
                <div className="flex flex-wrap gap-2">
                  {pathAnalysis.segments.map((segment, index) => (
                    <span
                      key={index}
                      className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800"
                    >
                      {index + 1}: {segment}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Suggested Actions */}
        <div className="bg-white rounded-xl p-6 shadow-lg">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">
            Suggested Actions
          </h3>
          
          <div className="space-y-3">
            {pathAnalysis.suggestedRedirects.map((redirect, index) => (
              <Link
                key={index}
                href={redirect.path}
                className="block w-full bg-gray-50 hover:bg-gray-100 text-left px-4 py-3 rounded-lg transition-colors duration-200"
              >
                <div className="font-medium text-gray-900">{redirect.label}</div>
                <div className="text-sm text-gray-600 font-mono">{redirect.path}</div>
              </Link>
            ))}
          </div>
        </div>

        {/* Action Buttons */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Link
            href="/"
            className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-lg font-semibold flex items-center justify-center transition-colors duration-200"
          >
            <Home className="mr-2 h-5 w-5" />
            Home
          </Link>
          
          <Link
            href="/chat"
            className="bg-green-600 hover:bg-green-700 text-white px-6 py-3 rounded-lg font-semibold flex items-center justify-center transition-colors duration-200"
          >
            <Search className="mr-2 h-5 w-5" />
            Start Building
          </Link>
          
          <button
            onClick={() => window.history.back()}
            className="bg-gray-100 hover:bg-gray-200 text-gray-700 px-6 py-3 rounded-lg font-semibold flex items-center justify-center transition-colors duration-200"
          >
            <ArrowLeft className="mr-2 h-5 w-5" />
            Go Back
          </button>
        </div>

        {/* System Status */}
        <div className="bg-white rounded-xl p-6 shadow-lg">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-gray-900">
              System Status
            </h3>
            <div className="flex items-center">
              <div className="w-3 h-3 bg-green-400 rounded-full mr-2"></div>
              <span className="text-green-700 font-medium">Operational</span>
            </div>
          </div>
          
          <div className="mt-4 text-sm text-gray-600">
            All AiCan Fly enterprise systems are running normally. If you believe this path should exist, please contact support.
          </div>
        </div>

        {/* Enterprise Footer */}
        <div className="text-center text-xs text-gray-500 pt-4">
          AiCan Fly - Enterprise Golden Path System with Dynamic Route Analysis
        </div>
      </div>
    </div>
  )
}