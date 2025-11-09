import express from "express";
import { json } from "express";
import { arrangeRouter } from "./routes/arrange.js";
import { simulateRouter } from "./routes/simulate.js";
import { opponentRouter } from "./routes/opponent.js";
import logger from "./lib/logger.js";

const app = express();
app.use(json({ limit: "256kb" }));

// Request logging middleware
app.use((req, res, next) => {
  const start = Date.now();
  res.on("finish", () => {
    const duration = Date.now() - start;
    logger.info(
      {
        method: req.method,
        path: req.path,
        status: res.statusCode,
        duration_ms: duration,
        user_agent: req.get("user-agent"),
      },
      "HTTP request"
    );
  });
  next();
});

app.get("/healthz", (_req, res) => {
  logger.debug({ endpoint: "/healthz" }, "Health check");
  res.json({ ok: true });
});

app.use("/api/v1/arrange", arrangeRouter);
app.use("/api/v1/simulate", simulateRouter);
app.use("/api/v1/opponent", opponentRouter);

// Error handler (fail-closed)
app.use((err: any, _req: any, res: any, _next: any) => {
  const code = Number(err?.status) || 500;
  logger.error(
    {
      err,
      status: code,
      path: _req.path,
      method: _req.method,
    },
    "Request error"
  );
  res.status(code).json({ error: { code, message: err?.message || "Internal error" } });
});

const port = Number(process.env.PORT) || 8080;
if (process.env.NODE_ENV !== "test") {
  app.listen(port, () => {
    logger.info({ port, env: process.env.NODE_ENV }, "BSX API server started");
  });
}

export default app;

