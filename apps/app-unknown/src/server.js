import express from "express";
const app = express();
app.get("/live",  (req,res)=>res.json({status:"live"}));
app.get("/ready", (req,res)=>res.json({status:"ready"}));
app.get("/metrics",(req,res)=>res.type("text/plain").send("# HELP app_info Application info\n# TYPE app_info gauge\napp_info{version=\"v7.5\"} 1\n"));
const PORT = process.env.PORT || 3000;
app.listen(PORT, ()=>console.log("up on", PORT));
  