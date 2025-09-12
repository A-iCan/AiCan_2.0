#!/usr/bin/env node
const http = require('http');
const url = require('url');
const PORT = process.env.PORT || 9014;

const state = { start: Date.now(), reqs:0, errs:0, times:[], tasks:[] };
function json(res,code,data){ res.writeHead(code,{ 'Content-Type':'application/json'}); res.end(JSON.stringify(data)); }
function percentile(a,p){ if(a.length===0) return 0; const s=[...a].sort((x,y)=>x-y); const i=Math.floor(p*s.length); return s[Math.min(i,s.length-1)]; }

const server = http.createServer((req,res)=>{
  const t0=Date.now(); state.reqs++;
  const { pathname } = url.parse(req.url, true);

  if(req.method==='GET' && pathname==='/health'){
    const up=Date.now()-state.start; const p95=percentile(state.times,0.95);
    return json(res,200,{ status:'healthy', service:'s2-research-hub', uptime_ms: up, golden_signals:{ error_rate: state.reqs? +(100*state.errs/state.reqs).toFixed(2):0, latency_p95:p95 } });
  }

  if(req.method==='GET' && pathname==='/metrics'){
    return json(res,200,{ requests:state.reqs, errors:state.errs, tasks: state.tasks.length, samples: state.times.length });
  }

  if(req.method==='POST' && pathname==='/research'){
    let body=''; req.on('data',c=> body+=c); req.on('end',()=>{
      try{ const payload = JSON.parse(body||'{}'); state.tasks.push({ at:new Date().toISOString(), payload }); return json(res,200,{ ok:true, queued:true }); }
      catch(e){ state.errs++; return json(res,400,{ error:'bad_json' }); }
    }); return;
  }

  json(res,404,{error:'not_found'}); state.errs++;
  res.on('finish',()=>{ const dt=Date.now()-t0; state.times.push(dt); if(state.times.length>1000) state.times.shift(); });
});

server.listen(PORT, ()=> console.log(`🧪 s2-research-hub listening on :${PORT}`));
