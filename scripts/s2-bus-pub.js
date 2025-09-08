#!/usr/bin/env node
const { createClient } = require('redis'); const crypto=require('crypto');
function parseKeys(s){ const m={}; (s||'').split(',').map(x=>x.trim()).filter(Boolean).forEach(pair=>{ const [k,v]=pair.split('='); if(k&&v) m[k]=v; }); return m; }
const KEYS=parseKeys(process.env.FLYOPS_KEYS||'');
const ACTIVE_KID=process.env.FLYOPS_ACTIVE_KID||Object.keys(KEYS)[0]||'legacy'; const KEY=KEYS[ACTIVE_KID]||process.env.FLYOPS_SIGNING_KEY||'';
if(!KEY){ console.error('No active signing key'); process.exit(2); }
const PROJECT=(process.env.S2_PROJECT||process.env.S3_PROJECT)||"aican";
const GROUP=(process.env.S2_GROUP||process.env.S3_GROUP)||"fly";
const REDIS_URL=process.env.S3_REDIS_URL||"redis://127.0.0.1:6379";
function uuid(){ return crypto.randomUUID ? crypto.randomUUID() : ([1e7]+-1e3+-4e3+-8e3+-1e11).replace(/[018]/g,c=>(c^crypto.randomBytes(1)[0]&15>>c/4).toString(16)); }
function sign(body){ return crypto.createHmac('sha256', KEY).update(body).digest('hex'); }
(async()=>{
  let msg={}; try{ msg=JSON.parse(process.argv[2]||'{}'); }catch{}
  const payload={ project:PROJECT, group:GROUP, cid:uuid(), jti:uuid(), iat:Math.floor(Date.now()/1000), ...msg, kid: ACTIVE_KID };
  const body=JSON.stringify(payload); const sig=sign(body);
  const c=createClient({ url: REDIS_URL }); await c.connect();
  // Dual publish during migration (no bridges required)
  await Promise.all([
    c.publish('s2.tasks', JSON.stringify({payload, sig})),
    c.publish('s3.tasks', JSON.stringify({payload, sig}))
  ]);
  console.log('Published (dual):', { bus:'s2.tasks+s3.tasks', kid:ACTIVE_KID, type:payload.type });
  await c.quit();
})();
