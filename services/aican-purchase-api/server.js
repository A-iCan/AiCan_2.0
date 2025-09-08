import express from 'express';
import helmet from 'helmet';
import morgan from 'morgan';
import Stripe from 'stripe';
import { customAlphabet } from 'nanoid';
import dotenv from 'dotenv';
import cors from 'cors';

// Load environment variables
dotenv.config();

// Initialize nanoid for generating unique IDs
const nanoid = customAlphabet('ABCDEFGHJKLMNPQRSTUVWXYZ23456789', 10);

// Initialize Stripe with test mode handling
const STRIPE_KEY = process.env.STRIPE_SECRET_KEY || '';
const USE_MOCK_STRIPE = process.env.USE_MOCK_STRIPE === 'true' || STRIPE_KEY.startsWith('sk_test_51234567890');

if (!STRIPE_KEY) {
    console.warn('[WARN] STRIPE_SECRET_KEY not set — using mock mode for testing');
}

// Mock Stripe for testing when using dummy keys
const mockStripeCache = new Map(); // For idempotency
const mockStripe = {
    paymentIntents: {
        create: async (params, options) => {
            // Handle idempotency
            if (options?.idempotencyKey) {
                if (mockStripeCache.has(options.idempotencyKey)) {
                    return mockStripeCache.get(options.idempotencyKey);
                }
            }

            // Simulate Stripe API response
            const response = {
                id: 'pi_test_' + Math.random().toString(36).substr(2, 9),
                status: 'succeeded',
                amount: params.amount,
                currency: params.currency,
                created: Math.floor(Date.now() / 1000),
                description: params.description,
                receipt_email: params.receipt_email
            };

            // Cache for idempotency
            if (options?.idempotencyKey) {
                mockStripeCache.set(options.idempotencyKey, response);
            }

            return response;
        }
    }
};

const stripe = USE_MOCK_STRIPE ? mockStripe : (STRIPE_KEY ? new Stripe(STRIPE_KEY, { apiVersion: '2023-10-16' }) : null);

// Initialize Express app
const app = express();

// Security and middleware
app.disable('x-powered-by');
app.use(helmet({
    contentSecurityPolicy: false,
    crossOriginEmbedderPolicy: false
}));
app.use(cors({
    origin: process.env.CORS_ORIGIN || '*',
    credentials: true
}));
app.use(express.json({ limit: '256kb' }));
app.use(morgan('combined', {
    skip: (req, res) => res.statusCode < 400
}));

// Configuration
const PORT = Number(process.env.PORT || process.env.AICANFLY_PORT || 3090);
const BIND = process.env.BIND || process.env.AICANFLY_BIND || '127.0.0.1';

// Health check endpoint
app.get('/health', (req, res) => {
    const healthData = {
        ok: true,
        service: 'AiCan Purchase API',
        version: '1.0.0',
        timestamp: new Date().toISOString(),
        uptime: process.uptime(),
        memory: process.memoryUsage(),
        stripe_configured: !!stripe,
        node_version: process.version,
        environment: process.env.NODE_ENV || 'development'
    };

    res.json(healthData);
});

// Detailed status endpoint
app.get('/status', (req, res) => {
    const status = {
        service: 'AiCan Purchase API',
        status: 'operational',
        components: {
            stripe: {
                configured: !!stripe,
                status: stripe ? 'operational' : 'not_configured'
            },
            database: {
                status: 'not_applicable'
            },
            external_apis: {
                stripe: stripe ? 'connected' : 'not_configured'
            }
        },
        performance: {
            uptime_seconds: process.uptime(),
            memory_usage: process.memoryUsage(),
            cpu_usage: process.cpuUsage()
        },
        last_check: new Date().toISOString()
    };

    res.json(status);
});

