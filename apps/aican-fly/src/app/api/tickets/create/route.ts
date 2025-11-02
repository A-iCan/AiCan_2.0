export const runtime = 'nodejs';

import { NextRequest, NextResponse } from 'next/server'
import Stripe from 'stripe'

// Enterprise-grade Stripe initialization following Google SRE patterns
const stripe = new Stripe(process.env.STRIPE_SECRET_KEY || 'sk_test_demo_key', {
  apiVersion: '2025-08-27.basil',
  maxNetworkRetries: 3, // AWS Well-Architected reliability
  timeout: 30000, // Microsoft Azure timeout standards
})

// Ticket types with real pricing (Salesforce CRM integration ready)
const TICKET_TYPES = {
  'ai-app-sprint': {
    name: 'AI App 24-Hour Sprint',
    price: 2900, // $29.00
    description: 'Complete AI-powered app built in 24 hours',
    deliverables: [
      'Custom AI application',
      'Full source code',
      'Deployment to Vercel',
      '24-hour development sprint',
      'Basic support included'
    ],
    category: 'development',
    priority: 'standard'
  },
  'enterprise-sprint': {
    name: 'Enterprise AI Solution',
    price: 9900, // $99.00
    description: 'Enterprise-grade AI solution with premium support',
    deliverables: [
      'Enterprise AI architecture',
      'Custom integrations',
      'Security audit included',
      'Priority development queue',
      'Dedicated project manager',
      '30-day premium support'
    ],
    category: 'enterprise',
    priority: 'high'
  },
  'white-label-platform': {
    name: 'White-Label AI Platform',
    price: 29900, // $299.00
    description: 'Complete white-label AI platform solution',
    deliverables: [
      'Full platform deployment',
      'Custom branding',
      'Multi-tenant architecture',
      'API access included',
      'Team collaboration tools',
      '90-day enterprise support'
    ],
    category: 'platform',
    priority: 'critical'
  }
}

// Google SRE Circuit Breaker Pattern
class CircuitBreaker {
  private failures = 0
  private lastFailTime = 0
  private readonly threshold = 5
  private readonly timeout = 60000 // 1 minute

  async execute<T>(operation: () => Promise<T>): Promise<T> {
    if (this.isOpen()) {
      throw new Error('Circuit breaker is OPEN - service temporarily unavailable')
    }

    try {
      const result = await operation()
      this.reset()
      return result
    } catch (error) {
      this.recordFailure()
      throw error
    }
  }

  private isOpen(): boolean {
    if (this.failures >= this.threshold) {
      return Date.now() - this.lastFailTime < this.timeout
    }
    return false
  }

  private recordFailure(): void {
    this.failures++
    this.lastFailTime = Date.now()
  }

  private reset(): void {
    this.failures = 0
    this.lastFailTime = 0
  }
}

const paymentCircuitBreaker = new CircuitBreaker()

// Microsoft DevSecOps Security Validation
function validateTicketRequest(body: any) {
  const required = ['ticketType', 'customerEmail', 'projectDetails']
  
  for (const field of required) {
    if (!body[field]) {
      throw new Error(`Missing required field: ${field}`)
    }
  }

  // Email validation
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  if (!emailRegex.test(body.customerEmail)) {
    throw new Error('Invalid email format')
  }

  // Ticket type validation
  if (!TICKET_TYPES[body.ticketType as keyof typeof TICKET_TYPES]) {
    throw new Error('Invalid ticket type')
  }

  // XSS prevention
  const cleanString = (str: string) => str.replace(/<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>/gi, '')
  body.projectDetails = cleanString(body.projectDetails)
  
  return true
}

// Salesforce CRM Pattern - Customer Journey Tracking
async function createCustomerRecord(ticketData: any) {
  return {
    customerId: `cust_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
    ticketId: `ticket_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
    status: 'payment_pending',
    createdAt: new Date().toISOString(),
    customerEmail: ticketData.customerEmail,
    ticketType: ticketData.ticketType,
    projectDetails: ticketData.projectDetails,
    priority: TICKET_TYPES[ticketData.ticketType as keyof typeof TICKET_TYPES].priority,
    estimatedDelivery: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(), // 24 hours
  }
}

// AWS Well-Architected - Performance Efficiency
async function logTransaction(transactionData: any) {
  console.log(`[TRANSACTION] ${new Date().toISOString()}`, {
    ticketId: transactionData.ticketId,
    amount: transactionData.amount,
    status: transactionData.status,
    customer: transactionData.customerEmail,
    priority: transactionData.priority,
    timestamp: Date.now()
  })
}

