import express from "express";
import { json } from "express";
import { arrangeRouter } from "./routes/arrange.js";
import { simulateRouter } from "./routes/simulate.js";
import { opponentRouter } from "./routes/opponent.js";

const app = express();
app.use(json({ limit: "256kb" }));

app.get("/healthz", (_req, res) => res.json({ ok: true }));

app.use("/api/v1/arrange", arrangeRouter);
app.use("/api/v1/simulate", simulateRouter);
app.use("/api/v1/opponent", opponentRouter);

// Error handler (fail-closed)
app.use((err: any, _req: any, res: any, _next: any) => {
  const code = Number(err?.status) || 500;
  res.status(code).json({ error: { code, message: err?.message || "Internal error" } });
});

const port = process.env.PORT || 8080;
if (process.env.NODE_ENV !== "test") {
  app.listen(port, () => console.log(`[BSX] listening on :${port}`));
}

export default app;

