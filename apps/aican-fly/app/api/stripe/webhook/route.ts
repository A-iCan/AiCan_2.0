import { NextRequest, NextResponse } from 'next/server'
import Stripe from 'stripe'

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!)
const webhookSecret = process.env.STRIPE_WEBHOOK_SECRET!

export async function POST(request: NextRequest) {
  const body = await request.text()
  const signature = request.headers.get('stripe-signature')!

  let event: Stripe.Event

  try {
    if (webhookSecret) {
      event = stripe.webhooks.constructEvent(body, signature, webhookSecret)
    } else {
      event = JSON.parse(body)
    }
  } catch (error: any) {
    console.error('Webhook signature verification failed:', error.message)
    return NextResponse.json({ error: 'Invalid signature' }, { status: 400 })
  }

  // Handle the event
  switch (event.type) {
    case 'payment_intent.succeeded':
      const paymentIntent = event.data.object as Stripe.PaymentIntent
      console.log('✅ Payment succeeded:', paymentIntent.id)

      // TODO: Update booking status, send confirmation email
      await handleSuccessfulPayment(paymentIntent)
      break

    case 'payment_intent.payment_failed':
      const failedPayment = event.data.object as Stripe.PaymentIntent
      console.log('❌ Payment failed:', failedPayment.id)

      // TODO: Handle failed payment, notify user
      await handleFailedPayment(failedPayment)
      break

    default:
      console.log(`Unhandled event type: ${event.type}`)
  }

  return NextResponse.json({ received: true })
}

async function handleSuccessfulPayment(paymentIntent: Stripe.PaymentIntent) {
  // Implementation for successful payment processing
  console.log('Processing successful payment for flight:', paymentIntent.metadata.flight_id)
}

async function handleFailedPayment(paymentIntent: Stripe.PaymentIntent) {
  // Implementation for failed payment handling
  console.log('Handling failed payment for flight:', paymentIntent.metadata.flight_id)
}