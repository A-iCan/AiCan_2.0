#!/usr/bin/env node
const { createClient } = require('redis'); const os=require('os');
const REDIS_URL=process.env.S3_REDIS_URL||'redis://127.0.0.1:6379';
const TTL=parseInt(process.env.S3_TTL||'20',10);
const roleKey=(pr,g,r)=>`s3:${pr}:group:${g}:role:${r}`;    // JSON {host,session,pane_addr}
const groupSet=(pr,g)=>`s3:${pr}:group:${g}`;               // set of node keys
const nodeKey=(pr,p)=>`s3:${pr}:node:${p.host||os.hostname()}:${(p.tmux&&(p.tmux.pane||p.tmux.addr))||'notmux'}`;

(async()=>{
  const sub=createClient({url:REDIS_URL}), db=sub.duplicate();
  await Promise.all([sub.connect(),db.connect()]);
  await sub.subscribe('s3.gps', async raw=>{
    try{
      const p=JSON.parse(raw); const pr=p.project||'aican';
      const nk=nodeKey(pr,p);
      await db.set(nk,JSON.stringify(p),{EX:TTL});
      if(p.group){ await db.sAdd(groupSet(pr,p.group), nk); }
      if(p.group && p.role && p.tmux && p.tmux.addr){
        const pointer={host:p.host||os.hostname(), pane_addr:p.tmux.addr, session:(p.tmux.session||'s3'), updated_at:Date.now()};
        await db.set(roleKey(pr,p.group,p.role), JSON.stringify(pointer), {EX:TTL});
      }
    }catch(e){/*ignore*/}
  });
  console.log('s3-registry up.', REDIS_URL);
})();