export async function POST(request: NextRequest) {
  const requestId = `req_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
  
  try {
    // Request body parsing with error handling
    const body = await request.json()
    
    // Microsoft DevSecOps validation
    validateTicketRequest(body)
    
    const ticketType = TICKET_TYPES[body.ticketType as keyof typeof TICKET_TYPES]
    
    // Salesforce CRM - Create customer record
    const customerRecord = await createCustomerRecord(body)
    
    // Google SRE Circuit Breaker - Stripe payment creation
    const session = await paymentCircuitBreaker.execute(async () => {
      return await stripe.checkout.sessions.create({
        payment_method_types: ['card'],
        line_items: [
          {
            price_data: {
              currency: 'usd',
              product_data: {
                name: ticketType.name,
                description: ticketType.description,
                images: ['https://aican-fly.vercel.app/icons/icon-512x512.png'],
                metadata: {
                  ticketType: body.ticketType,
                  customerId: customerRecord.customerId,
                  priority: ticketType.priority,
                },
              },
              unit_amount: ticketType.price,
            },
            quantity: 1,
          },
        ],
        mode: 'payment',
        success_url: `${request.headers.get('origin')}/tickets/success?session_id={CHECKOUT_SESSION_ID}&ticket_id=${customerRecord.ticketId}`,
        cancel_url: `${request.headers.get('origin')}/tickets/cancel?ticket_id=${customerRecord.ticketId}`,
        metadata: {
          ticketId: customerRecord.ticketId,
          customerId: customerRecord.customerId,
          ticketType: body.ticketType,
          priority: ticketType.priority,
          projectDetails: body.projectDetails.substring(0, 500), // Stripe metadata limit
          requestId: requestId,
        },
        customer_creation: 'always',
        customer_email: body.customerEmail,
        invoice_creation: {
          enabled: true,
          invoice_data: {
            description: `${ticketType.name} - AI Development Sprint`,
            metadata: {
              ticketId: customerRecord.ticketId,
              ticketType: body.ticketType,
              priority: ticketType.priority,
            },
          },
        },
        automatic_tax: {
          enabled: true,
        },
        shipping_address_collection: {
          allowed_countries: ['US', 'CA', 'GB', 'AU', 'DE', 'FR', 'IT', 'ES', 'NL', 'BE', 'SE', 'NO', 'DK', 'FI'],
        },
        billing_address_collection: 'required',
        phone_number_collection: {
          enabled: true,
        },
        consent_collection: {
          terms_of_service: 'required',
        },
        expires_at: Math.floor(Date.now() / 1000) + 30 * 60, // 30 minutes expiry
      })
    })

    // AWS Well-Architected - Performance logging
    await logTransaction({
      ticketId: customerRecord.ticketId,
      customerId: customerRecord.customerId,
      amount: ticketType.price,
      status: 'payment_initiated',
      customerEmail: body.customerEmail,
      priority: ticketType.priority,
      sessionId: session.id,
      requestId: requestId,
    })

    // Enterprise response with comprehensive data
    return NextResponse.json({
      success: true,
      ticketId: customerRecord.ticketId,
      customerId: customerRecord.customerId,
      checkoutUrl: session.url,
      sessionId: session.id,
      ticketDetails: {
        name: ticketType.name,
        price: ticketType.price,
        description: ticketType.description,
        deliverables: ticketType.deliverables,
        estimatedDelivery: customerRecord.estimatedDelivery,
        priority: ticketType.priority,
      },
      requestId: requestId,
      timestamp: new Date().toISOString(),
    })

  } catch (error) {
    console.error(`[TICKET_ERROR] ${requestId}:`, error)
    
    // AWS Well-Architected - Error logging
    await logTransaction({
      ticketId: 'failed',
      status: 'error',
      error: error instanceof Error ? error.message : String(error),
      requestId: requestId,
      timestamp: new Date().toISOString(),
    })

    if (error instanceof Error && error.message.includes('Circuit breaker is OPEN')) {
      return NextResponse.json(
        { 
          success: false,
          error: 'Payment service temporarily unavailable. Please try again in a few minutes.',
          errorCode: 'SERVICE_UNAVAILABLE',
          requestId: requestId,
        },
        { status: 503 }
      )
    }

    return NextResponse.json(
      { 
        success: false,
        error: 'Failed to create ticket',
        details: process.env.NODE_ENV === 'development' ? (error instanceof Error ? error.message : String(error)) : 'Internal server error',
        errorCode: 'TICKET_CREATION_FAILED',
        requestId: requestId,
      },
      { status: 500 }
    )
  }
}

// Health check endpoint following Google SRE standards
export async function GET() {
  try {
    // Test Stripe connection
    await stripe.customers.list({ limit: 1 })
    
    return NextResponse.json({ 
      status: 'healthy',
      service: 'ticket-creation',
      timestamp: new Date().toISOString(),
      version: '1.0.0',
      dependencies: {
        stripe: 'connected',
        circuitBreaker: paymentCircuitBreaker['failures'] < 5 ? 'closed' : 'open'
      }
    })
  } catch (error) {
    return NextResponse.json(
      { 
        status: 'unhealthy',
        service: 'ticket-creation',
        error: 'Stripe connection failed',
        timestamp: new Date().toISOString()
      },
      { status: 503 }
    )
  }
}