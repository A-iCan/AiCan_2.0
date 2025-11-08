import express from 'express';
import { json } from 'body-parser';
import arrangeRouter from './routes/arrange';
import simulateRouter from './routes/simulate';

const app = express();
app.use(json());

app.use('/api/v1/arrange', arrangeRouter);
app.use('/api/v1/simulate', simulateRouter);

// Basic error handler
app.use((err: any, _req: express.Request, res: express.Response, _next: express.NextFunction) => {
  const code = typeof err?.status === 'number' ? err.status : 500;
  res.status(code).send({ error: { message: err?.message ?? 'Internal Error' } });
});

export default app;

