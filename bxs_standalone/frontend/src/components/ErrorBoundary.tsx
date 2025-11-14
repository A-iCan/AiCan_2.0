import React from 'react';

type Props = { children: React.ReactNode };
type State = { hasError: boolean; error: Error | null };

export class ErrorBoundary extends React.Component<Props, State> {
  // Use modern class property for state
  state: State = { hasError: false, error: null };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, info: React.ErrorInfo) {
    console.error("ErrorBoundary caught an error:", error, info);
    // Optional: send to telemetry service
    try {
      fetch('/api/telemetry', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          event: 'react_error', 
          props: { 
            error: String(error), 
            info: info.componentStack 
          } 
        })
      }).catch((fetchError: unknown) => {
        // Rule 1 Compliance: Log telemetry failures but don't swallow
        console.warn('Failed to send telemetry:', fetchError instanceof Error ? fetchError.message : String(fetchError));
      });
    } catch (telemetryError: unknown) {
      // Rule 1 Compliance: Log telemetry setup failures but don't swallow
      console.warn('Telemetry setup failed:', telemetryError instanceof Error ? telemetryError.message : String(telemetryError));
    }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div role="alert" className="p-4 rounded-xl bg-red-50 text-red-800">
          <h3 className="font-bold">Something went wrong.</h3>
          <p>{this.state.error?.message || "An unknown error occurred."}</p>
          <button 
            onClick={() => this.setState({ hasError: false, error: null })}
            className="mt-2 px-3 py-1 bg-red-600 text-white rounded"
          >
            Try again
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

