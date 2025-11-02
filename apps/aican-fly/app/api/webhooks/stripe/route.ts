/**
 * Stripe Webhook API Endpoint
 * Handles secure webhook processing for iRAD Commerce Evolution
 */

import { NextRequest } from 'next/server';
import { handleStripeWebhook } from '../../../../lib/irad/webhook-handler';
import { initializeTelemetry } from '../../../../lib/irad/telemetry';

// Initialize telemetry on module load
initializeTelemetry();

export async function POST(request: NextRequest) {
  return await handleStripeWebhook(request);
}

// Configure Next.js to handle raw body for webhook signature verification
export const runtime = 'nodejs';
export const preferredRegion = 'auto';