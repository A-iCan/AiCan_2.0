const express = require("express");
const helmet  = require("helmet");
const morgan  = require("morgan");
const Stripe  = require("stripe");
const cors    = require("cors");
const { customAlphabet } = require("nanoid");

const nanoid = customAlphabet("ABCDEFGHJKLMNPQRSTUVWXYZ23456789", 16);
const STRIPE_KEY = process.env.STRIPE_SECRET_KEY || "";
const WEBHOOK_SECRET = process.env.STRIPE_WEBHOOK_SECRET || "";
const stripe = STRIPE_KEY ? new Stripe(STRIPE_KEY, { apiVersion: "2023-10-16" }) : null;

const app = express();
app.disable("x-powered-by");
app.use(helmet({ contentSecurityPolicy: false }));
app.use(cors({ origin: false }));
app.use(express.json({ limit: "512kb" }));
app.use(morgan("combined", { skip: (_req, res) => res.statusCode < 400 }));

const PORT = Number(process.env.AICANFLY_PORT || 3090);
const BIND = process.env.AICANFLY_BIND || "127.0.0.1";

/** Health */
app.get("/health", (_req, res) => res.json({ ok:true, service:"AiCanFly", ts:new Date().toISOString() }));

/** TEST purchase (server-side PaymentIntent) — OK in TEST only */
app.post("/purchase", async (req, res) => {
  try {
    if (!stripe) return res.status(500).json({ ok:false, error:"stripe_not_configured" });
    const { amount_cents, currency="usd", email, description="AiCan Fly demo", idempotency_key } = req.body || {};
    if (!email || !Number.isInteger(amount_cents)) return res.status(400).json({ ok:false, error:"invalid_input" });
    const whitelist = new Set(["usd","eur","gbp","vnd","jpy"]); if (!whitelist.has(String(currency).toLowerCase())) return res.status(400).json({ ok:false, error:"unsupported_currency" });
    const amt = Math.min(Math.max(amount_cents, 100), 20_000_000);
    const idem = idempotency_key || ("aican_" + nanoid());
    const params = {
      amount: amt,
      currency: currency.toLowerCase(),
      receipt_email: email,
      description,
      automatic_payment_methods: { enabled: true }
    };
    // In test: confirm immediately with test PM; in live, return PI for client-side confirmation
    if (STRIPE_KEY.startsWith("sk_test_")) { params.payment_method = "pm_card_visa"; params.confirm = true; }
    const pi = await stripe.paymentIntents.create(params, { idempotencyKey: idem });
    return res.json({ ok:true, orderId:"AICAN-"+pi.id, status:pi.status, amount_cents:pi.amount, currency:pi.currency });
  } catch (err) {
    const code = err?.raw?.code || err?.code || "purchase_error"; const msg = err?.raw?.message || err?.message || "error";
    return res.status(400).json({ ok:false, error: code, message: msg });
  }
});

/** LIVE purchase (Stripe Checkout): returns hosted URL for user to complete payment */
app.post("/checkout/create", async (req, res) => {
  try {
    if (!stripe) return res.status(500).json({ ok:false, error:"stripe_not_configured" });
    const { amount_cents, currency="usd", email, description="AiCan Fly booking", success_url, cancel_url, idempotency_key } = req.body || {};
    if (!email || !Number.isInteger(amount_cents)) return res.status(400).json({ ok:false, error:"invalid_input" });
    const whitelist = new Set(["usd","eur","gbp","vnd","jpy"]); if (!whitelist.has(String(currency).toLowerCase())) return res.status(400).json({ ok:false, error:"unsupported_currency" });
    const amt  = Math.min(Math.max(amount_cents, 100), 20_000_000);
    const idem = idempotency_key || ("aican_" + nanoid());
    const session = await stripe.checkout.sessions.create({
      mode: "payment",
      customer_email: email,
      line_items: [{ quantity: 1, price_data: { currency: currency.toLowerCase(), unit_amount: amt, product_data: { name: description } } }],
      success_url: success_url || "http://localhost:3090/health?status=success",
      cancel_url: cancel_url || "http://localhost:3090/health?status=cancel"
    }, { idempotencyKey: idem });
    return res.json({ ok:true, checkout_url: session.url, session_id: session.id });
  } catch (err) {
    const code = err?.raw?.code || err?.code || "checkout_error"; const msg = err?.raw?.message || err?.message || "error";
    return res.status(400).json({ ok:false, error: code, message: msg });
  }
});

/** (Optional) Webhook to fulfill orders from Checkout */
app.post("/webhook", express.raw({ type: "application/json" }), (req, res) => {
  try {
    if (!WEBHOOK_SECRET) return res.status(200).send(); // noop if not configured
    const sig = req.headers["stripe-signature"];
    const event = stripe.webhooks.constructEvent(req.body, sig, WEBHOOK_SECRET);
    if (event.type === "checkout.session.completed") {
      // TODO: mark order paid, write to Notion, trigger itinerary build
      console.log("[FULFILL] checkout.session.completed", event.data.object.id);
    }
    return res.status(200).send();
  } catch (err) {
    console.error("Webhook error", err.message);
    return res.status(400).send(`Webhook Error: ${err.message}`);
  }
});

app.listen(PORT, BIND, () => console.log(`AiCanFly listening on http://${BIND}:${PORT}`));
