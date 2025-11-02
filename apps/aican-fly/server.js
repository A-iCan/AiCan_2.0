import express from "express";
import helmet from "helmet";
import morgan from "morgan";
import Stripe from "stripe";
import { nanoid } from "nanoid";

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY, { apiVersion: "2023-10-16" });
const app = express();

app.disable("x-powered-by");
app.use(helmet({ contentSecurityPolicy: false }));
app.use(express.json({ limit: "256kb" }));
app.use(morgan("combined", {
  skip: (_req, res) => res.statusCode < 400  // log only errors in prod-lite
}));

// Basic request timeout (defense-in-depth)
app.use((req, res, next) => {
  req.setTimeout(5000, () => res.status(504).json({ ok:false, error:"timeout" }));
  next();
});

const PORT = Number(process.env.PORT || process.env.FLY_PORT || 3006);
const BIND = process.env.BIND || "127.0.0.1";

app.get("/health", (_req, res) => {
  res.json({ ok: true, service: "AiCanFly", ts: new Date().toISOString() });
});

app.get("/api/health", (_req, res) => {
  res.json({ ok: true, service: "aican-fly", version: "1.0.0", ts: Date.now() });
});

// Mock Amadeus deals endpoints for development
app.get("/api/deals/inspiration", (req, res) => {
  const { origin, maxPrice } = req.query;
  
  if (!origin) {
    return res.status(400).json({ error: "origin required" });
  }
  
  // Mock response
  res.json({
    data: [
      {
        type: "flight-destination",
        origin: origin,
        destination: "LAX", 
        departureDate: "2025-09-15",
        price: { total: "299.99", currency: "USD" }
      },
      {
        type: "flight-destination", 
        origin: origin,
        destination: "NRT",
        departureDate: "2025-09-20", 
        price: { total: "899.99", currency: "USD" }
      }
    ]
  });
});

app.get("/api/deals/cheapest", (req, res) => {
  const { origin, destination } = req.query;
  
  if (!origin || !destination) {
    return res.status(400).json({ error: "origin & destination required" });
  }
  
  // Mock response
  res.json({
    data: [
      {
        type: "flight-date",
        origin: origin,
        destination: destination,
        departureDate: "2025-09-15",
        price: { total: "299.99", currency: "USD" }
      },
      {
        type: "flight-date",
        origin: origin,
        destination: destination, 
        departureDate: "2025-09-18",
        price: { total: "319.99", currency: "USD" }
      }
    ]
  });
});

// ---- TEST PURCHASE (Stripe test mode) ----
// Body: { amount_cents, currency, email, description?, idempotency_key? }
app.post("/purchase", async (req, res) => {
  try {
    const { amount_cents, currency = "usd", email, description = "AiCan Fly test booking", idempotency_key } = req.body || {};
    if (!email || !amount_cents || !Number.isInteger(amount_cents)) {
      return res.status(400).json({ ok:false, error:"Missing or invalid email/amount_cents" });
    }
    // Guards: clamp amounts & whitelist currency
    const CUR_WHITELIST = new Set(["usd","eur","gbp","vnd","jpy"]);
    const amt = Math.min(Math.max(amount_cents, 100), 20000000); // $1 .. $200k cents
    if (!CUR_WHITELIST.has(String(currency).toLowerCase())) {
      return res.status(400).json({ ok:false, error:"Unsupported currency" });
    }
    const idem = idempotency_key || ("aican_" + nanoid(16));

    // Server-side confirm a test PaymentIntent with Stripe's universal test PM
    const pi = await stripe.paymentIntents.create({
      amount: amt,
      currency: currency.toLowerCase(),
      receipt_email: email,
      description,
      payment_method: "pm_card_visa",
      confirm: true,
      automatic_payment_methods: { enabled: false }
    }, { idempotencyKey: idem });

    return res.json({
      ok: true,
      orderId: "AICAN-" + pi.id,
      status: pi.status,
      amount_cents: pi.amount,
      currency: pi.currency
    });
  } catch (err) {
    // Sanitize Stripe errors
    const code = err?.raw?.code || err?.code || "purchase_error";
    const msg  = err?.raw?.message || err?.message || "error";
    return res.status(400).json({ ok:false, error: code, message: msg });
  }
});

// Global error handler
// eslint-disable-next-line no-unused-vars
app.use((err, _req, res, _next) => {
  res.status(500).json({ ok:false, error:"server_error" });
});

app.listen(PORT, BIND, () => {
  console.log(`AiCanFly listening on http://${BIND}:${PORT}`);
});