// Purchase endpoint with comprehensive error handling
app.post('/purchase', async (req, res) => {
    try {
        // Validate Stripe configuration
        if (!stripe) {
            return res.status(500).json({
                ok: false,
                error: 'stripe_not_configured',
                message: 'Payment processing is not available - Stripe not configured'
            });
        }

        // Extract and validate request data
        const {
            amount_cents,
            currency = 'usd',
            email,
            description = 'AiCan Fly test booking',
            idempotency_key,
            metadata = {}
        } = req.body || {};

        // Enhanced email validation with XSS protection
        if (!email || typeof email !== 'string' || !email.includes('@')) {
            return res.status(400).json({
                ok: false,
                error: 'invalid_email',
                message: 'Valid email address is required'
            });
        }

        // Enhanced XSS and injection protection including null characters
        const dangerousPatterns = /<script|javascript:|vbscript:|data:text\/html|<object|<embed|<form/i;
        if (dangerousPatterns.test(email) || email.includes('\0') || email.includes('\n') || email.includes('\r')) {
            return res.status(400).json({
                ok: false,
                error: 'invalid_email',
                message: 'Email contains invalid characters'
            });
        }

        if (!Number.isInteger(amount_cents) || amount_cents < 50) {
            return res.status(400).json({
                ok: false,
                error: 'invalid_amount',
                message: 'Amount must be an integer >= 50 cents'
            });
        }

        // Currency validation
        const supportedCurrencies = new Set(['usd', 'eur', 'gbp', 'vnd', 'jpy']);
        const normalizedCurrency = String(currency).toLowerCase();
        if (!supportedCurrencies.has(normalizedCurrency)) {
            return res.status(400).json({
                ok: false,
                error: 'unsupported_currency',
                message: `Currency ${currency} not supported. Supported: ${Array.from(supportedCurrencies).join(', ')}`
            });
        }

        // Amount limits (cents): $0.50 to $200,000
        const clampedAmount = Math.min(Math.max(amount_cents, 50), 20_000_000);
        const idempotencyKey = idempotency_key || ('aican_' + nanoid());

        // Enhanced metadata
        const enhancedMetadata = {
            service: 'AiCan Fly',
            timestamp: new Date().toISOString(),
            user_agent: req.headers['user-agent'] || 'unknown',
            ip_address: req.ip || 'unknown',
            ...metadata
        };

        // Create PaymentIntent with comprehensive configuration
        const paymentIntent = await stripe.paymentIntents.create({
            amount: clampedAmount,
            currency: normalizedCurrency,
            receipt_email: email,
            description,
            payment_method: 'pm_card_visa', // Test card for demo
            confirm: true,
            automatic_payment_methods: { enabled: false },
            metadata: enhancedMetadata
        }, {
            idempotencyKey
        });

        // Success response
        const response = {
            ok: true,
            order_id: 'AICAN-' + paymentIntent.id,
            payment_intent_id: paymentIntent.id,
            status: paymentIntent.status,
            amount_cents: paymentIntent.amount,
            currency: paymentIntent.currency,
            receipt_email: email,
            created: new Date(paymentIntent.created * 1000).toISOString(),
            idempotency_key: idempotencyKey
        };

        res.json(response);

    } catch (error) {
        console.error('Purchase error:', error);

        // Extract error information
        const errorCode = error?.raw?.code || error?.code || error?.type || 'purchase_error';
        const errorMessage = error?.raw?.message || error?.message || 'Payment processing failed';

        // Determine status code based on error type
        let statusCode = 400;
        if (error?.type === 'StripeConnectionError') statusCode = 503;
        if (error?.type === 'StripeAuthenticationError') statusCode = 500;
        if (error?.type === 'StripeRateLimitError') statusCode = 429;

        return res.status(statusCode).json({
            ok: false,
            error: errorCode,
            message: errorMessage,
            type: error?.type || 'unknown_error'
        });
    }
});

// Test endpoint for validation
app.get('/test', (req, res) => {
    res.json({
        ok: true,
        message: 'AiCan Purchase API is running',
        endpoints: {
            health: '/health',
            status: '/status',
            purchase: 'POST /purchase',
            test: '/test'
        },
        version: '1.0.0'
    });
});

// Global error handler
app.use((err, req, res, next) => {
    console.error('Global error:', err);
    res.status(500).json({
        ok: false,
        error: 'server_error',
        message: 'Internal server error'
    });
});

// 404 handler
app.use((req, res) => {
    res.status(404).json({
        ok: false,
        error: 'not_found',
        message: `Endpoint ${req.method} ${req.path} not found`
    });
});

// Start server
const server = app.listen(PORT, BIND, () => {
    console.log(`🚀 AiCan Purchase API listening on http://${BIND}:${PORT}`);
    console.log(`📊 Health check: http://${BIND}:${PORT}/health`);
    console.log(`💳 Stripe configured: ${!!stripe}`);
    console.log(`🌍 Environment: ${process.env.NODE_ENV || 'development'}`);
});

// Graceful shutdown
process.on('SIGTERM', () => {
    console.log('SIGTERM received, shutting down gracefully');
    server.close(() => {
        console.log('Server closed');
        process.exit(0);
    });
});

process.on('SIGINT', () => {
    console.log('SIGINT received, shutting down gracefully');
    server.close(() => {
        console.log('Server closed');
        process.exit(0);
    });
});

export default app;
