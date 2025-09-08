#!/usr/bin/env node
const http=require('http'); const { createClient }=require('redis'); const crypto=require('crypto');

// Multi-key config: FLYOPS_KEYS="kid1=hex,kid2=hex", FLYOPS_ACTIVE_KID="kid1"
function parseKeys(s){ const m={}; (s||'').split(',').map(x=>x.trim()).filter(Boolean).forEach(pair=>{
  const [k,v]=pair.split('=');
  if(k&&v) m[k]=v;
}); return m; }
const KEYS=parseKeys(process.env.FLYOPS_KEYS||'');
const ACTIVE_KID=process.env.FLYOPS_ACTIVE_KID||Object.keys(KEYS)[0]||'legacy';
const KEY=KEYS[ACTIVE_KID]||process.env.FLYOPS_SIGNING_KEY||'';

const CLOUD=process.env.CLOUD_AGENT_URL||"";
const PROJECT=process.env.S3_PROJECT||"aican";
const GROUP=process.env.S3_GROUP||"fly";

function uuid(){ return crypto.randomUUID ? crypto.randomUUID() : ([1e7]+-1e3+-4e3+-8e3+-1e11).replace(/[018]/g,c=>(c^crypto.randomBytes(1)[0]&15>>c/4).toString(16)); }
function sign(body){ return crypto.createHmac('sha256', KEY).update(body).digest('hex'); }

(async()=>{
  let msg={}; try{ msg=JSON.parse(process.argv[2]||'{}'); }catch{}
  const payload = { project:PROJECT, group:GROUP, cid:uuid(), jti:uuid(), iat:Math.floor(Date.now()/1000), ...msg, kid: ACTIVE_KID };
  const body = JSON.stringify(payload); const sig = sign(body);

  if(!KEY){ console.error('No active signing key'); process.exit(2); }

  if(CLOUD){
    const u=new URL(CLOUD);
    const req=http.request({hostname:u.hostname,port:u.port||80,path:u.pathname,method:'POST',
      headers:{'Content-Type':'application/json','x-flyops-signature':sig,'x-flyops-kid':ACTIVE_KID}}, r=>r.pipe(process.stdout));
    req.on('error',e=>{console.error(e);process.exit(1)}); req.end(body);
  }else{
    const url=process.env.S3_REDIS_URL||'redis://127.0.0.1:6379';
    const c=createClient({url}); await c.connect();
    await c.publish('s3.tasks', JSON.stringify({payload, sig}));
    console.log('Published:', { ...payload, sig: `h:${sig.slice(0,8)}…` }); await c.quit();
  }
})();
