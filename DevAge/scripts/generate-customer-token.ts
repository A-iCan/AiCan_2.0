#!/usr/bin/env tsx
/**
 * Generate Customer API Token
 * 
 * For concierge MVP - manually generate tokens for early customers
 * Later: Automate via Gumroad webhook
 */

import { promises as fs } from 'fs';
import { createHash } from 'crypto';

interface CustomerRecord {
  email: string;
  plan: 'starter' | 'pro';
  token: string;
  saleId?: string;
  createdAt: string;
  status: 'active' | 'inactive' | 'cancelled';
  uploadCount: number;
  uploadLimit: number;
}

async function generateToken(
  email: string,
  plan: 'starter' | 'pro',
  duration: number = 30
): Promise<void> {
  console.log('🔑 Generating Customer API Token');
  console.log('==================================');
  console.log('');
  console.log(`Email: ${email}`);
  console.log(`Plan: ${plan}`);
  console.log(`Duration: ${duration} days`);
  console.log('');
  
  // Generate secure token
  const randomBytes = crypto.getRandomValues(new Uint8Array(32));
  const token = Array.from(randomBytes, b => b.toString(16).padStart(2, '0')).join('');
  
  // Create customer record
  const customer: CustomerRecord = {
    email,
    plan,
    token,
    createdAt: new Date().toISOString(),
    status: 'active',
    uploadCount: 0,
    uploadLimit: plan === 'starter' ? 10 : -1 // -1 = unlimited for pro
  };
  
  // Save to customer database
  const dbPath = '/Users/nguythe/DevAge/outcome_locks/customers.jsonl';
  await fs.appendFile(dbPath, JSON.stringify(customer) + '\n');
  
  console.log('✅ Customer token generated!');
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log(`Token: ${token}`);
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('');
  console.log('Next steps:');
  console.log(`  1. Email this token to: ${email}`);
  console.log('  2. Include extension ZIP and quickstart guide');
  console.log('  3. Provide support contact info');
  console.log('');
  console.log('Email template:');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log(`
Subject: Welcome to AiCan Read ${plan.charAt(0).toUpperCase() + plan.slice(1)}! 🎬

Hi there!

Thank you for your purchase!

Your API Token: ${token}

Deliverables:
📦 Extension: [Attach aican-read-extension-v2.5.zip]
📚 Quickstart: [Attach QUICKSTART_GUIDE.pdf]

Setup:
1. Install the Chrome extension
2. Configure your API token
3. Set up YouTube OAuth (guide included)
4. Create your first video!

Questions? Reply to this email.

The AiCan Team
  `.trim());
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('');
  
  // Log to revenue events
  await fs.appendFile(
    '/Users/nguythe/DevAge/outcome_locks/revenue_events.jsonl',
    JSON.stringify({
      ts: new Date().toISOString(),
      event: 'manual_token_generation',
      email,
      plan,
      token: token.substring(0, 8) + '...' // Partial for logging
    }) + '\n'
  );
}

// CLI
const args = process.argv.slice(2);
const email = args.find(a => a.includes('@')) || 'customer@example.com';
const plan = args.includes('--pro') ? 'pro' : 'starter';
const duration = parseInt(args.find(a => a.startsWith('--duration='))?.split('=')[1] || '30');

generateToken(email, plan, duration).catch(console.error);

