
import { stripe } from '@/lib/stripe'
import { getSession } from 'next-auth/react'
import { NextApiRequest, NextApiResponse } from 'next'

export async function POST(req: Request) {
  const { priceId } = await req.json()
  const session = await getSession({ req })

  if (!session) {
    return new Response('Unauthorized', { status: 401 })
  }

  const checkoutSession = await stripe.checkout.sessions.create({
    mode: 'subscription',
    payment_method_types: ['card'],
    line_items: [
      {
        price: priceId,
        quantity: 1,
      },
    ],
    success_url: `${process.env.NEXTAUTH_URL}/dashboard`,
    cancel_url: `${process.env.NEXTAUTH_URL}/pricing`,
    customer_email: session.user?.email!,
  })

  return new Response(JSON.stringify({ url: checkoutSession.url }))
}
