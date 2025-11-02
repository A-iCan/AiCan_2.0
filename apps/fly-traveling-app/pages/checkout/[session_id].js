import { useRouter } from 'next/router'
import { useEffect, useState } from 'react'

export default function CheckoutPage() {
  const router = useRouter()
  const { session_id } = router.query
  const [processing, setProcessing] = useState(false)
  const [countdown, setCountdown] = useState(5)

  useEffect(() => {
    if (session_id) {
      // Simulate payment processing
      setProcessing(true)
      
      const timer = setInterval(() => {
        setCountdown((prev) => {
          if (prev <= 1) {
            clearInterval(timer)
            // Redirect to success page
            router.push(`/success?session_id=${session_id}`)
            return 0
          }
          return prev - 1
        })
      }, 1000)

      return () => clearInterval(timer)
    }
  }, [session_id, router])

  return (
    <main style={{
      padding: '2rem',
      fontFamily: 'system-ui, -apple-system, sans-serif',
      maxWidth: '600px',
      margin: '0 auto',
      textAlign: 'center',
      background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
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
        <h1 style={{ fontSize: '2.5rem', marginBottom: '1rem' }}>✈️ AiCan Fly</h1>
        <h2 style={{ color: '#2563eb', marginBottom: '2rem' }}>Processing Your Purchase</h2>
        
        <div style={{ marginBottom: '2rem' }}>
          <div style={{
            width: '80px',
            height: '80px',
            border: '4px solid #e5e7eb',
            borderTop: '4px solid #2563eb',
            borderRadius: '50%',
            animation: 'spin 1s linear infinite',
            margin: '0 auto 1rem'
          }} />
        </div>

        <div style={{
          background: '#f8fafc',
          padding: '1.5rem',
          borderRadius: '8px',
          marginBottom: '2rem'
        }}>
          <h3 style={{ color: '#374151', marginBottom: '1rem' }}>Order Summary</h3>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
            <span>AiCan Fly Test Ticket</span>
            <span>$4.99</span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 'bold', borderTop: '1px solid #d1d5db', paddingTop: '0.5rem' }}>
            <span>Total</span>
            <span>$4.99</span>
          </div>
        </div>

        <p style={{ fontSize: '1.1rem', marginBottom: '1rem' }}>
          {processing ? (
            <>Secure payment processing in progress...</>
          ) : (
            <>Initializing checkout session...</>
          )}
        </p>
        
        <p style={{ color: '#6b7280', fontSize: '0.9rem' }}>
          Session ID: <code style={{ background: '#e5e7eb', padding: '0.2rem 0.5rem', borderRadius: '4px' }}>
            {session_id}
          </code>
        </p>

        {countdown > 0 && (
          <p style={{ marginTop: '1rem', color: '#059669' }}>
            Redirecting to confirmation in {countdown} seconds...
          </p>
        )}
      </div>

      <style jsx>{`
        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
      `}</style>
    </main>
  )
}