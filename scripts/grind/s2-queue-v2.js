const { createClient } = require('redis');
const url = process.env.S2_REDIS_URL || 'redis://127.0.0.1:6379';
const STREAM='s2:grind', DLQ='s2:grind.dlq', GROUP='flyops';
const TRIES_KEY = (id)=>`s2:grind:tries:${id}`;
const MAX_TRIES = Number(process.env.GRIND_MAX_TRIES || 5);
const CLAIM_IDLE_MS = Number(process.env.GRIND_CLAIM_IDLE_MS || 30000);

async function client(){ const c=createClient({url}); await c.connect(); return c; }
async function ensureGroup(){
  const c = await client();
  try { await c.xGroupCreate(STREAM, GROUP, '0', { MKSTREAM: true }); }
  catch(e){ if(!String(e).includes('BUSYGROUP')) console.error('xGroupCreate', e.message); }
  finally { await c.quit(); }
}
async function enqueue(type,payload={}){ const c=await client(); const id=await c.xAdd(STREAM,'*',{type,payload:JSON.stringify(payload)}); await c.quit(); return id; }
async function ack(c,id){ try{ await c.xAck(STREAM, GROUP, id) }catch{} }

async function incrTry(c, id){
  const key = TRIES_KEY(id);
  const tries = await c.incr(key);
  await c.expire(key, 60*60); // keep for 1h
  return tries;
}
async function moveToDLQ(c, id, fields){
  await c.xAdd(DLQ, '*', fields);
  await c.xAck(STREAM, GROUP, id);
}

async function claimStaleAndRetry(){
  const c = await client();
  try {
    // List pending messages and claim those idle > CLAIM_IDLE_MS
    const pend = await c.xPending(STREAM, GROUP);
    if (pend && pend.count > 0) {
      const detail = await c.xPendingRange(STREAM, GROUP, '-', '+', 50);
      for (const msg of detail) {
        if (msg.idle >= CLAIM_IDLE_MS) {
          const claimed = await c.xClaim(STREAM, GROUP, 'dlq-worker', CLAIM_IDLE_MS, [msg.id]);
          for (const it of claimed) {
            const fields = it.message;
            const tries = await incrTry(c, it.id);
            if (tries >= MAX_TRIES) await moveToDLQ(c, it.id, fields);
            else {
              // Re-deliver by acknowledging and re-adding to front with same fields (simple backoff)
              await c.xAck(STREAM, GROUP, it.id);
              await c.xAdd(STREAM, '*', fields);
            }
          }
        }
      }
    }
  } finally { await c.quit(); }
}

module.exports = { STREAM, DLQ, GROUP, ensureGroup, enqueue, ack, claimStaleAndRetry };
