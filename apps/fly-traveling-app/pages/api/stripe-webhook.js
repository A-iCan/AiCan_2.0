export const config = { api: { bodyParser: false } } // Stripe needs raw body
export default async function handler(req, res) {
  // TODO: verify signature with STRIPE_WEBHOOK_SECRET then persist order
  res.status(200).json({ok:true})
}