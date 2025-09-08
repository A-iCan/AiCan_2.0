import { io } from "socket.io-client";
const HUB = process.env.SYNERGY_URL || `ws://localhost:${process.env.HUB_PORT||8899}`;
const id   = process.env.INSTANCE_ID  || `sc-${Math.random().toString(36).slice(2,8)}`;
const role = process.env.INSTANCE_ROLE || "worker";
const sock = io(HUB, { transports:["websocket"] });
function beat(){ sock.emit('aaa/heartbeat',{ id, role, host: process.env.HOSTNAME||'local' }); }
sock.on('connect', ()=>{ beat(); setInterval(beat,5000); console.log(`❤️  ${id} → ${HUB}`); });
sock.on('aaa/task', t=>{ console.log(`🧩 ${id} task:`, t?.name||t); /* shard handlers can execute here */ });
