#!/usr/bin/env node
const { createClient } = require('redis');
const url = process.env.S3_REDIS_URL || 'redis://127.0.0.1:6379';
const fromPrefix = 's3:'; const toPrefix = 's2:';
(async()=>{
  const c = createClient({ url }); await c.connect();
  let cursor = 0, n=0, moved=0;
  do {
    const res = await c.scan(cursor, { MATCH: fromPrefix+'*', COUNT: 500 });
    cursor = Number(res.cursor);
    const keys = res.keys || res[1] || [];
    for (const k of keys) {
      const newKey = toPrefix + k.slice(fromPrefix.length);
      const type = await c.type(k);
      const ttlms = await c.pttl(k); // may be -1 (no ttl) or -2 (no key)
      try{
        if (type === 'string') {
          const v = await c.get(k); if (v!=null) await c.set(newKey, v);
        } else if (type === 'hash') {
          const hv = await c.hGetAll(k); if (hv && Object.keys(hv).length) await c.hSet(newKey, hv);
        } else {
          // fallback: DUMP/RESTORE to keep value (PTTL still needed per docs)
          const dump = await c.dump(k);
          if (dump) await c.restore(newKey, 0, dump, { REPLACE: true });
        }
        if (ttlms && ttlms > 0) { await c.pExpire(newKey, ttlms); } // preserve TTL
        moved++;
      } catch(e){ console.error('migrate_err', k, e.message); }
      n++;
    }
  } while (cursor !== 0);
  console.log(JSON.stringify({ scanned:n, copied:moved }));
  await c.quit();
})();
