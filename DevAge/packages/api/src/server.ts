import express from 'express';
import helmet from 'helmet';
import cors from 'cors';
import pinoHttp from 'pino-http';
import { ENV } from './env.js';
import { logger } from './logger.js';
import { analyzeRouter } from './routes/analyze.js';
import { telemetryRouter } from './routes/telemetry.js';

const app = express();

// Security middlewares
app.use(helmet());
app.use(cors({
  origin: ENV.ALLOWED_ORIGIN === '*' ? true : [ENV.ALLOWED_ORIGIN]
}));
app.use(express.json({ limit: '1mb' }));

// Structured logging for all requests
app.use(pinoHttp({ logger }));

// Health check endpoint
app.get('/healthz', (_req, res) => res.json({ ok: true, service: 'bxs-api' }));

// API routes
app.use('/api', analyzeRouter);
app.use('/api', telemetryRouter);

// Global error handler
app.use((err: any, _req: any, res: any, _next: any) => {
  logger.error({ err }, 'unhandled_error');
  res.status(500).json({ error: 'INTERNAL_ERROR' });
});

app.listen(ENV.PORT, () => {
  logger.info({
    port: ENV.PORT,
    env: ENV.NODE_ENV,
    gemini: ENV.GEMINI_API_KEY ? 'enabled' : 'disabled'
  }, 'BXS API Server started');
});
