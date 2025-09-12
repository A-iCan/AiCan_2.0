import "./otel.js";
import express from "express";
const app = express();
const START = Date.now();

app.get("/live",  (_,res)=>res.status(200).json({status:"live"}));
app.get("/ready", (_,res)=>res.status(200).json({status:"ready"})); // extend with deps checks
app.get("/metrics",(_,res)=>res.status(200).json({
  uptime_ms: Date.now()-START,
  golden:{latency_ms:0, traffic_rps:0, errors_per_min:0, saturation_pct:0}
}));

const PORT = process.env.PORT || 9004;
app.listen(PORT, ()=>console.log(`[S2-Core] listening ${PORT}`));
