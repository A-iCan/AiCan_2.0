const express = require("express");
const app = express();

app.get("/live", (req, res) => {
  res.json({ live: true, timestamp: new Date().toISOString() });
});

app.get("/ready", (req, res) => {
  res.json({ ready: true, timestamp: new Date().toISOString() });
});

app.get("/metrics", (req, res) => {
  res.json({ 
    requests_total: 1, 
    uptime_seconds: Math.floor(process.uptime()),
    service: "tu-orchestrator" 
  });
});

const PORT = 9101;
app.listen(PORT, "127.0.0.1", () => {
  console.log(`Tu health service listening on http://127.0.0.1:${PORT}`);
});
