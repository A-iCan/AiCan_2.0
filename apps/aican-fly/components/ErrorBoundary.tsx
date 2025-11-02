'use client'

import React, { Component, ErrorInfo, ReactNode } from 'react'
import { ErrorHandlingFactory } from '../lib/error-handling/ErrorHandler'

interface Props {
  children: ReactNode
  fallback?: ReactNode
}

interface State {
  hasError: boolean
  error?: Error
}

// React Error Boundary with comprehensive error handling
export default class ErrorBoundary extends Component<Props, State> {
  private errorHandler = ErrorHandlingFactory.createDevelopmentHandler()

  public state: State = {
    hasError: false
  }

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    // Handle and log the error using our error handling system
    const structuredError = this.errorHandler.handler.handleError(error, {
      componentStack: errorInfo.componentStack,
      errorBoundary: 'React ErrorBoundary',
      timestamp: new Date().toISOString()
    })

    this.errorHandler.logger.logError(structuredError)
  }

  public render() {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback
      }

      return (
        <div className="min-h-screen bg-gray-50 flex flex-col items-center justify-center p-4">
          <div className="max-w-md mx-auto text-center">
            <div className="text-6xl mb-4">😵</div>
            <h1 className="text-2xl font-bold text-gray-900 mb-2">
              Oops! Something went wrong
            </h1>
            <p className="text-gray-600 mb-6">
              We're sorry, but something unexpected happened. Our team has been notified.
            </p>
            <div className="space-y-2">
              <button
                className="w-full bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors"
                onClick={() => window.location.reload()}
              >
                Reload Page
              </button>
              <button
                className="w-full bg-gray-200 text-gray-800 px-4 py-2 rounded-lg hover:bg-gray-300 transition-colors"
                onClick={() => window.history.back()}
              >
                Go Back
              </button>
            </div>
            {process.env.NODE_ENV === 'development' && this.state.error && (
              <details className="mt-4 text-left bg-gray-100 p-4 rounded-lg">
                <summary className="cursor-pointer font-semibold">
                  Debug Info (Development)
                </summary>
                <pre className="mt-2 text-sm text-red-600 whitespace-pre-wrap">
                  {this.state.error.stack}
                </pre>
              </details>
            )}
          </div>
        </div>
      )
    }

    return this.props.children
  }
}