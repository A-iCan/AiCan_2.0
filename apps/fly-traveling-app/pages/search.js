import { useState, useEffect } from 'react'
import { useRouter } from 'next/router'

export default function FlightSearch() {
  const router = useRouter()
  const [searchParams, setSearchParams] = useState({
    from: 'SFO',
    to: 'JFK', 
    arrive_by: '2025-09-10T18:00',
    depart_after: '',
    max_price: '',
    airlines: '',
    stops: '',
    sort_by: 'arrival_time'
  })
  const [flights, setFlights] = useState([])
  const [recommendations, setRecommendations] = useState([])
  const [statistics, setStatistics] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const airports = {
    'SFO': 'San Francisco (SFO)',
    'LAX': 'Los Angeles (LAX)', 
    'JFK': 'New York JFK (JFK)',
    'LGA': 'New York LaGuardia (LGA)',
    'ORD': 'Chicago O\'Hare (ORD)',
    'MIA': 'Miami (MIA)',
    'DEN': 'Denver (DEN)',
    'SEA': 'Seattle (SEA)',
    'BOS': 'Boston (BOS)',
    'ATL': 'Atlanta (ATL)'
  }

  const airlines = [
    'American Airlines',
    'United Airlines', 
    'Delta Airlines',
    'JetBlue Airways',
    'Alaska Airlines',
    'Southwest Airlines'
  ]

  useEffect(() => {
    // Auto-search on page load with default params
    handleSearch()
  }, [])

  const handleSearch = async () => {
    setLoading(true)
    setError(null)
    
    try {
      const queryParams = new URLSearchParams()
      Object.entries(searchParams).forEach(([key, value]) => {
        if (value) queryParams.append(key, value)
      })
      
      const response = await fetch(`/api/flights?${queryParams}`)
      const data = await response.json()
      
      setFlights(data.flights || [])
      setRecommendations(data.recommendations || [])
      setStatistics(data.statistics || null)
    } catch (err) {
      setError('Failed to search flights. Please try again.')
      console.error('Search error:', err)
    } finally {
      setLoading(false)
    }
  }

  const formatTime = (datetime) => {
    return new Date(datetime).toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit',
      timeZone: 'America/New_York'
    })
  }

  const formatDate = (datetime) => {
    return new Date(datetime).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric'
    })
  }

  return (
    <div style={{
      minHeight: '100vh',
      background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
      fontFamily: 'system-ui, -apple-system, sans-serif'
    }}>
      <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '2rem' }}>
        {/* Header */}
        <div style={{ textAlign: 'center', marginBottom: '2rem', color: 'white' }}>
          <h1 style={{ fontSize: '3rem', marginBottom: '0.5rem' }}>✈️ AiCan Fly</h1>
          <p style={{ fontSize: '1.2rem', opacity: 0.9 }}>
            Advanced Flight Search with Arrival-Time Optimization
          </p>
        </div>

        {/* Search Form */}
        <div style={{
          background: 'white',
          padding: '2rem',
          borderRadius: '12px',
          boxShadow: '0 10px 30px rgba(0,0,0,0.2)',
          marginBottom: '2rem'
        }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem', marginBottom: '1.5rem' }}>
            <div>
              <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>From</label>
              <select
                value={searchParams.from}
                onChange={(e) => setSearchParams({...searchParams, from: e.target.value})}
                style={{ width: '100%', padding: '0.75rem', border: '2px solid #e5e7eb', borderRadius: '6px' }}
              >
                {Object.entries(airports).map(([code, name]) => (
                  <option key={code} value={code}>{name}</option>
                ))}
              </select>
            </div>

            <div>
              <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>To</label>
              <select
                value={searchParams.to}
                onChange={(e) => setSearchParams({...searchParams, to: e.target.value})}
                style={{ width: '100%', padding: '0.75rem', border: '2px solid #e5e7eb', borderRadius: '6px' }}
              >
                {Object.entries(airports).map(([code, name]) => (
                  <option key={code} value={code}>{name}</option>
                ))}
              </select>
            </div>

            <div>
              <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>Arrive By</label>
              <input
                type="datetime-local"
                value={searchParams.arrive_by}
                onChange={(e) => setSearchParams({...searchParams, arrive_by: e.target.value})}
                style={{ width: '100%', padding: '0.75rem', border: '2px solid #e5e7eb', borderRadius: '6px' }}
              />
            </div>

            <div>
              <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>Max Price</label>
              <input
                type="number"
                placeholder="e.g. 400"
                value={searchParams.max_price}
                onChange={(e) => setSearchParams({...searchParams, max_price: e.target.value})}
                style={{ width: '100%', padding: '0.75rem', border: '2px solid #e5e7eb', borderRadius: '6px' }}
              />
            </div>

            <div>
              <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>Max Stops</label>
              <select
                value={searchParams.stops}
                onChange={(e) => setSearchParams({...searchParams, stops: e.target.value})}
                style={{ width: '100%', padding: '0.75rem', border: '2px solid #e5e7eb', borderRadius: '6px' }}
              >
                <option value="">Any</option>
                <option value="0">Non-stop only</option>
                <option value="1">1 stop max</option>
                <option value="2">2 stops max</option>
              </select>
            </div>

            <div>
              <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>Sort By</label>
              <select
                value={searchParams.sort_by}
                onChange={(e) => setSearchParams({...searchParams, sort_by: e.target.value})}
                style={{ width: '100%', padding: '0.75rem', border: '2px solid #e5e7eb', borderRadius: '6px' }}
              >
                <option value="arrival_time">Best Arrival Time</option>
                <option value="price">Lowest Price</option>
                <option value="duration">Shortest Duration</option>
                <option value="arrival_score">Arrival Score</option>
              </select>
            </div>
          </div>

          <button
            onClick={handleSearch}
            disabled={loading}
            style={{
              width: '100%',
              padding: '1rem',
              background: loading ? '#9ca3af' : '#2563eb',
              color: 'white',
              border: 'none',
              borderRadius: '8px',
              fontSize: '1.1rem',
              fontWeight: 'bold',
              cursor: loading ? 'not-allowed' : 'pointer',
              transition: 'background 0.2s'
            }}
          >
            {loading ? '🔍 Searching Flights...' : '✈️ Search Flights'}
          </button>
        </div>

        {/* Statistics */}
        {statistics && (
          <div style={{
            background: 'white',
            padding: '1.5rem',
            borderRadius: '12px',
            marginBottom: '1.5rem',
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
            gap: '1rem'
          }}>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: '2rem', fontWeight: 'bold', color: '#2563eb' }}>{statistics.total_results}</div>
              <div style={{ color: '#6b7280' }}>Flights Found</div>
            </div>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: '2rem', fontWeight: 'bold', color: '#059669' }}>
                ${statistics.price_range?.min} - ${statistics.price_range?.max}
              </div>
              <div style={{ color: '#6b7280' }}>Price Range</div>
            </div>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: '2rem', fontWeight: 'bold', color: '#dc2626' }}>{statistics.direct_flights}</div>
              <div style={{ color: '#6b7280' }}>Non-stop Flights</div>
            </div>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: '2rem', fontWeight: 'bold', color: '#7c3aed' }}>{statistics.airlines_available?.length}</div>
              <div style={{ color: '#6b7280' }}>Airlines</div>
            </div>
          </div>
        )}

        {/* Recommendations */}
        {recommendations.length > 0 && (
          <div style={{ marginBottom: '2rem' }}>
            <h2 style={{ color: 'white', marginBottom: '1rem', fontSize: '1.5rem' }}>🎯 Recommended Flights</h2>
            <div style={{ display: 'grid', gap: '1rem', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))' }}>
              {recommendations.map((rec, idx) => (
                <div key={idx} style={{
                  background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
                  color: 'white',
                  padding: '1.5rem',
                  borderRadius: '12px',
                  border: '3px solid rgba(255,255,255,0.2)'
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                    <strong>{rec.flight.airline}</strong>
                    <span style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>${rec.flight.price}</span>
                  </div>
                  <div style={{ marginBottom: '0.5rem' }}>
                    {formatTime(rec.flight.departure)} → {formatTime(rec.flight.arrival)}
                  </div>
                  <div style={{ fontSize: '0.9rem', opacity: 0.9 }}>{rec.reason}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Flight Results */}
        {flights.length > 0 && (
          <div>
            <h2 style={{ color: 'white', marginBottom: '1rem', fontSize: '1.5rem' }}>✈️ All Flights</h2>
            <div style={{ display: 'grid', gap: '1rem' }}>
              {flights.map((flight, idx) => (
                <div key={flight.id} style={{
                  background: 'white',
                  padding: '1.5rem',
                  borderRadius: '12px',
                  boxShadow: '0 4px 15px rgba(0,0,0,0.1)',
                  border: idx < 3 ? '2px solid #2563eb' : '1px solid #e5e7eb'
                }}>
                  <div style={{ display: 'grid', gridTemplateColumns: 'auto 1fr auto auto', alignItems: 'center', gap: '1rem' }}>
                    <div>
                      <div style={{ fontWeight: 'bold', fontSize: '1.1rem' }}>{flight.airline}</div>
                      <div style={{ color: '#6b7280', fontSize: '0.9rem' }}>{flight.id} • {flight.aircraft}</div>
                    </div>
                    
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                      <div style={{ textAlign: 'center' }}>
                        <div style={{ fontWeight: 'bold', fontSize: '1.2rem' }}>{formatTime(flight.departure)}</div>
                        <div style={{ color: '#6b7280', fontSize: '0.8rem' }}>{formatDate(flight.departure)}</div>
                        <div style={{ color: '#6b7280', fontSize: '0.8rem' }}>{flight.from}</div>
                      </div>
                      
                      <div style={{ flex: 1, textAlign: 'center', position: 'relative' }}>
                        <div style={{ height: '2px', background: '#e5e7eb', position: 'relative' }}>
                          <div style={{ 
                            position: 'absolute', 
                            top: '50%', 
                            left: '50%', 
                            transform: 'translate(-50%, -50%)',
                            background: 'white',
                            padding: '0 0.5rem',
                            fontSize: '0.8rem',
                            color: '#6b7280'
                          }}>
                            {flight.duration}
                          </div>
                        </div>
                        <div style={{ fontSize: '0.8rem', color: '#6b7280', marginTop: '0.25rem' }}>
                          {flight.stops === 0 ? 'Non-stop' : `${flight.stops} stop${flight.stops > 1 ? 's' : ''}`}
                        </div>
                      </div>
                      
                      <div style={{ textAlign: 'center' }}>
                        <div style={{ fontWeight: 'bold', fontSize: '1.2rem' }}>{formatTime(flight.arrival)}</div>
                        <div style={{ color: '#6b7280', fontSize: '0.8rem' }}>{formatDate(flight.arrival)}</div>
                        <div style={{ color: '#6b7280', fontSize: '0.8rem' }}>{flight.to}</div>
                      </div>
                    </div>
                    
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ fontWeight: 'bold', fontSize: '1.5rem', color: '#2563eb' }}>${flight.price}</div>
                      <div style={{ color: '#059669', fontSize: '0.9rem', fontWeight: 'bold' }}>
                        Score: {flight.arrival_score}/100
                      </div>
                      <div style={{ fontSize: '0.8rem', color: '#6b7280' }}>{flight.cabin_class}</div>
                    </div>
                  </div>
                  
                  {flight.amenities && (
                    <div style={{ marginTop: '1rem', paddingTop: '1rem', borderTop: '1px solid #e5e7eb' }}>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                        {flight.amenities.map((amenity, i) => (
                          <span key={i} style={{
                            background: '#f3f4f6',
                            padding: '0.25rem 0.5rem',
                            borderRadius: '4px',
                            fontSize: '0.8rem',
                            color: '#374151'
                          }}>
                            {amenity}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {error && (
          <div style={{
            background: '#fee2e2',
            color: '#dc2626',
            padding: '1rem',
            borderRadius: '8px',
            textAlign: 'center'
          }}>
            {error}
          </div>
        )}

        {!loading && flights.length === 0 && !error && (
          <div style={{
            background: 'white',
            padding: '2rem',
            borderRadius: '12px',
            textAlign: 'center',
            color: '#6b7280'
          }}>
            No flights found matching your criteria. Try adjusting your search parameters.
          </div>
        )}

        {/* Back to Home */}
        <div style={{ textAlign: 'center', marginTop: '2rem' }}>
          <button
            onClick={() => router.push('/')}
            style={{
              background: 'rgba(255,255,255,0.2)',
              color: 'white',
              border: '1px solid rgba(255,255,255,0.3)',
              padding: '0.75rem 1.5rem',
              borderRadius: '8px',
              cursor: 'pointer',
              fontSize: '1rem'
            }}
          >
            🏠 Back to Home
          </button>
        </div>
      </div>
    </div>
  )
}