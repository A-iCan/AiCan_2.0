import Stripe from 'stripe';

// Server-side Stripe client initialization
export const getStripeServer = () => {
  if (!process.env.STRIPE_SECRET_KEY) {
    console.error("FATAL: STRIPE_SECRET_KEY environment variable is not set.");
    throw new Error("Stripe configuration error.");
  }

  return new Stripe(process.env.STRIPE_SECRET_KEY, {
    apiVersion: '2024-06-20', // Use latest stable version
    appInfo: {
      name: 'AiCan Fly App (T6)',
      version: '2.0.0',
    },
  });
};