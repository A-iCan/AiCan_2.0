const express = require("express"); const app = express(); app.use(express.json());
let counters = { routes:0, errors:0 }; const hist = [];
app.get("/live",  (_req,res)=>res.json({ live:true, ts:new Date().toISOString() }));
app.get("/ready", (_req,res)=>res.json({ ready:true, lanes:(process.env.LANES||"").split(" ").filter(Boolean) }));
app.get("/metrics",(_req,res)=>res.json({ routes:counters.routes, errors:counters.errors, queue:hist.length }));
app.post("/event", (req,res)=>{ hist.push({ ts:Date.now(), evt:req.body }); res.json({ received:true }); });
app.post("/routed",(_req,res)=>{ counters.routes++; res.json({ ok:true }); });
app.use((err,_req,res,_next)=>{ counters.errors++; res.status(500).json({ ok:false, err:String(err) }); });
const PORT = process.env.PORT || 9101; app.listen(PORT, ()=>console.log(`tu-health on :${PORT}`));
