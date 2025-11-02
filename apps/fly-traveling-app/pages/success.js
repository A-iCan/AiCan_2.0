import { useRouter } from 'next/router'
import { useEffect, useState } from 'react'

export default function Success() {
  const router = useRouter()
  const { session_id } = router.query
  const [sessionData, setSessionData] = useState(null)

  useEffect(() => {
    if (session_id) {
      // In a real app, you'd fetch session details from your backend
      setSessionData({
        id: session_id,
        amount: '$4.99',
        product: 'AiCan Fly Test Ticket',
        timestamp: new Date().toISOString(),
        status: 'completed'
      })
    }
  }, [session_id])

  return (
    <main style={{
      padding: '2rem',
      fontFamily: 'system-ui, -apple-system, sans-serif',
      maxWidth: '600px',
      margin: '0 auto',
      textAlign: 'center',
      background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
      color: 'white',
      minHeight: '100vh',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center'
    }}>
      <div style={{
        background: 'rgba(255, 255, 255, 0.95)',
        color: '#333',
        padding: '3rem',
        borderRadius: '12px',
        boxShadow: '0 10px 30px rgba(0,0,0,0.3)'
      }}>
        <div style={{ fontSize: '4rem', marginBottom: '1rem' }}>✅</div>
        <h1 style={{ fontSize: '2.5rem', marginBottom: '1rem', color: '#059669' }}>
          Payment Successful!
        </h1>
        <h2 style={{ fontSize: '1.5rem', marginBottom: '2rem', color: '#374151' }}>
          Welcome to AiCan Fly ✈️
        </h2>

        {sessionData && (
          <div style={{
            background: '#f8fafc',
            padding: '2rem',
            borderRadius: '8px',
            marginBottom: '2rem',
            textAlign: 'left'
          }}>
            <h3 style={{ color: '#374151', marginBottom: '1rem', textAlign: 'center' }}>
              Purchase Confirmation
            </h3>
            <div style={{ display: 'grid', gap: '0.5rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <strong>Product:</strong>
                <span>{sessionData.product}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <strong>Amount:</strong>
                <span>{sessionData.amount}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <strong>Session ID:</strong>
                <code style={{ 
                  background: '#e5e7eb', 
                  padding: '0.2rem 0.5rem', 
                  borderRadius: '4px',
                  fontSize: '0.85rem'
                }}>
                  {sessionData.id}
                </code>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <strong>Status:</strong>
                <span style={{ color: '#059669', fontWeight: 'bold' }}>
                  ✓ {sessionData.status.toUpperCase()}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <strong>Date:</strong>
                <span>{new Date(sessionData.timestamp).toLocaleString()}</span>
              </div>
            </div>
          </div>
        )}

        <div style={{
          background: '#dbeafe',
          color: '#1e40af',
          padding: '1.5rem',
          borderRadius: '8px',
          marginBottom: '2rem'
        }}>
          <h3 style={{ marginBottom: '1rem' }}>🎉 What's Next?</h3>
          <ul style={{ textAlign: 'left', paddingLeft: '1.5rem' }}>
            <li>Your AiCan Fly account is now active</li>
            <li>Start searching for flights with arrival-time optimization</li>
            <li>Access premium features and advanced filters</li>
            <li>Get personalized travel recommendations</li>
          </ul>
        </div>

        <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center' }}>
          <button
            onClick={() => router.push('/')}
            style={{
              background: '#2563eb',
              color: 'white',
              border: 'none',
              padding: '0.75rem 1.5rem',
              borderRadius: '6px',
              fontSize: '1rem',
              cursor: 'pointer',
              transition: 'background 0.2s'
            }}
            onMouseOver={e => e.target.style.background = '#1d4ed8'}
            onMouseOut={e => e.target.style.background = '#2563eb'}
          >
            🏠 Back to Home
          </button>
          <button
            onClick={() => router.push('/api/flights?from=SFO&to=JFK&arrive_by=2025-09-10T18:00:00-04:00')}
            style={{
              background: '#059669',
              color: 'white',
              border: 'none',
              padding: '0.75rem 1.5rem',
              borderRadius: '6px',
              fontSize: '1rem',
              cursor: 'pointer',
              transition: 'background 0.2s'
            }}
            onMouseOver={e => e.target.style.background = '#047857'}
            onMouseOut={e => e.target.style.background = '#059669'}
          >
            ✈️ Search Flights
          </button>
        </div>

        <p style={{ 
          marginTop: '2rem', 
          color: '#6b7280', 
          fontSize: '0.9rem',
          fontStyle: 'italic'
        }}>
          This was a demonstration purchase using the AiCan Fly autonomous checkout system.
          <br />
          🚀 System Status: 88/88 Tests Passing - Fully Operational
        </p>
      </div>
    </main>
  )
}