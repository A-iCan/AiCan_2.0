#!/usr/bin/env node
const { createClient } = require('redis');
const { spawn } = require('cross-spawn');
const http = require('http');
const crypto = require('crypto');

const PROJECT = (process.env.S2_PROJECT||process.env.S3_PROJECT) || "aican";
const GROUP   = (process.env.S2_GROUP||process.env.S3_GROUP) || "fly";
const KEY     = process.env.FLYOPS_SIGNING_KEY || "";
const REDIS_URL = process.env.S3_REDIS_URL || "redis://127.0.0.1:6379";
const HEALTH_URLS = (process.env.HEALTH_URLS || 'http://localhost:3006/api/health').split(',').map(s=>s.trim());

function jlog(level, msg, extra={}){ console.log(JSON.stringify({ ts:new Date().toISOString(), level, msg, ...extra })); }
function sh(cmd,args=[],opts={}){ return new Promise((res,rej)=>{ const p=spawn(cmd,args,{stdio:'inherit',shell:false,...opts}); p.on('close',c=>c===0?res(0):rej(c)); }); }
function verifySig(body, sig){ return crypto.createHmac('sha256', KEY).update(body).digest('hex') === sig; }
async function redisGet(key){ return new Promise(r=>{ const p=spawn('bash',['-lc',`redis-cli GET ${JSON.stringify(key)} | sed '1d'`],{stdio:['ignore','pipe','ignore']}); let b=''; p.stdout.on('data',d=>b+=d); p.on('close',()=>r(b.trim())); }); }
async function paneAddr(role){ const out = await redisGet(`s3:${PROJECT}:group:${GROUP}:role:${role}`); try{ return JSON.parse(out).pane_addr || ""; }catch{ return ""; } }

async function handleTask(taskRaw){
  // Accept either HTTP {payload,sig} or Redis {payload,sig}
  let payload, sig, source='bus';
  if (typeof taskRaw === 'object' && taskRaw.payload) { payload = taskRaw.payload; sig = taskRaw.sig; }
  else { payload = taskRaw; sig = taskRaw.sig; }

  // Signature + scope + TTL
  const body = JSON.stringify(payload);
  if (!KEY || !sig || !verifySig(body, sig)) return jlog('warn','task_rejected_bad_signature',{project:payload?.project,group:payload?.group});
  if (payload.project !== PROJECT || payload.group !== GROUP) return jlog('info','task_ignored_wrong_scope',{project:payload.project,group:payload.group});
  const now = Math.floor(Date.now()/1000);
  if (!payload.iat || Math.abs(now - payload.iat) > 60) return jlog('warn','task_rejected_stale',{iat:payload.iat, now});

  const { type, payload: pld={} } = payload;
  switch(type){
    case 'health.check': {
      let ok=0; await Promise.all(HEALTH_URLS.map(u=>new Promise(r=>{
        const req=http.get(u,res=>{res.resume(); if(res.statusCode===200) ok++; r();});
        req.on('error',()=>r()); req.setTimeout(2500,()=>{req.destroy(); r();});
      })));
      jlog('info','health_result',{ok,total:HEALTH_URLS.length}); break;
    }
    case 'deploy.vercel': {
      const hook = process.env.VERCEL_DEPLOY_HOOK_URL;
      if (hook) {
        const u=new URL(hook);
        const req=http.request({hostname:u.hostname,port:u.port||80,path:u.pathname+(u.search||''),method:'POST',headers:{'Content-Type':'application/json'}},
          r=>{r.resume(); jlog('info','deploy_hook_fired',{status:r.statusCode});});
        req.on('error',e=>jlog('error','deploy_hook_error',{err:String(e)})); req.end('{}');
      } else {
        try { await sh('bash',['-lc','cd ~/AiCan_2.0/apps/aican-fly || cd apps/aican-fly; npx vercel --prod']); jlog('info','deploy_local_done'); }
        catch(e){ jlog('error','deploy_local_fail',{code:String(e)}); }
      } break;
    }
    case 'tmux.run': {
      const role = pld.role || 'web'; const keys = pld.keys || 'C-c';
      const addr = await paneAddr(role); if(!addr){ jlog('warn','tmux_addr_missing',{role}); break; }
      await sh('bash',['-lc',`tmux send-keys -t ${addr} ${JSON.stringify(keys)} C-m`]);
      jlog('info','tmux_run_sent',{role,addr}); break;
    }
    case 'notion.post': {
      const text = pld.text || 'ping';
      const pageId = pld.pageId || process.env.NOTION_PAGE_ID;
      const token = process.env.NOTION_TOKEN;

      // Try modern Notion API first
      if (token && pageId) {
        const notionData = {
          parent: { page_id: pageId },
          properties: {
            title: {
              title: [{ text: { content: `Story: ${text.substring(0, 100)}` } }]
            }
          },
          children: [{
            object: 'block',
            type: 'paragraph',
            paragraph: {
              rich_text: [{
                type: 'text',
                text: { content: text }
              }]
            }
          }]
        };

        const req = http.request({
          hostname: 'api.notion.com',
          port: 443,
          path: '/v1/pages',
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json',
            'Notion-Version': '2022-06-28'
          }
        }, res => {
          res.resume();
          jlog('info', 'notion_api_response', {status: res.statusCode});
        });

        req.on('error', e => jlog('error', 'notion_api_error', {err: String(e)}));
        req.end(JSON.stringify(notionData));
      } else {
        // Fallback to webhook if available
        const URL_ = process.env.NOTION_WEBHOOK_URL;
        if (!URL_) return jlog('info','notion_skip_no_config', {hint: 'Set NOTION_TOKEN+NOTION_PAGE_ID or NOTION_WEBHOOK_URL'});

        const u = new URL(URL_);
        const req = http.request({
          hostname: u.hostname,
          port: u.port || 80,
          path: u.pathname + (u.search || ''),
          method: 'POST',
          headers: {'Content-Type': 'application/json'}
        }, r => {
          r.resume();
          jlog('info', 'notion_webhook_sent', {status: r.statusCode});
        });

        req.on('error', e => jlog('error', 'notion_webhook_error', {err: String(e)}));
        req.end(JSON.stringify({message: text, source: 'flyops-agent'}));
      }
      break;
    }
    default: jlog('warn','task_unknown',{type});
  }
}

(async()=>{
  const cli = createClient({ url: REDIS_URL }); await cli.connect();
  const sub = cli.duplicate(); await sub.connect();
  await sub.subscribe('s3.tasks', async raw => { try{ await handleTask(JSON.parse(raw)); }catch(e){ jlog('error','bus_parse_error',{err:String(e)});} });
  await sub.subscribe('s2.tasks', async raw => { try{ await handleTask(JSON.parse(raw)); }catch(e){ jlog('error','bus_parse_error',{err:String(e)});} });
  jlog('info','agent_ready',{project:PROJECT,group:GROUP});
  // graceful stop
  const shutdown=async()=>{ try{ await sub.quit(); await cli.quit(); }catch{} process.exit(0); };
  process.on('SIGTERM',shutdown); process.on('SIGINT',shutdown);
})();
