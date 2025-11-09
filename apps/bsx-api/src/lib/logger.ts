import pino from 'pino';

/**
 * Production-grade structured logger for Google Cloud Run
 * 
 * This logger emits JSON logs that Cloud Logging automatically parses,
 * enabling structured queries and integration with Cloud Error Reporting.
 * 
 * Usage:
 *   import logger from './lib/logger';
 *   logger.info({ user_id: 123, action: 'login' }, 'User logged in');
 *   logger.error(err, 'Database connection failed');
 */
const logger = pino({
  level: process.env.LOG_LEVEL || 'info',
  formatters: {
    level: (label) => {
      return { severity: label.toUpperCase() };
    },
  },
  timestamp: pino.stdTimeFunctions.isoTime,
  // Ensure errors include stack traces for Cloud Error Reporting
  serializers: {
    err: pino.stdSerializers.err,
  },
});

export default logger;

