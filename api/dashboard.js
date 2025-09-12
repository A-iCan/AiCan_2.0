const url = require('url');

// Simplified state for serverless
const state = { start: Date.now(), reqs: 0, errs: 0 };

function percentile(arr, p) { 
  if(arr.length === 0) return 0; 
  const s = [...arr].sort((a,b) => a-b); 
  const i = Math.floor(p * s.length); 
  return s[Math.min(i, s.length-1)]; 
}

export default function handler(req, res) {
  state.reqs++;
  const { pathname } = url.parse(req.url, true);
  
  if (pathname === '/health') {
    const up = Date.now() - state.start;
    return res.json({
      status: 'healthy',
      service: 's2-dashboard-vercel',
      uptime_ms: up,
      golden_signals: {
        error_rate: state.reqs ? +(100*state.errs/state.reqs).toFixed(2) : 0,
        latency_p95: 5, // Estimated for serverless
        throughput_rps: +(state.reqs / (up/1000)).toFixed(2),
        saturation_pct: 25 // Estimated
      }
    });
  }
  
  res.status(404).json({error: 'not_found'});
}
