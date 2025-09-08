export default function Home() {
  return (
    <div style={{padding: '2rem', fontFamily: 'system-ui, -apple-system, sans-serif', maxWidth: '1200px', margin: '0 auto'}}>
      <header style={{borderBottom: '2px solid #0070f3', marginBottom: '2rem', paddingBottom: '1rem'}}>
        <h1 style={{fontSize: '3rem', margin: 0}}> AiCan Fly</h1>
        <p style={{color: '#666', marginTop: '0.5rem'}}>AI-powered flight search with arrival time optimization</p>
      </header>

      <section style={{marginBottom: '2rem'}}>
        <h2>Quick Links</h2>
        <nav style={{display: 'flex', gap: '2rem', marginTop: '1rem'}}>
          <a href="/api/health" style={{color: '#0070f3'}}>=' Health Check</a>
          <a href="/api/flights?from=SFO&to=JFK" style={{color: '#0070f3'}}>= Sample Search</a>
          <a href="/api/flights?from=LAX&to=NYC&arrive_by=2025-09-10T18:00:00-04:00" style={{color: '#0070f3'}}>=P Arrival Time Search</a>
        </nav>
      </section>

      <section style={{background: '#f5f5f5', padding: '1.5rem', borderRadius: '8px'}}>
        <h3>API Endpoints</h3>
        <ul style={{fontFamily: 'monospace'}}>
          <li>GET /api/health - Service health status</li>
          <li>GET /api/flights - Search flights with arrival time optimization</li>
        </ul>
      </section>
    </div>
  )
}
