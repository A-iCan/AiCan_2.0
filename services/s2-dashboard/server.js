#!/usr/bin/env node
const http = require('http');
const url = require('url');
const PORT = process.env.PORT || 9004;

// Cloud Run compatibility: Handle SIGTERM gracefully
process.on('SIGTERM', () => {
  console.log('🛑 Received SIGTERM, shutting down gracefully...');
  server.close(() => {
    console.log('✅ Server closed successfully');
    process.exit(0);
  });
});

const state = {
  start: Date.now(),
  reqs: 0,
  errs: 0,
  times: [], // rolling latency samples (ms)
  sessions: new Map(), // sessionId -> {phase, task, status, ts}
  tasks: new Map() // taskKey -> sessionId
};

function json(res, code, data){ res.writeHead(code, {'Content-Type':'application/json'}); res.end(JSON.stringify(data)); }
function notFound(res){ json(res,404,{error:'not_found'}); }

function percentile(arr, p){ if(arr.length===0) return 0; const s=[...arr].sort((a,b)=>a-b); const i=Math.floor(p*s.length); return s[Math.min(i,s.length-1)]; }

const server = http.createServer((req,res)=>{
  const t0 = Date.now();
  state.reqs += 1;
  const { pathname, query } = url.parse(req.url, true);

  // Health w/ golden signals
  if(req.method==='GET' && pathname==='/health'){
    const up = Date.now()-state.start;
    const p50 = percentile(state.times, 0.50);
    const p95 = percentile(state.times, 0.95);
    const p99 = percentile(state.times, 0.99);
    const mem = process.memoryUsage();
    return json(res,200,{
      status:'healthy',
      service:'s2-dashboard',
      uptime_ms: up,
      golden_signals: {
        error_rate: state.reqs ? +(100*state.errs/state.reqs).toFixed(2) : 0,
        latency_p50: p50,
        latency_p95: p95,
        latency_p99: p99,
        throughput_rps: +(state.reqs / (up/1000)).toFixed(2),
        saturation_pct: +((mem.heapUsed/mem.heapTotal)*100).toFixed(2)
      },
      metrics: {
        total_requests: state.reqs,
        total_errors: state.errs,
        samples: state.times.length,
        active_sessions: state.sessions.size,
        active_tasks: state.tasks.size
      }
    });
  }

  if(req.method==='GET' && pathname==='/metrics'){
    return json(res,200,{
      timestamp: new Date().toISOString(),
      requests: state.reqs,
      errors: state.errs,
      latency_samples: state.times.slice(-20)
    });
  }

  if(req.method==='GET' && pathname==='/api/dashboard'){
    const sessions = Array.from(state.sessions.entries()).map(([id,v])=>({id, ...v}));
    const tasks = Array.from(state.tasks.entries()).map(([task, sid])=>({task, session: sid}));
    return json(res,200,{ sessions, tasks });
  }

  if(req.method==='POST' && pathname==='/s2/coordinate'){
    let body=''; req.on('data',c=> body+=c);
    req.on('end',()=>{
      try{
        const { session, phase, task, status } = JSON.parse(body||'{}');
        if(!session || !task){ return json(res,400,{error:'session and task required'}); }
        state.sessions.set(session,{phase: phase||'n/a', task, status: status||'queued', ts: new Date().toISOString()});
        state.tasks.set(task, session);
        return json(res,200,{ ok:true, assigned: session, task });
      }catch(e){ state.errs++; return json(res,400,{error:'bad_json'}); }
    });
    return; // async
  }

  state.errs += 1; notFound(res);

  // latency tracking
  res.on('finish', ()=>{
    const dt = Date.now()-t0; state.times.push(dt); if(state.times.length>1000) state.times.shift();
  });
});

server.listen(PORT, ()=> console.log(`🟢 s2-dashboard listening on :${PORT}`));
