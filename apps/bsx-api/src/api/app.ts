import express from "express";
import helmet from "helmet";
import rateLimit from "express-rate-limit";
import arrangeRouter from "./routes/arrange";
import simulateRouter from "./routes/simulate";
import opponentRouter from "./routes/opponent";
import { apiKeyAuth } from "./middleware/apiKey";

const app = express();
app.use(helmet());
app.use(express.json({ limit: "64kb" }));
app.use(rateLimit({ windowMs: 15 * 60 * 1000, max: 600 }));

// Health check endpoint (no auth required)
app.get("/healthz", (_req, res) => res.json({ ok: true, service: "bsx-api", timestamp: new Date().toISOString() }));
app.get("/ready", (_req, res) => res.json({ ready: true, service: "bsx-api", timestamp: new Date().toISOString() }));

app.use(apiKeyAuth);

app.use("/api/v1/arrange", arrangeRouter);
app.use("/api/v1/simulate", simulateRouter);
app.use("/api/v1/opponent", opponentRouter);

app.use((err: any, _req: express.Request, res: express.Response, _next: express.NextFunction) => {
  const status = err.status || 400;
  res.status(status).json({ error: err.message || "Bad Request" });
});

export default app;

