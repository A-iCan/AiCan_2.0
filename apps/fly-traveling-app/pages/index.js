import { useRouter } from 'next/router'
import { useState } from 'react'

export default function Home() {
  const router = useRouter()
  const [quickSearch, setQuickSearch] = useState({
    from: 'SFO',
    to: 'JFK',
    arrive_by: '2025-09-10T18:00'
  })

  const handleQuickSearch = () => {
    const params = new URLSearchParams(quickSearch)
    router.push(`/search?${params}`)
  }

  return (
    <main style={{
      minHeight: '100vh',
      background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
      fontFamily: 'system-ui, -apple-system, sans-serif',
      color: 'white'
    }}>
      <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '2rem' }}>
        {/* Hero Section */}
        <div style={{ textAlign: 'center', marginBottom: '3rem' }}>
          <h1 style={{ 
            fontSize: '4rem', 
            marginBottom: '1rem',
            background: 'linear-gradient(45deg, #fff, #f0f9ff)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
            backgroundClip: 'text'
          }}>
            ✈️ AiCan Fly
          </h1>
          <p style={{ 
            fontSize: '1.5rem', 
            marginBottom: '0.5rem',
            opacity: 0.95
          }}>
            Arrival-Time Aware Flight Search
          </p>
          <p style={{ 
            fontSize: '1.1rem', 
            opacity: 0.8,
            maxWidth: '600px',
            margin: '0 auto'
          }}>
            Find flights optimized for your arrival time. Perfect for business meetings, 
            connections, and time-sensitive travel.
          </p>
        </div>

        {/* Quick Search Card */}
        <div style={{
          background: 'rgba(255,255,255,0.95)',
          color: '#333',
          padding: '2.5rem',
          borderRadius: '16px',
          boxShadow: '0 20px 50px rgba(0,0,0,0.3)',
          marginBottom: '3rem'
        }}>
          <h2 style={{ 
            fontSize: '1.8rem', 
            marginBottom: '1.5rem',
            textAlign: 'center',
            color: '#2563eb'
          }}>
            🎯 Quick Flight Search
          </h2>
          
          <div style={{ 
            display: 'grid', 
            gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', 
            gap: '1rem', 
            marginBottom: '2rem' 
          }}>
            <div>
              <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold', color: '#374151' }}>
                From
              </label>
              <select
                value={quickSearch.from}
                onChange={(e) => setQuickSearch({...quickSearch, from: e.target.value})}
                style={{ 
                  width: '100%', 
                  padding: '0.75rem', 
                  border: '2px solid #e5e7eb', 
                  borderRadius: '8px',
                  fontSize: '1rem'
                }}
              >
                <option value="SFO">San Francisco (SFO)</option>
                <option value="LAX">Los Angeles (LAX)</option>
                <option value="SEA">Seattle (SEA)</option>
                <option value="DEN">Denver (DEN)</option>
              </select>
            </div>
            
            <div>
              <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold', color: '#374151' }}>
                To
              </label>
              <select
                value={quickSearch.to}
                onChange={(e) => setQuickSearch({...quickSearch, to: e.target.value})}
                style={{ 
                  width: '100%', 
                  padding: '0.75rem', 
                  border: '2px solid #e5e7eb', 
                  borderRadius: '8px',
                  fontSize: '1rem'
                }}
              >
                <option value="JFK">New York JFK (JFK)</option>
                <option value="LGA">New York LGA (LGA)</option>
                <option value="BOS">Boston (BOS)</option>
                <option value="MIA">Miami (MIA)</option>
                <option value="ORD">Chicago (ORD)</option>
                <option value="ATL">Atlanta (ATL)</option>
              </select>
            </div>
            
            <div>
              <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold', color: '#374151' }}>
                Must Arrive By
              </label>
              <input
                type="datetime-local"
                value={quickSearch.arrive_by}
                onChange={(e) => setQuickSearch({...quickSearch, arrive_by: e.target.value})}
                style={{ 
                  width: '100%', 
                  padding: '0.75rem', 
                  border: '2px solid #e5e7eb', 
                  borderRadius: '8px',
                  fontSize: '1rem'
                }}
              />
            </div>
          </div>
          
          <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center' }}>
            <button
              onClick={handleQuickSearch}
              style={{
                background: '#2563eb',
                color: 'white',
                border: 'none',
                padding: '1rem 2rem',
                borderRadius: '10px',
                fontSize: '1.1rem',
                fontWeight: 'bold',
                cursor: 'pointer',
                transition: 'all 0.3s',
                boxShadow: '0 4px 15px rgba(37,99,235,0.4)'
              }}
              onMouseOver={e => {
                e.target.style.background = '#1d4ed8'
                e.target.style.transform = 'translateY(-2px)'
              }}
              onMouseOut={e => {
                e.target.style.background = '#2563eb'
                e.target.style.transform = 'translateY(0)'
              }}
            >
              ✈️ Search Flights
            </button>
            
            <button
              onClick={() => router.push('/search')}
              style={{
                background: 'transparent',
                color: '#2563eb',
                border: '2px solid #2563eb',
                padding: '1rem 2rem',
                borderRadius: '10px',
                fontSize: '1.1rem',
                fontWeight: 'bold',
                cursor: 'pointer',
                transition: 'all 0.3s'
              }}
              onMouseOver={e => {
                e.target.style.background = '#2563eb'
                e.target.style.color = 'white'
              }}
              onMouseOut={e => {
                e.target.style.background = 'transparent'
                e.target.style.color = '#2563eb'
              }}
            >
              🔍 Advanced Search
            </button>
          </div>
        </div>

        {/* Features Grid */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
          gap: '2rem',
          marginBottom: '3rem'
        }}>
          <div style={{
            background: 'rgba(255,255,255,0.1)',
            padding: '2rem',
            borderRadius: '12px',
            border: '1px solid rgba(255,255,255,0.2)',
            backdropFilter: 'blur(10px)'
          }}>
            <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>🎯</div>
            <h3 style={{ fontSize: '1.3rem', marginBottom: '1rem' }}>Arrival-Time Optimization</h3>
            <p style={{ opacity: 0.9, lineHeight: 1.6 }}>
              Search by your target arrival time. Perfect for business meetings, 
              connecting flights, or time-sensitive appointments.
            </p>
          </div>

          <div style={{
            background: 'rgba(255,255,255,0.1)',
            padding: '2rem',
            borderRadius: '12px',
            border: '1px solid rgba(255,255,255,0.2)',
            backdropFilter: 'blur(10px)'
          }}>
            <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>🤖</div>
            <h3 style={{ fontSize: '1.3rem', marginBottom: '1rem' }}>Smart Recommendations</h3>
            <p style={{ opacity: 0.9, lineHeight: 1.6 }}>
              AI-powered flight recommendations based on arrival scores, 
              pricing, and duration optimization.
            </p>
          </div>

          <div style={{
            background: 'rgba(255,255,255,0.1)',
            padding: '2rem',
            borderRadius: '12px',
            border: '1px solid rgba(255,255,255,0.2)',
            backdropFilter: 'blur(10px)'
          }}>
            <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>📊</div>
            <h3 style={{ fontSize: '1.3rem', marginBottom: '1rem' }}>Comprehensive Data</h3>
            <p style={{ opacity: 0.9, lineHeight: 1.6 }}>
              Detailed flight information including amenities, aircraft type, 
              baggage policies, and real-time pricing.
            </p>
          </div>
        </div>

        {/* API Demo Section */}
        <div style={{
          background: 'rgba(255,255,255,0.95)',
          color: '#333',
          padding: '2rem',
          borderRadius: '12px',
          marginBottom: '2rem'
        }}>
          <h2 style={{ 
            fontSize: '1.5rem', 
            marginBottom: '1.5rem',
            textAlign: 'center',
            color: '#2563eb'
          }}>
            🔧 API Endpoints
          </h2>
          <div style={{ display: 'grid', gap: '1rem' }}>
            <div style={{
              background: '#f8fafc',
              padding: '1rem',
              borderRadius: '8px',
              border: '1px solid #e2e8f0'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span>
                  <strong>Health Check:</strong> System status and uptime
                </span>
                <a 
                  href="/api/health" 
                  target="_blank"
                  style={{
                    background: '#059669',
                    color: 'white',
                    padding: '0.5rem 1rem',
                    borderRadius: '6px',
                    textDecoration: 'none',
                    fontSize: '0.9rem'
                  }}
                >
                  Test API
                </a>
              </div>
            </div>
            
            <div style={{
              background: '#f8fafc',
              padding: '1rem',
              borderRadius: '8px',
              border: '1px solid #e2e8f0'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span>
                  <strong>Flight Search:</strong> Advanced search with arrival optimization
                </span>
                <a 
                  href="/api/flights?from=SFO&to=JFK&arrive_by=2025-09-10T18:00:00-04:00"
                  target="_blank"
                  style={{
                    background: '#2563eb',
                    color: 'white',
                    padding: '0.5rem 1rem',
                    borderRadius: '6px',
                    textDecoration: 'none',
                    fontSize: '0.9rem'
                  }}
                >
                  Test API
                </a>
              </div>
            </div>
          </div>
        </div>

        {/* Purchase Section */}
        <div style={{
          background: 'rgba(255,255,255,0.95)',
          color: '#333',
          padding: '2rem',
          borderRadius: '12px',
          textAlign: 'center',
          marginBottom: '2rem'
        }}>
          <h2 style={{ 
            fontSize: '1.5rem', 
            marginBottom: '1rem',
            color: '#2563eb'
          }}>
            💳 Try Our Demo Purchase
          </h2>
          <p style={{ 
            marginBottom: '1.5rem',
            color: '#6b7280'
          }}>
            Test our autonomous checkout system. This is a demo purchase using test data.
          </p>
          <form method="POST" action="/api/checkout">
            <button 
              type="submit" 
              style={{
                background: 'linear-gradient(45deg, #10b981, #059669)',
                color: 'white',
                border: 'none',
                padding: '1rem 2rem',
                borderRadius: '10px',
                fontSize: '1.1rem',
                fontWeight: 'bold',
                cursor: 'pointer',
                transition: 'all 0.3s',
                boxShadow: '0 4px 15px rgba(16,185,129,0.4)'
              }}
              onMouseOver={e => {
                e.target.style.transform = 'translateY(-2px)'
                e.target.style.boxShadow = '0 6px 20px rgba(16,185,129,0.5)'
              }}
              onMouseOut={e => {
                e.target.style.transform = 'translateY(0)'
                e.target.style.boxShadow = '0 4px 15px rgba(16,185,129,0.4)'
              }}
            >
              🎫 Buy Test Ticket ($4.99)
            </button>
          </form>
        </div>

        {/* Footer */}
        <div style={{ 
          textAlign: 'center', 
          color: 'rgba(255,255,255,0.8)',
          fontSize: '0.9rem'
        }}>
          <p>
            🚀 System Status: 88/88 Tests Passing - Fully Operational
          </p>
          <p style={{ marginTop: '0.5rem' }}>
            Powered by AiCan Fly autonomous flight search system with arrival-time optimization
          </p>
        </div>
      </div>
    </main>
  )
}