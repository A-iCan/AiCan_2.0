import http from 'http'; import { Server } from 'socket.io';
const port = Number(process.env.HUB_PORT || 8899);
const server = http.createServer((_,res)=>{ res.writeHead(200,{'Content-Type':'text/plain'}); res.end('AiCan Hub'); });
const io = new Server(server,{ cors:{ origin:"*" } });
const agents = new Map(); const TTL=20000;
io.on('connection', s=>{
  s.on('aaa/heartbeat', ({id,role,host})=>{
    if(!id) return; const ts=Date.now();
    agents.set(id,{role,host,ts}); io.emit('aaa/broadcast',{type:'heartbeat',id,role,host,ts});
  });
  s.on('aaa/task', t=> io.emit('aaa/task', t));
});
setInterval(()=>{ const now=Date.now(); for(const [k,v] of agents) if(now-v.ts>TTL) agents.delete(k); }, 5000);
server.listen(port, ()=> console.log(`🔌 AiCan Hub http://localhost:${port} ws://localhost:${port}`));
