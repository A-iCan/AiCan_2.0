/**
 * Gumroad Webhook Handler
 * 
 * Handles Gumroad sale notifications for AiCan Read
 * Automates customer onboarding and API token delivery
 * 
 * CG Directive: cg-gumroad-20251029-01
 * Monetization Sprint: Iteration 5+
 */

import { NextRequest, NextResponse } from 'next/server';
import { createHmac } from 'crypto';
import { promises as fs } from 'fs';
import * as path from 'path';

interface GumroadSalePayload {
  seller_id: string;
  product_id: string;
  product_name: string;
  permalink: string;
  product_permalink: string;
  email: string;
  price: string;
  currency: string;
  quantity: string;
  gumroad_fee: string;
  full_name: string;
  purchase_email: string;
  sale_id: string;
  sale_timestamp: string;
  license_key: string;
  custom_fields?: Record<string, string>;
}

/**
 * Verify Gumroad webhook signature
 */
function verifyWebhookSignature(payload: string, signature: string): boolean {
  const secret = process.env.GUMROAD_WEBHOOK_SECRET;
  
  if (!secret) {
    console.warn('⚠️ GUMROAD_WEBHOOK_SECRET not configured - skipping verification');
    return true; // Allow in development
  }
  
  const hmac = createHmac('sha256', secret);
  hmac.update(payload);
  const computed = hmac.digest('hex');
  
  return computed === signature;
}

/**
 * Generate API token for customer
 */
async function generateCustomerToken(
  email: string,
  plan: 'starter' | 'pro',
  saleId: string
): Promise<string> {
  // Generate secure random token
  const randomBytes = crypto.getRandomValues(new Uint8Array(32));
  const token = Array.from(randomBytes, b => b.toString(16).padStart(2, '0')).join('');
  
  // Save to customer database
  const customerData = {
    email,
    plan,
    token,
    saleId,
    createdAt: new Date().toISOString(),
    status: 'active',
    uploadCount: 0,
    uploadLimit: plan === 'starter' ? 10 : -1 // -1 = unlimited
  };
  
  const dbPath = '/Users/nguythe/DevAge/outcome_locks/customers.jsonl';
  await fs.appendFile(
    dbPath,
    JSON.stringify(customerData) + '\n'
  );
  
  return token;
}

/**
 * Send welcome email with deliverables
 */
async function sendWelcomeEmail(
  email: string,
  plan: 'starter' | 'pro',
  token: string
): Promise<void> {
  // TODO: Integrate with email service (SendGrid, Resend, etc.)
  // For now, log to outcome_locks for manual sending
  
  const emailData = {
    to: email,
    subject: `Welcome to AiCan Read ${plan.charAt(0).toUpperCase() + plan.slice(1)}! 🎬`,
    body: `
Hi there!

Thank you for purchasing AiCan Read ${plan.charAt(0).toUpperCase() + plan.slice(1)}!

Your API Token: ${token}

Deliverables:
📦 Extension: https://aican.app/downloads/extension-v2.5.zip
📚 Quickstart Guide: https://aican.app/docs/quickstart.pdf

Next Steps:
1. Download and install the Chrome extension
2. Configure with your API token
3. Follow the Quickstart Guide for YouTube OAuth setup
4. Create your first AI-powered video!

Support:
Reply to support@aican.app for any questions.
${plan === 'pro' ? 'As a Pro member, you get priority 24h response!' : ''}

Happy creating!
The AiCan Team
    `.trim(),
    timestamp: new Date().toISOString()
  };
  
  const emailQueuePath = '/Users/nguythe/DevAge/outcome_locks/email_queue.jsonl';
  await fs.appendFile(
    emailQueuePath,
    JSON.stringify(emailData) + '\n'
  );
  
  console.log(`📧 Welcome email queued for ${email}`);
}

/**
 * Log revenue event
 */
async function logRevenueEvent(sale: GumroadSalePayload): Promise<void> {
  const revenueEvent = {
    ts: new Date().toISOString(),
    event: 'gumroad_sale',
    saleId: sale.sale_id,
    email: sale.email,
    product: sale.product_name,
    price: parseFloat(sale.price),
    currency: sale.currency,
    plan: sale.product_name.includes('Starter') ? 'starter' : 'pro'
  };
  
  const revenuePath = '/Users/nguythe/DevAge/outcome_locks/revenue_events.jsonl';
  await fs.appendFile(
    revenuePath,
    JSON.stringify(revenueEvent) + '\n'
  );
  
  console.log(`💰 Revenue event logged: ${sale.price} ${sale.currency}`);
}

/**
 * POST /api/gumroad-webhook
 * 
 * Handles Gumroad sale notifications
 */
export async function POST(req: NextRequest) {
  try {
    const rawBody = await req.text();
    const signature = req.headers.get('x-gumroad-signature') || '';
    
    // Verify webhook signature
    if (!verifyWebhookSignature(rawBody, signature)) {
      return NextResponse.json(
        { error: 'Invalid webhook signature' },
        { status: 401 }
      );
    }
    
    // Parse sale data
    const sale: GumroadSalePayload = JSON.parse(rawBody);
    
    console.log(`🎉 New Gumroad sale: ${sale.sale_id}`);
    console.log(`   Product: ${sale.product_name}`);
    console.log(`   Email: ${sale.email}`);
    console.log(`   Price: ${sale.price} ${sale.currency}`);
    
    // Determine plan
    const plan: 'starter' | 'pro' = sale.product_name.toLowerCase().includes('starter')
      ? 'starter'
      : 'pro';
    
    // Generate API token
    const token = await generateCustomerToken(sale.email, plan, sale.sale_id);
    
    // Send welcome email
    await sendWelcomeEmail(sale.email, plan, token);
    
    // Log revenue event
    await logRevenueEvent(sale);
    
    // Post to bus
    const busEvent = {
      type: 'REVENUE',
      correlation_id: `gumroad-sale-${sale.sale_id}`,
      from: 'Gumroad_Webhook',
      to: ['CU', 'CC', 'CG', 'TU'],
      ts: new Date().toISOString(),
      body: {
        event: 'first_paid_customer',
        sale_id: sale.sale_id,
        plan,
        revenue: parseFloat(sale.price),
        email: sale.email
      }
    };
    
    // Log to outcome_locks for bus pickup
    const busPath = '/Users/nguythe/DevAge/outcome_locks/bus_events.jsonl';
    await fs.appendFile(busPath, JSON.stringify(busEvent) + '\n');
    
    return NextResponse.json({
      success: true,
      message: 'Sale processed successfully',
      token: token.substring(0, 8) + '...' // Don't expose full token in response
    });
    
  } catch (error: any) {
    console.error('Gumroad webhook error:', error);
    return NextResponse.json(
      { error: error.message || 'Webhook processing failed' },
      { status: 500 }
    );
  }
}

/**
 * GET /api/gumroad-webhook
 * 
 * Health check endpoint
 */
export async function GET() {
  return NextResponse.json({
    status: 'ready',
    service: 'gumroad-webhook',
    timestamp: new Date().toISOString()
  });
}

