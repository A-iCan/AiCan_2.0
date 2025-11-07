import React, { Component, ErrorInfo, ReactNode } from 'react';

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
  errorInfo: ErrorInfo | null;
}

class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = {
      hasError: false,
      error: null,
      errorInfo: null
    };
  }

  static getDerivedStateFromError(error: Error): State {
    return {
      hasError: true,
      error,
      errorInfo: null
    };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('ErrorBoundary caught an error:', error, errorInfo);
    this.setState({
      error,
      errorInfo
    });
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-royal-blue flex items-center justify-center p-4">
          <div className="max-w-2xl w-full bg-navy-blue rounded-lg shadow-xl p-8 border border-gold-accent">
            <div className="text-center mb-6">
              <h1 className="text-4xl font-bold text-gold-accent mb-2">⚠️ Application Error</h1>
              <p className="text-light-slate text-lg">
                The Binh Xap Sam application encountered an error.
              </p>
            </div>

            <div className="bg-royal-blue rounded-lg p-6 mb-6">
              <h2 className="text-xl font-semibold text-gold-accent mb-3">Error Details:</h2>
              <p className="text-white-smoke font-mono text-sm break-words mb-4">
                {this.state.error?.toString()}
              </p>

              {this.state.errorInfo && (
                <details className="mt-4">
                  <summary className="text-light-slate cursor-pointer hover:text-gold-accent transition-colors">
                    View Stack Trace
                  </summary>
                  <pre className="mt-2 text-xs text-white-smoke overflow-auto max-h-64 p-4 bg-gray-900 rounded">
                    {this.state.errorInfo.componentStack}
                  </pre>
                </details>
              )}
            </div>

            <div className="space-y-4">
              <h3 className="text-lg font-semibold text-gold-accent">Possible Solutions:</h3>
              <ul className="list-disc list-inside text-light-slate space-y-2">
                <li>Check your internet connection</li>
                <li>Clear browser cache and reload the page</li>
                <li>Ensure environment variables are configured correctly</li>
                <li>Try accessing the application from a different browser</li>
              </ul>
            </div>

            <div className="mt-8 flex justify-center space-x-4">
              <button
                onClick={() => window.location.reload()}
                className="px-6 py-3 bg-gold-accent text-royal-blue font-semibold rounded-lg hover:bg-yellow-400 transition-colors"
              >
                Reload Application
              </button>
              <a
                href="https://github.com/A-iCan/AiCan_2.0/issues"
                target="_blank"
                rel="noopener noreferrer"
                className="px-6 py-3 bg-navy-blue text-gold-accent font-semibold rounded-lg border-2 border-gold-accent hover:bg-royal-blue transition-colors"
              >
                Report Issue
              </a>
            </div>

            <div className="mt-6 text-center text-sm text-light-slate">
              <p>If this problem persists, please contact support.</p>
              <p className="mt-2 font-mono text-xs">
                Error ID: {Date.now()}
              </p>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

export default ErrorBoundary;
