import { io } from "socket.io-client";
const HUB = process.env.SYNERGY_URL || `ws://localhost:${process.env.HUB_PORT||8899}`;
const sock = io(HUB, { transports:["websocket"] });
let beats = new Map();
sock.on('connect', ()=> console.log('🧠 Collaboration Agent connected'));
sock.on('aaa/broadcast', (m)=>{ if(m?.type==='heartbeat'){ beats.set(m.id,m); prune(); } });
function prune(){ const now=Date.now(); for(const [k,v] of beats) if(now-v.ts>20000) beats.delete(k); }
setInterval(()=>{ prune(); console.log(`Agents online: ${beats.size}/9`); }, 4000);
