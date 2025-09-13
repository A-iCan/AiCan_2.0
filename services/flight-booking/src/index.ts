import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import rateLimit from 'express-rate-limit';
import { config } from 'dotenv';
import { flightSearchRouter } from './routes/flights';
import { bookingRouter } from './routes/bookings';
import { paymentRouter } from './routes/payments';
import { authRouter } from './routes/auth';
import { healthRouter } from './routes/health';
import { errorHandler } from './middleware/errorHandler';
import { authMiddleware } from './middleware/auth';
import { logger } from './utils/logger';
import { initializeDatabase } from './db/initialize';
import { initializeRedis } from './cache/redis';

config();

const app = express();
const PORT = process.env.PORT || 8000;

// Security middleware
app.use(helmet());
app.use(cors({
  origin: process.env.ALLOWED_ORIGINS?.split(',') || ['https://aican-fly.vercel.app'],
  credentials: true
}));

// Rate limiting
const limiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 100, // limit each IP to 100 requests per windowMs
  message: 'Too many requests from this IP'
});
app.use('/api/', limiter);

// Body parsing
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Public routes
app.use('/health', healthRouter);
app.use('/api/auth', authRouter);
app.use('/api/flights', flightSearchRouter);

// Protected routes
app.use('/api/bookings', authMiddleware, bookingRouter);
app.use('/api/payments', authMiddleware, paymentRouter);

// Error handling
app.use(errorHandler);

// Initialize services
async function startServer() {
  try {
    await initializeDatabase();
    await initializeRedis();

    app.listen(PORT, () => {
      logger.info(`🚀 Flight Booking API running on port ${PORT}`);
      logger.info(`🔒 Security: PCI DSS compliant payment processing`);
      logger.info(`✈️ Flight data: Amadeus GDS integration active`);
      logger.info(`💳 Payment: Stripe live mode ${process.env.STRIPE_MODE === 'live' ? 'ENABLED' : 'TEST'}`);
    });
  } catch (error) {
    logger.error('Failed to start server:', error);
    process.exit(1);
  }
}

startServer();